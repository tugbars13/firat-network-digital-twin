"""Kampüs Ağı Dijital İkizi — API: uygulamayı kurar ve parçaları birbirine bağlar.

Burada iş kuralı yoktur (ADR-003). Görevleri:
- FastAPI uygulamasını ve CORS ayarını kurmak,
- router'ları bağlamak: /api/kampusler/{kod}/... (karar 10) ve eski /api/... adresleri
  (karar 9; 'firat'a yönlenir, 16 Aralık'ta kaldırılacak),
- hataları HTTP yanıtına çevirmek: kampüs yok → 404, veritabanına ulaşılamıyor → 503.

Veri nereden gelir? .env'deki DEPO_TURU: sql (PostgreSQL, varsayılan) ya da csv (data/).
Seçim api/bagimliliklar.py'de yapılır (ADR-008, ADR-015). Etki hesabı alan/graf.py'deki
Ctx.impact ile yapılır; doğrulayıcı da aynısını kullandığı için arayüzdeki sonuç doğrulama
raporuyla aynıdır.

Neden uygulama_olustur() fonksiyonu? Testler her depo için (CSV, test veritabanı) ayrı bir
uygulama kurar ve bağımlılıkları birbirini etkilemeden değiştirir.

Çalıştırma (depo kök klasöründe):
    uvicorn backend.app.main:app --reload
Belgeler: http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from backend.app.alan.hatalar import AlanHatasi, Cakisma, GecersizIstek, KayitBulunamadi, KorunanKampus, SaltOkunurDepo
from backend.app.altyapi.yapilandirma import ayarlari_getir
from backend.app.api.analiz import router as analiz_router
from backend.app.api.baglantilar import router as baglantilar_router
from backend.app.api.binalar import router as binalar_router
from backend.app.api.cihazlar import router as cihazlar_router
from backend.app.api.eslesme import router as eslesme_router
from backend.app.api.kampus_okuma import eski_router, kampus_router
from backend.app.api.kampusler import router as kampusler_router
from backend.app.api.katalog import genel_router as katalog_genel_router
from backend.app.api.katalog import router as katalog_router
from backend.app.api.uyarilar import router as uyarilar_router
from backend.app.api.semalar import bulgu_dto

VERITABANI_YOK = ("Veritabanına ulaşılamadı. Docker Desktop'ı açıp 'docker compose up -d' çalıştırın "
                  "ya da Docker'sız çalışmak için .env dosyasında DEPO_TURU=csv yapıp API'yi yeniden başlatın.")

HATA_KODLARI: dict[type[AlanHatasi], int] = {
    KayitBulunamadi: 404,   # adresteki kayıt yok
    SaltOkunurDepo: 405,    # CSV deposuna yazma
    KorunanKampus: 403,     # korunan örnek kampüse yazma (ADR-031)
    Cakisma: 409,           # mevcut durumla çakışma (kod var, dolu port, onay gerektiren silme)
    GecersizIstek: 422,     # gövde tek başına geçersiz
}


# /docs sayfasının giriş metni ve etiket açıklamaları (jüriye gösterilir; yalnız belgedir).
ACIKLAMA = """Kampüs bilgi işlem ağlarının **sentetik** dijital ikizi; örnek kampüs Fırat Üniversitesi.
Bina konumları kamuya açık kaynaklardan, **diğer bütün veriler sentetiktir** (gerçek ağ verisi kullanılmaz).

Bütün kampüs işleri `/api/kampusler/{kod}/...` altındadır (örnek: `firat`).

**Yazma yanıtı** (her POST/PATCH/DELETE): `{kayit, hatalar, uyarilar, ozet}`. `uyarilar` yalnız bu değişikliğin
getirdiği yeni bulgulardır; `ozet` önce → sonra: tek hata noktası (SPOF), yedeksiz bina, 20:1 aşan bina,
çevrimdışı bina.

**Hata kodları:** 403 korunan örnek kampüs (salt okunur, KORUNAN_KAMPUSLER; kampüs listesinde `salt_okunur`) · 404 adresteki kayıt yok · 405 veri salt okunur depodan (CSV) · 409 mevcut durumla çakışma
(kod/IP var, dolu port, aynı kablo, onay gerektiren silme) · 422 istek geçersiz (sınır dışı değer, tanımsız
bağlantı türü, başka kampüsün kaydı) · 503 veritabanına ulaşılamadı."""

ETIKETLER = [
    {"name": "Genel", "description": "Sağlık kontrolü ve envanter özeti."},
    {"name": "Kampüsler", "description": "Kampüsleri listele ve boş kampüs ekle."},
    {"name": "Topoloji", "description": "Bina, cihaz ve bağlantı: okuma, ekleme, düzenleme, silme. Her yazma "
                                        "önce bellekteki modelde denetlenir; HATA varsa hiçbir şey yazılmaz."},
    {"name": "Katalog", "description": "Cihaz modelleri ve kablo türleri (genel + kampüse özel). Fiyatlar TL, "
                                       "'Kasım 2026 tasarım varsayımı'."},
    {"name": "Analiz", "description": "Arıza senaryosu, tasarım uyarıları (SPOF, 20:1, K kuralları, port, kablo) ve analiz panosu (20:1 tablosu, N-1)."},
    {"name": "Eski adresler (16 Aralık'ta kalkar)", "description": "Kampüs kodsuz eski adresler; 'firat'a yönlenir "
                                                                    "(karar 9)."},
]


def _hata_yaniti(durum: int):
    """Bir alan hatasını {detail, hatalar, ayrinti} gövdeli JSON yanıta çeviren işleyici üretir."""
    def isleyici(_: Request, h: AlanHatasi):
        return JSONResponse(status_code=durum, content={
            "detail": h.mesaj,
            "hatalar": [bulgu_dto(b).model_dump() for b in h.hatalar],
            "ayrinti": h.ayrinti,
        })
    return isleyici


def uygulama_olustur() -> FastAPI:
    app = FastAPI(
        title="Kampüs Ağı Dijital İkizi API",
        version="0.3.0",
        description=ACIKLAMA,
        openapi_tags=ETIKETLER,
    )
    # Geliştirme sırasında web arayüzü (Vite, 5173 portu) bu API'ye erişebilsin
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["*"], allow_headers=["*"])

    # Alan hataları → HTTP (karar H2-K10, ADR-018). Servis ve depo HTTP bilmez; çeviri yalnız burada.
    # KampusBulunamadi, KayitBulunamadi'nın alt sınıfıdır (404).
    for hata_turu, kod in HATA_KODLARI.items():
        app.add_exception_handler(hata_turu, _hata_yaniti(kod))

    @app.exception_handler(OperationalError)
    def veritabani_yok(_: Request, __: OperationalError):
        # Sessizce CSV'ye düşülmez (ADR-015): kullanıcı hangi veriyi gördüğünü hep bilmeli.
        return JSONResponse(status_code=503, content={"detail": VERITABANI_YOK})

    @app.get("/api/saglik", tags=["Genel"], summary="API çalışıyor mu? Hangi depo kullanılıyor?")
    def saglik():
        """depo: sql (PostgreSQL) ya da csv (data/, salt okunur); sql'de veritabanına ulaşılabiliyor mu."""
        ayar = ayarlari_getir()
        cevap = {"durum": "ok", "sentetik_veri": True, "depo": ayar.depo_turu}
        if ayar.depo_turu == "sql":
            from backend.app.altyapi.veritabani import erisilebilir_mi
            cevap["veritabani"] = "erişilebilir" if erisilebilir_mi() else "erişilemiyor"
        return cevap

    app.include_router(kampusler_router)
    app.include_router(kampus_router)
    app.include_router(binalar_router)
    app.include_router(eslesme_router)
    app.include_router(cihazlar_router)
    app.include_router(baglantilar_router)
    app.include_router(katalog_router)
    app.include_router(katalog_genel_router)
    app.include_router(uyarilar_router)
    app.include_router(analiz_router)
    app.include_router(eski_router)
    return app


app = uygulama_olustur()
