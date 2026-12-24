"""Bina eşleşmesi uçları (ADR-038): onay ekranının verisi (GET) ve tek karar (POST). İş kuralı içermez;
servisler/eslesme_servisi.py'yi çağırır, hataları main.py HTTP koduna çevirir."""
from fastapi import APIRouter, Depends

from backend.app.api.bagimliliklar import eslesme_servisi
from backend.app.api.semalar import VERITABANI_YOK, EslesmeDurumu, EslesmeKarari, HataYaniti, YazmaYaniti, yazma_yaniti
from backend.app.servisler.eslesme_servisi import EslesmeServisi

router = APIRouter(prefix="/api/kampusler/{kod}/eslesme", tags=["Topoloji"])


@router.get("", response_model=EslesmeDurumu, summary="Bina eşleşmesi: ilerleme ve aday binalar",
            responses={404: {"model": HataYaniti, "description": "Kampüs yok"}, **VERITABANI_YOK})
def eslesme_durumu(kod: str, servis: EslesmeServisi = Depends(eslesme_servisi)):
    """Örnek kampüsün ağ binaları (Fırat: 20), her birinin durumu (bekliyor, eslesti, haritada_yok, emin_degil) ve
    önerilen bina. Öneri kesin değildir, onay ister. uygun=false: bu kampüste eşleştirme yapılmaz (korunan, salt okunur,
    sınırı bilinmeyen ya da başka bir üniversitenin kampüsü). Hiçbir şey yazmaz."""
    return servis.durum(kod)


@router.post("", response_model=YazmaYaniti, summary="Eşleşme kararı ver",
             responses={404: {"model": HataYaniti, "description": "Kampüs ya da bina yok"},
                        403: {"model": HataYaniti, "description": "Korunan örnek kampüs (ADR-031)"},
                        405: {"model": HataYaniti, "description": "CSV deposu salt okunur (DEPO_TURU=csv)"},
                        409: {"model": HataYaniti, "description": "Ağ binası ya da harita binası zaten eşleşmiş; "
                                                                  "binada cihaz var"},
                        422: {"description": "Bilinmeyen ağ binası ya da karar; 'evet' için bina verilmemiş"},
                        **VERITABANI_YOK})
def eslesme_karari(kod: str, govde: EslesmeKarari, servis: EslesmeServisi = Depends(eslesme_servisi)):
    """evet: 'bina'ya ağ binasının kodu, adı, türü, katı, kullanıcı sayısı ve kritikliği tek işlemde yazılır; konum, şekil
    ve ağ kapsamı değişmez. haritada_yok / emin_degil: yalnız not. geri_al: eşleşme ya da not geri alınır."""
    return yazma_yaniti(servis.karar_ver(kod, govde.kod, govde.karar, govde.bina))
