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

from backend.app.alan.depo_arayuzu import KampusBulunamadi
from backend.app.altyapi.yapilandirma import ayarlari_getir
from backend.app.api.kampus_okuma import eski_router, kampus_router

VERITABANI_YOK = ("Veritabanına ulaşılamadı. Docker Desktop'ı açıp 'docker compose up -d' çalıştırın "
                  "ya da Docker'sız çalışmak için .env dosyasında DEPO_TURU=csv yapıp API'yi yeniden başlatın.")


def uygulama_olustur() -> FastAPI:
    app = FastAPI(
        title="Kampüs Ağı Dijital İkizi API",
        version="0.2.0",
        description="Kampüs ağlarının sentetik dijital ikizi (örnek: Fırat Üniversitesi). Bütün veriler sentetiktir.",
    )
    # Geliştirme sırasında web arayüzü (Vite, 5173 portu) bu API'ye erişebilsin
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(KampusBulunamadi)
    def kampus_yok(_: Request, h: KampusBulunamadi):
        return JSONResponse(status_code=404, content={"detail": str(h)})

    @app.exception_handler(OperationalError)
    def veritabani_yok(_: Request, __: OperationalError):
        # Sessizce CSV'ye düşülmez (ADR-015): kullanıcı hangi veriyi gördüğünü hep bilmeli.
        return JSONResponse(status_code=503, content={"detail": VERITABANI_YOK})

    @app.get("/api/saglik", tags=["Genel"], summary="API çalışıyor mu? Hangi depo kullanılıyor?")
    def saglik():
        ayar = ayarlari_getir()
        cevap = {"durum": "ok", "sentetik_veri": True, "depo": ayar.depo_turu}
        if ayar.depo_turu == "sql":
            from backend.app.altyapi.veritabani import erisilebilir_mi
            cevap["veritabani"] = "erişilebilir" if erisilebilir_mi() else "erişilemiyor"
        return cevap

    app.include_router(kampus_router)
    app.include_router(eski_router)
    return app


app = uygulama_olustur()
