"""alan/baglanti_turu.py: tür/yön/hız çıkarımı (H2-K4) ve üst hat rolü (eksik olana göre).

En güçlü kanıt: Fırat A ve Senaryo B'deki 763 hattın HER BİRİ için, uçlar hangi sırayla verilirse verilsin,
tablo verideki türü, yönü ve hızı birebir üretir.
"""
from pathlib import Path

import pytest

from backend.app.alan.baglanti_turu import baglanti_turu_bul, eksik_rol, gruptaki_roller, ust_hat_grubu
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.depo.csv_deposu import CsvDeposu

VERI = Path(__file__).resolve().parents[3] / "data"
AYAR = KampusAyarlari()


@pytest.mark.parametrize("klasor", [VERI, VERI / "senaryo_b"])
def test_firat_butun_hatlar_tablodan_birebir_cikar(klasor):
    d = CsvDeposu(klasor, bina_klasoru=VERI)
    c = {x["device_id"]: x for x in d.cihazlar()}
    for l in d.baglantilar():
        for a, b in ((l["source_device"], l["target_device"]), (l["target_device"], l["source_device"])):
            bt = baglanti_turu_bul(c[a], c[b], AYAR)
            if l["link_type"] in ("ACCESS_RING", "CORE_INTERCONNECT") and a != l["source_device"]:
                continue                                  # aynı türde iki uç: verilen sıra korunur
            assert (bt.tur, bt.kaynak, bt.hedef, bt.hiz_gbps) == \
                   (l["link_type"], l["source_device"], l["target_device"], l["bandwidth_gbps"]), l["link_id"]


def cihaz(kod, tur, bina="X"):
    return {"device_id": kod, "device_type": tur, "building_id": bina}


def test_access_core_collapsed_core_bina_hatti():
    bt = baglanti_turu_bul(cihaz("C1", "CORE", "DC"), cihaz("X-AS01", "ACCESS"), AYAR)
    assert (bt.tur, bt.kaynak, bt.hedef, bt.hiz_gbps, bt.ust_hat_mi) == ("BUILDING_UPLINK", "X-AS01", "C1", "10", True)


@pytest.mark.parametrize("a, b, parca", [
    (cihaz("X-AS01", "ACCESS", "X"), cihaz("Y-AS01", "ACCESS", "Y"), "erişim katmanı transit"),
    (cihaz("X-AP1", "AP", "X"), cihaz("Y-AS01", "ACCESS", "Y"), "yalnız bina içinde"),
    (cihaz("D1", "DISTRIBUTION"), cihaz("D2", "DISTRIBUTION"), "kablo tanımlı değil"),
    (cihaz("X-AP1", "AP"), cihaz("C1", "CORE"), "kablo tanımlı değil"),
    (cihaz("X-AS01", "ACCESS"), cihaz("SS1", "SERVER_SWITCH"), "kablo tanımlı değil"),
])
def test_tanimsiz_eslesme_valueerror(a, b, parca):
    with pytest.raises(ValueError, match="tanımsız bağlantı türü") as h:
        baglanti_turu_bul(a, b, AYAR)
    assert parca in str(h.value)


def test_hiz_ayardan():
    ayar = KampusAyarlari(bina_hatti_gbps=40)
    assert baglanti_turu_bul(cihaz("A", "ACCESS"), cihaz("D", "DISTRIBUTION"), ayar).hiz_gbps == "40"


def test_ust_hat_grubu_ve_eksik_rol():
    binasi = {"X-AS01": "X", "X-AS02": "X", "D1": "B1"}
    hatlar = [{"link_id": "L6", "source_device": "X-AS01", "target_device": "D1", "link_type": "BUILDING_UPLINK",
               "primary_or_backup": "PRIMARY"},
              {"link_id": "L2", "source_device": "D1", "target_device": "C1", "link_type": "DIST_CORE",
               "primary_or_backup": "BACKUP"}]
    assert ust_hat_grubu(hatlar[0], binasi) == ("BUILDING_UPLINK", "X")       # binaya göre (uplinks ile aynı)
    assert ust_hat_grubu(hatlar[1], binasi) == ("DIST_CORE", "D1")            # cihaza göre
    assert ust_hat_grubu({"link_type": "AP_ACCESS", "source_device": "A"}, binasi) is None
    assert gruptaki_roller(hatlar, binasi, ("BUILDING_UPLINK", "X")) == {"PRIMARY": ["L6"], "BACKUP": []}
    assert eksik_rol({"PRIMARY": [], "BACKUP": []}) == "PRIMARY"
    assert eksik_rol({"PRIMARY": [], "BACKUP": ["L7"]}) == "PRIMARY"          # birincili silinmiş bina
    assert eksik_rol({"PRIMARY": ["L6"], "BACKUP": []}) == "BACKUP"
    assert eksik_rol({"PRIMARY": ["L6"], "BACKUP": ["L7"]}) is None
