"""Bağlantı yazma uç noktaları (UC-18, parça 4a):

    GET    /api/kampusler/{kod}/baglantilar/adaylar?kaynak=X  X'ten kablo çekilebilecek cihazlar (yazmaz; ADR-028)
    POST   /api/kampusler/{kod}/baglantilar               iki uç ver; tür, yön, hız, uzunluk, kablo türü türetilir
    PATCH  /api/kampusler/{kod}/baglantilar/{baglanti}    yalnız yedek (yer değiştirme) ve SRLG
    DELETE /api/kampusler/{kod}/baglantilar/{baglanti}    200 + uyarılar ve özet (H2-K8)

Listeleme okuma router'ındadır (GET .../baglantilar, ?hepsi=true). Router iş kuralı içermez (ADR-003);
yanıttaki kayıt semalar.baglanti_yaniti ile Türkçe ad ve tipli değere çevrilir.
"""
from fastapi import APIRouter, Depends, Query

from backend.app.api.bagimliliklar import topoloji_servisi
from backend.app.api.semalar import (VERITABANI_YOK, BaglantiAdaylari, BaglantiEkle, BaglantiGuncelle, HataYaniti,
                                     YazmaYaniti, adaylar_yaniti, baglanti_yaniti, yazma_yaniti)
from backend.app.servisler.topoloji_servisi import TopolojiServisi

router = APIRouter(prefix="/api/kampusler/{kod}/baglantilar", tags=["Topoloji"])

_HATALAR = {404: {"model": HataYaniti, "description": "Kampüs ya da bağlantı yok"},
            403: {"model": HataYaniti, "description": "Korunan örnek kampüs: salt okunur (ADR-031, KORUNAN_KAMPUSLER)"},
            405: {"model": HataYaniti, "description": "CSV deposu salt okunur (DEPO_TURU=csv)"},
            **VERITABANI_YOK,
            422: {"model": HataYaniti, "description": "Gövde geçersiz; uç yok; tanımsız bağlantı türü (H2-K4)"}}


@router.get("/adaylar", response_model=BaglantiAdaylari, summary="Kablo çekilebilecek cihazlar",
            responses={404: _HATALAR[404], **VERITABANI_YOK})
def baglanti_adaylari(kod: str, kaynak: str = Query(..., description="Kablonun çekileceği cihaz, ör. MUH-AS01"),
                      servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Hiçbir şey yazmaz. kaynak cihazdan kablo çekilebilecek cihazlar (eklenirse alacağı tür, hız, rol) ve
    elenenler nedenleriyle. POST /baglantilar'ın kurallarıyla aynı: tür tablosu (H2-K4), aynı kablo (T5), port
    doluluğu (H2-K6), üst hat sınırı (ADR-023). Arayüz kablo sürüklerken bağlanamayacak cihazları soluk gösterir.
    CSV deposunda da çalışır (okuma); orada model olmadığı için port denetlenmez."""
    return adaylar_yaniti(servis.baglanti_adaylari(kod, kaynak))


@router.post("", status_code=201, response_model=YazmaYaniti, summary="Kablo ekle",
             responses={**_HATALAR, 409: {"model": HataYaniti, "description":
                                          "Kod var; aynı iki cihaz arasında aynı türde kablo (T5); dolu port; "
                                          "üst hat grubunda birincil ve yedek zaten var"}})
def baglanti_ekle(kod: str, govde: BaglantiEkle, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Yalnız iki uç verilir (sıra önemsiz). Tür, yön ve hız uç türlerinden (H2-K4); uzunluk K9 ile (binalar
    arası) ya da boş (bina içi); kablo türü bakır / çok modlu / tek modlu fiber; birincil/yedek grupta eksik
    olana göre. Uzunluk kablo türünün azami sınırını aşarsa kaydedilir ama kablo-mesafe UYARI'sı döner (ADR-022)."""
    return yazma_yaniti(servis.baglanti_ekle(kod, govde.istek()), baglanti_yaniti)


@router.patch("/{baglanti_kod}", response_model=YazmaYaniti, summary="Kabloyu düzenle (yedek, SRLG)",
              responses={**_HATALAR, 409: {"model": HataYaniti, "description": "Üst hat sınırı"}})
def baglanti_guncelle(kod: str, baglanti_kod: str, govde: BaglantiGuncelle,
                      servis: TopolojiServisi = Depends(topoloji_servisi)):
    """yedek=false: bu hat birincil olur, grubun eski birincili aynı işlemde yedek olur (ve tersi)."""
    return yazma_yaniti(servis.baglanti_guncelle(kod, baglanti_kod, govde.model_dump(exclude_unset=True)),
                        baglanti_yaniti)


@router.delete("/{baglanti_kod}", response_model=YazmaYaniti, summary="Kabloyu sil",
               responses={403: _HATALAR[403], 404: _HATALAR[404], 405: _HATALAR[405], **VERITABANI_YOK})
def baglanti_sil(kod: str, baglanti_kod: str, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """200 + gövde (204 değil; H2-K8): kablo silmenin asıl sonucu çoğu zaman yeni bir SPOF ya da yedeksiz bina
    uyarısıdır; yanıtta bu silmenin getirdiği uyarılar ve önce/sonra özet döner."""
    return yazma_yaniti(servis.baglanti_sil(kod, baglanti_kod))
