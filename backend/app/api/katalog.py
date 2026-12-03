"""Cihaz kataloğu okuma: GET /api/kampusler/{kod}/katalog/cihazlar (H2-K13, 2 Aralık 2026).

Neden kampüsün altında? (H2-K13) Bir kampüste kullanılabilen modeller = genel modeller (kampus_id boş) +
o kampüse özel modeller. Arayüz her zaman bir kampüs açıkken katalog ister (mantıksal ekranın katalog
paneli); adres de bütün kampüs işleri gibi /api/kampusler/{kod}/... altında olur (karar 10).
Kablo türleri aynı yerde: /api/kampusler/{kod}/katalog/kablolar (parça 4a).

Bina türleri (3 Aralık): GET /api/bina-turleri. Neden kampüsün altında DEĞİL? Liste koddaki sabittir
(alan/bina_turu.py), kampüse ve veritabanına bağlı değildir; adres de bunu söylemeli. Veritabanı kapalıyken de
çalışır (açılır liste boş kalmaz).

Ekleme/düzenleme (POST/PATCH) kırpma listesinde 4. sırada (plan 11.2); şimdilik tohum veri + okuma
yeterli (YAGNI). Fiyatlar sentetiktir ("Kasım 2026 tasarım varsayımı").
"""
from fastapi import APIRouter, Depends

from backend.app.alan.bina_turu import ACIKLAMALAR, BinaTuru
from backend.app.alan.depo_arayuzu import KampusDeposu
from backend.app.api.bagimliliklar import kampus_deposu
from backend.app.api.semalar import OKUMA_HATALARI, BinaTuruDTO, KabloTuruDTO, KatalogModeli

router = APIRouter(prefix="/api/kampusler/{kod}/katalog", tags=["Katalog"])
genel_router = APIRouter(prefix="/api", tags=["Katalog"])


@genel_router.get("/bina-turleri", response_model=list[BinaTuruDTO], summary="Bina türleri (sabit liste)")
def bina_turleri():
    """Bina eklerken/düzenlerken 'tur' bu listeden seçilir (arayüzde açılır liste, H3). Listede olmayan tür 422 döner;
    büyük/küçük harf ve Türkçe karakter farkı tolere edilir ("Veri Merkezi" → "Veri merkezi").
    'Veri merkezi' kampüste en fazla bir binada olur (ikincisi 409)."""
    return [{"ad": t.value, "aciklama": ACIKLAMALAR[t]} for t in BinaTuru]


@router.get("/cihazlar", response_model=list[KatalogModeli], summary="Cihaz kataloğu (genel + kampüse özel)",
            responses=OKUMA_HATALARI)
def katalog_cihazlar(kod: str, kd: KampusDeposu = Depends(kampus_deposu)):
    """Kimlik sırasıyla; bir türün ilk modeli o türün varsayılanıdır (model verilmeden eklenen cihaz bunu alır)."""
    return kd.katalog(kod)


@router.get("/kablolar", response_model=list[KabloTuruDTO], summary="Kablo türleri (genel + kampüse özel)",
            responses=OKUMA_HATALARI)
def katalog_kablolar(kod: str, kd: KampusDeposu = Depends(kampus_deposu)):
    """Kablo türü kullanıcıya seçtirilmez: bakır (AP), çok modlu fiber (bina içi), tek modlu fiber (binalar arası)
    bağlantının türünden ve uçlarının binasından seçilir. Bu liste maliyet ve arayüzdeki açıklama içindir."""
    return kd.kablolar(kod)
