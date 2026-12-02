"""Tasarım uyarıları (UC-07): GET /api/kampusler/{kod}/uyarilar.

Router iş kuralı içermez (ADR-003): servis (servisler/kampus_servisi.py: uyarilar) kuralları çalıştırır;
burada alan nesneleri (Bulgu) DTO'ya çevrilir. Model önbellekten gelir (her yazma temizler), kurallar
yazma yolundakilerin aynısıdır: arayüzün uyarı paneli ile yazma yanıtı aynı dili konuşur.
"""
from fastapi import APIRouter, Depends

from backend.app.api.bagimliliklar import kampus_modeli
from backend.app.api.semalar import HataYaniti, UyariListesi, bulgu_dto
from backend.app.servisler import kampus_servisi as servis
from backend.app.servisler.kampus_servisi import KampusModeli

router = APIRouter(prefix="/api/kampusler/{kod}", tags=["Analiz"])


@router.get("/uyarilar", response_model=UyariListesi, summary="Tasarım uyarıları (SPOF, 20:1, K kuralları, port, kablo)",
            responses={404: {"model": HataYaniti, "description": "Kampüs yok"}})
def uyarilar(m: KampusModeli = Depends(kampus_modeli)):
    """Şu anki bütün bulgular (yalnız yenileri değil). Her bulgu: kural, seviye, mesaj, öğe (arayüz oraya odaklanır)."""
    s = servis.uyarilar(m)
    return UyariListesi(uyarilar=[bulgu_dto(b) for b in s["uyarilar"]], sayilar=s["sayilar"], ozet=s["ozet"])
