"""Bina uç noktaları (UC-16): GET (detay), POST /api/kampusler/{kod}/binalar, PATCH/DELETE .../binalar/{bina_kod}.

Router iş kuralı içermez (ADR-003): gövdeyi DTO ile doğrular (sınır dışı değer → 422, servise hiç
gitmez), DTO'yu değişiklik verisine çevirir, servisi çağırır. Hatalar alan istisnası olarak gelir;
HTTP koduna main.py çevirir (404 bina yok, 405 CSV deposu, 409 kod var / ikinci veri merkezi /
onay gerektiren silme, 422 kural ihlali).

Listeleme (GET .../binalar) okuma router'ındadır (api/kampus_okuma.py); aynı adres, farklı yöntem.
"""
from fastapi import APIRouter, Depends, Query

from backend.app.api.bagimliliklar import topoloji_servisi
from backend.app.api.semalar import VERITABANI_YOK, BinaEkle, BinaGuncelle, HataYaniti, YazmaYaniti, yazma_yaniti
from backend.app.servisler.topoloji_servisi import TopolojiServisi

router = APIRouter(prefix="/api/kampusler/{kod}/binalar", tags=["Topoloji"])

_HATALAR = {404: {"model": HataYaniti, "description": "Kampüs ya da bina yok"},
            403: {"model": HataYaniti, "description": "Korunan örnek kampüs: salt okunur (ADR-031, KORUNAN_KAMPUSLER)"},
            405: {"model": HataYaniti, "description": "CSV deposu salt okunur (DEPO_TURU=csv)"},
            **VERITABANI_YOK,
            422: {"description": "Gövde geçersiz (sınır dışı değer, boş alan, bilinmeyen alan)"}}


@router.get("/{bina_kod}", summary="Bina detayı (K2/K5 önerisi dahil)",
            responses={404: _HATALAR[404], **VERITABANI_YOK})
def bina_detayi(kod: str, bina_kod: str, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Bina kaydı (GET /binalar ile aynı alanlar) + kritik, veri_merkezi, ap_onerilen, sw_onerilen.
    Yazma yanıtındaki kayıtla aynıdır; arayüz seçili bina panelini bununla doldurur. Hiçbir şey yazmaz;
    korunan kampüste de çalışır."""
    return servis.bina_detayi(kod, bina_kod)


@router.post("", status_code=201, response_model=YazmaYaniti, summary="Bina ekle",
             responses={**_HATALAR, 409: {"model": HataYaniti,
                                          "description": "Bu kodla bina var ya da ikinci veri merkezi"}})
def bina_ekle(kod: str, govde: BinaEkle, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Boş bina ekler. Yanıttaki kayıtta K2/K5 önerisi (ap_onerilen, sw_onerilen) ve uyarılarda
    eksik AP/switch ile (gerekiyorsa) K7 yedek hat uyarısı vardır."""
    return yazma_yaniti(servis.bina_ekle(kod, govde.satir()))


@router.patch("/{bina_kod}", response_model=YazmaYaniti, summary="Binayı düzenle",
              responses={**_HATALAR, 409: {"model": HataYaniti, "description": "İkinci veri merkezi"}})
def bina_guncelle(kod: str, bina_kod: str, govde: BinaGuncelle,
                  servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Yalnız gönderilen alanları değiştirir. Konum değişirse binalar arası hatların uzunluğu K9 ile
    aynı işlemde yenilenir."""
    return yazma_yaniti(servis.bina_guncelle(kod, bina_kod, govde.satir()))


@router.delete("/{bina_kod}", response_model=YazmaYaniti, summary="Binayı sil",
               responses={**_HATALAR, 409: {"model": HataYaniti, "description":
                                            "Binada cihaz var; ayrinti'da silinecek cihaz ve bağlantılar. "
                                            "Onaylamak için ?zincir=true"}})
def bina_sil(kod: str, bina_kod: str,
             zincir: bool = Query(False, description="true: binanın cihazları ve bağlantılarıyla birlikte sil"),
             servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Boş binayı siler. Cihazı olan bina için önce 409 + liste döner (karar 7); ?zincir=true ile
    hepsi tek işlemde silinir. 200 + gövde (204 değil): silmenin getirdiği uyarılar ve özet döner (ADR-018)."""
    return yazma_yaniti(servis.bina_sil(kod, bina_kod, zincir))
