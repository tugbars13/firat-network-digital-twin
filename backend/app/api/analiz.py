"""Analiz panosu uçları (H3 P8a): GET /api/kampusler/{kod}/analiz/kapasite ve .../analiz/yedeklilik.

Router iş kuralı içermez: hesap alan/analiz.py'de (capacity_ext ve senaryo_etkisi'nin satırlarını seçer ve sıralar),
sonuç kampüs modeliyle birlikte önbellekte (servisler/kampus_servisi.py: KampusModeli.kapasite_analizi /
yedeklilik_analizi); her yazma modeli attığı için sonuç da yenilenir. Yalnız okuma: korunan kampüste de çalışır.
"""
from fastapi import APIRouter, Depends

from backend.app.api.bagimliliklar import kampus_modeli
from backend.app.api.semalar import OKUMA_HATALARI, KapasiteAnalizi, YedeklilikAnalizi
from backend.app.servisler.kampus_servisi import KampusModeli

router = APIRouter(prefix="/api/kampusler/{kod}/analiz", tags=["Analiz"])


@router.get("/kapasite", response_model=KapasiteAnalizi, summary="Bina başına 20:1 aşırı abonelik oranı",
            responses=OKUMA_HATALARI)
def kapasite(m: KampusModeli = Depends(kampus_modeli)):
    """Her bina için uç port toplam hızı / bir bina hattı (aktif-pasif), eşik ve aşım; oran büyükten küçüğe.
    Aşan bina sayısı /uyarilar'daki 20:1 bulgularıyla aynıdır (Fırat: 9). Veri merkezi ve bina hattı olmayan
    binalar 'hesaplanamayan' listesinde, nedeniyle. Değerler sentetik; eşik tasarım varsayımı."""
    return m.kapasite_analizi


@router.get("/yedeklilik", response_model=YedeklilikAnalizi, summary="N-1: tek dağıtım, çekirdek ya da sunucu switch'i arızası",
            responses=OKUMA_HATALARI)
def yedeklilik(m: KampusModeli = Depends(kampus_modeli)):
    """Her dağıtım, çekirdek ve sunucu switch'i tek başına arızalı sayılır (satırda tur ve tur_adi): kopan (çevrimdışı) ve kısmi binalar, yedeğe geçen
    binalar ve devreye giren yedek hatlar, erişilemeyen cihaz sayısı. Her satır POST /senaryo'nun aynı arızadaki
    sonucudur. En kötüden iyiye sıralı (ölçüt yanıtta). Hiçbir şey yazmaz."""
    return m.yedeklilik_analizi
