"""Cihaz kataloğu okuma: GET /api/kampusler/{kod}/katalog/cihazlar (H2-K13, 2 Aralık 2026).

Neden kampüsün altında? (H2-K13) Bir kampüste kullanılabilen modeller = genel modeller (kampus_id boş) +
o kampüse özel modeller. Arayüz her zaman bir kampüs açıkken katalog ister (mantıksal ekranın katalog
paneli); adres de bütün kampüs işleri gibi /api/kampusler/{kod}/... altında olur (karar 10).
Kablo türleri aynı yerde: /api/kampusler/{kod}/katalog/kablolar (parça 4a).

Bina türleri (3 Aralık): GET /api/bina-turleri. Neden kampüsün altında DEĞİL? Liste koddaki sabittir
(alan/bina_turu.py), kampüse ve veritabanına bağlı değildir; adres de bunu söylemeli. Veritabanı kapalıyken de
çalışır (açılır liste boş kalmaz).

Ekleme (H3 P7a, ADR-033): POST .../katalog/cihazlar bu kampüse ÖZEL model ekler; genel tohum modelleri değişmez.
Düzenleme ve silme yok (gelecek çalışma): genel bir modeli değiştirmek onu kullanan bütün kampüsleri, korunan örnek
kampüs dahil, dolaylı olarak değiştirirdi. Korunan kampüse ekleme 403 (ADR-031). Fiyatlar sentetiktir ("Kasım 2026
tasarım varsayımı"). GET yanıtında her modelin bu kampüsteki kullanım sayısı (kullanim) ve genel/özel bilgisi var.
"""
from fastapi import APIRouter, Depends

from backend.app.alan.bina_turu import ACIKLAMALAR, BinaTuru
from backend.app.alan.depo_arayuzu import KampusDeposu
from backend.app.api.bagimliliklar import kampus_deposu, kampus_modeli, topoloji_servisi
from backend.app.api.semalar import (OKUMA_HATALARI, VERITABANI_YOK, BinaTuruDTO, HataYaniti, KabloTuruDTO,
                                     KatalogModeli, KatalogModeliEkle, YazmaYaniti, yazma_yaniti)
from backend.app.servisler import kampus_servisi
from backend.app.servisler.kampus_servisi import KampusModeli
from backend.app.servisler.topoloji_servisi import TopolojiServisi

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
def katalog_cihazlar(kod: str, kd: KampusDeposu = Depends(kampus_deposu), m: KampusModeli = Depends(kampus_modeli)):
    """Kimlik sırasıyla; bir türün ilk modeli o türün varsayılanıdır (model verilmeden eklenen cihaz bunu alır).
    Her kayıtta: genel (tohum, bütün kampüslerde) ya da bu kampüse özel; kullanim = bu kampüste o modeldeki cihaz
    sayısı (modeli kaydedilmemiş cihaz türünün varsayılanından sayılır). Fiyat: 'Kasım 2026 tasarım varsayımı'."""
    return kampus_servisi.katalog_gorunumu(kd.katalog(kod), m)


_YAZMA_HATALARI = {
    403: {"model": HataYaniti, "description": "Korunan örnek kampüs: salt okunur (ADR-031, KORUNAN_KAMPUSLER)"},
    404: {"model": HataYaniti, "description": "Kampüs yok"},
    405: {"model": HataYaniti, "description": "CSV deposu salt okunur (DEPO_TURU=csv)"},
    409: {"model": HataYaniti, "description": "Bu adda model var (genel ya da bu kampüse özel; büyük/küçük harf farkı "
                                              "sayılmaz)"},
    422: {"model": HataYaniti, "description": "Tür listede değil; port/hız pozitif değil; fiyat eksik ya da negatif. "
                                              "hatalar[].alan formdaki alanı, ipucu düzeltmeyi söyler"},
    **VERITABANI_YOK,
}


@router.post("/cihazlar", status_code=201, response_model=YazmaYaniti, summary="Kataloğa yeni cihaz modeli ekle",
             responses=_YAZMA_HATALARI)
def katalog_modeli_ekle(kod: str, govde: KatalogModeliEkle, servis: TopolojiServisi = Depends(topoloji_servisi)):
    """Bu kampüse ÖZEL model ekler (ADR-033); genel modeller ve başka kampüsler değişmez. Yalnız ekleme var:
    düzenleme ve silme gelecek çalışmadır. Kampüs sürümü artmaz (katalog topoloji değildir). Fiyat kaynağı her zaman
    'Kasım 2026 tasarım varsayımı'. Yanıtta yeni kayıt (kullanim = 0). Marka ve gerçek ürün adı kullanmayın."""
    return yazma_yaniti(servis.katalog_modeli_ekle(kod, govde.model_dump()))


@router.get("/kablolar", response_model=list[KabloTuruDTO], summary="Kablo türleri (genel + kampüse özel)",
            responses=OKUMA_HATALARI)
def katalog_kablolar(kod: str, kd: KampusDeposu = Depends(kampus_deposu)):
    """Kablo türü kullanıcıya seçtirilmez: bakır (AP), çok modlu fiber (bina içi), tek modlu fiber (binalar arası)
    bağlantının türünden ve uçlarının binasından seçilir. Bu liste maliyet ve arayüzdeki açıklama içindir."""
    return kd.kablolar(kod)
