"""Cihaz yazma uç noktaları (UC-17): öneri, ekle, düzenle, sil.

    GET    /api/kampusler/{kod}/cihazlar/oneri?bina=&tur=   kod, ad, yönetim IP'si, model önerisi (yazmaz)
    POST   /api/kampusler/{kod}/cihazlar                    ekle (verilmeyen kod/IP/ad önerilir)
    PATCH  /api/kampusler/{kod}/cihazlar/{cihaz_kod}        ad, kat, yönetim IP'si, rol, model
    DELETE /api/kampusler/{kod}/cihazlar/{cihaz_kod}        bağlantısı varsa 409 + liste; ?zincir=true

Router iş kuralı içermez (ADR-003): DTO denetler (422), Türkçe alan adlarını devices.csv sütunlarına
çevirir (semalar.CIHAZ_SUTUNU), servisi çağırır;
yanıttaki kaydı Türkçe ad ve tipli değere çevirir (semalar.cihaz_yaniti). Listeleme okuma router'ındadır (api/kampus_okuma.py).
    GET    /api/kampusler/{kod}/cihazlar/{cihaz_kod}        detay: model + port doluluğu (3b, H2-K6)
Not: /oneri, /{cihaz_kod}'dan önce tanımlanır; yoksa 'oneri' bir cihaz kodu sanılırdı.
"""
from fastapi import APIRouter, Depends, Query

from backend.app.api.bagimliliklar import topoloji_servisi
from backend.app.api.semalar import (VERITABANI_YOK, CihazEkle, CihazGuncelle, CihazTuru, HataYaniti, YazmaYaniti,
                                     cihaz_yaniti, yazma_yaniti)
from backend.app.servisler.topoloji_servisi import TopolojiServisi

router = APIRouter(prefix="/api/kampusler/{kod}/cihazlar", tags=["Topoloji"])

_HATALAR = {404: {"model": HataYaniti, "description": "Kampüs ya da cihaz yok"},
            403: {"model": HataYaniti, "description": "Korunan örnek kampüs: salt okunur (ADR-031, KORUNAN_KAMPUSLER)"},
            405: {"model": HataYaniti, "description": "CSV deposu salt okunur (DEPO_TURU=csv)"},
            **VERITABANI_YOK,
            422: {"model": HataYaniti, "description": "Gövde geçersiz; bina/model yok; IP özel değil; kat binada yok"}}


@router.get("/oneri", summary="Yeni cihaz için kod, ad, IP ve model önerisi",
            responses={404: _HATALAR[404], 422: _HATALAR[422], **VERITABANI_YOK,
                       409: {"model": HataYaniti, "description": "Yönetim ağı dolu"}})
def cihaz_oneri(kod: str, bina: str = Query(..., description="Bina kodu, örn. MUH"),
                tur: CihazTuru = Query(..., description="Cihaz türü"),
                servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Hiçbir şey yazmaz. Arayüz formu bununla doldurur; kullanıcı değiştirmezse POST aynı değerleri üretir."""
    return cihaz_yaniti(servis.cihaz_oneri(kod, bina, tur.value))


@router.get("/{cihaz_kod}", summary="Cihaz detayı (model ve port doluluğu dahil)",
            responses={404: _HATALAR[404], **VERITABANI_YOK})
def cihaz_detayi(kod: str, cihaz_kod: str, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Cihaz kaydı (GET /cihazlar ile aynı alanlar) + katalog modeli + port: {kullanilan, kapasite, bos} (H2-K6: kapasite = port +
    uplink sayısı, her kablo 1 port). Arayüzdeki "12/52" doluluk çubuğu bununla çizilir."""
    return cihaz_yaniti(servis.cihaz_detayi(kod, cihaz_kod))


@router.post("", status_code=201, response_model=YazmaYaniti, summary="Cihaz ekle",
             responses={**_HATALAR, 409: {"model": HataYaniti, "description": "Kod ya da yönetim IP'si zaten var"}})
def cihaz_ekle(kod: str, govde: CihazEkle, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Yalnız bina ve tür zorunlu. Kod, ad, yönetim IP'si ve rol verilmezse önerilir (/oneri ile aynı);
    "yonetim_ip": null → IP'siz cihaz (H2-K12). Model verilmezse türün varsayılanı. Yanıtta cihaz kaydı
    (port doluluğu dahil) ve bu eklemenin getirdiği uyarılar (ör. kablosu yok: T6)."""
    return yazma_yaniti(servis.cihaz_ekle(kod, govde.satir()), cihaz_yaniti)


@router.patch("/{cihaz_kod}", response_model=YazmaYaniti, summary="Cihazı düzenle",
              responses={**_HATALAR, 409: {"model": HataYaniti, "description": "Yönetim IP'si başka cihazda"}})
def cihaz_guncelle(kod: str, cihaz_kod: str, govde: CihazGuncelle,
                   servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Ad, kat, yönetim IP'si (null = kaldır), rol, model. bina verilirse cihaz TAŞINIR: hatlarının uzunluğu (K9),
    dayanağı, SRLG'si ve kablo türü aynı işlemde yenilenir; kod değişmez (Senaryo B: BIDB-CS02 → KUT)."""
    return yazma_yaniti(servis.cihaz_guncelle(kod, cihaz_kod, govde.satir()), cihaz_yaniti)


@router.delete("/{cihaz_kod}", response_model=YazmaYaniti, summary="Cihazı sil",
               responses={**_HATALAR, 409: {"model": HataYaniti, "description":
                                            "Cihazın bağlantıları var; ayrinti'da liste. Onaylamak için ?zincir=true"}})
def cihaz_sil(kod: str, cihaz_kod: str,
              zincir: bool = Query(False, description="true: cihazı bağlantılarıyla birlikte sil"),
              servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Bağlantısı olan cihaz için önce 409 + silinecek bağlantıların listesi (H2-K15); ?zincir=true ile cihaz ve
    bağlantıları tek işlemde silinir. 200 + gövde: silmenin getirdiği uyarılar (ör. yeni SPOF) ve özet."""
    return yazma_yaniti(servis.cihaz_sil(kod, cihaz_kod, zincir))
