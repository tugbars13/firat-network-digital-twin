"""Kampüs uç noktaları (UC-15): /api/kampusler — listele ve yeni (boş) kampüs ekle.

Router iş kuralı içermez (ADR-003): gövdeyi DTO ile alır, servisi çağırır, sonucu DTO'ya çevirir.
Hatalar (409 kod var, 405 CSV deposu) servisten alan istisnası olarak gelir; HTTP'ye main.py çevirir.
Kampüsün içi (binalar, cihazlar ...) /api/kampusler/{kod}/... altındadır (api/kampus_okuma.py).
"""
from fastapi import APIRouter, Depends

from backend.app.api.bagimliliklar import topoloji_servisi
from backend.app.api.semalar import VERITABANI_YOK, HataYaniti, KampusBilgisi, KampusEkle, YazmaYaniti, yazma_yaniti
from backend.app.servisler.topoloji_servisi import TopolojiServisi

router = APIRouter(prefix="/api/kampusler", tags=["Kampüsler"])


@router.get("", summary="Kampüsleri listele", response_model=list[KampusBilgisi], responses=VERITABANI_YOK)
def kampusleri_listele(servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Bütün kampüsler, koda göre sıralı. surum her başarılı yazmada 1 artar (H4'te taslak çakışma kontrolü).
    Bütün veriler sentetiktir (sentetik = true)."""
    return servis.kampusleri_listele()


@router.post("", status_code=201, response_model=YazmaYaniti, summary="Yeni (boş) kampüs ekle",
             responses={409: {"model": HataYaniti, "description": "Bu kodla kampüs zaten var"},
                        405: {"model": HataYaniti, "description": "CSV deposu salt okunur (DEPO_TURU=csv)"},
                        **VERITABANI_YOK})
def kampus_ekle(govde: KampusEkle, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Boş kampüs (bina, cihaz, bağlantı yok); varsayılan ayarlar Fırat'ınkiler (KampusAyarlari). Kod adreslerde
    kullanılır ve sonradan değiştirilemez (karar 10). Genel cihaz kataloğu ve kablo türleri yoksa eklenir."""
    return yazma_yaniti(servis.kampus_ekle(govde.kod, govde.ad, govde.aciklama))
