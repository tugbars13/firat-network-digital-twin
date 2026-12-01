"""alan/bina_hesabi.py: K1–K5, K7 metni ve cihaz/bağlantılardan sayılan bina sütunları.

Asıl güvence: Fırat'ın 20 binası × 12 hesaplanan sütun = data/topoloji.csv (240 değer, metin olarak).
CSV'den okunur; veritabanı gerekmez.
"""
from pathlib import Path

import pytest

from backend.app.alan.bina_hesabi import (HESAPLANAN_SUTUNLAR, deger_turu_metni, elle_degerleri_ayikla,
                                          hesaplanan_sutunlar, kural_degerleri, kural_yedek_metni,
                                          yedek_gerekli_mi)
from backend.app.alan.graf import veri_merkezi_bul
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.depo.csv_deposu import CsvDeposu
from backend.tests.alan.ornek_ag import CIHAZLAR, HATLAR

VERI = Path(__file__).resolve().parents[3] / "data"
A = KampusAyarlari()


def firat_hesabi(klasor=VERI):
    d = CsvDeposu(klasor, bina_klasoru=VERI)
    b, c = d.binalar(), d.cihazlar()
    return b, hesaplanan_sutunlar(b, {x["kod"]: elle_degerleri_ayikla(x) for x in b}, c, d.baglantilar(),
                                  veri_merkezi_bul(c), A)


@pytest.mark.parametrize("klasor", [VERI, VERI / "senaryo_b"], ids=["A", "senaryo_b"])
def test_firat_hesaplanan_sutunlar_csv_ile_birebir(klasor):
    """Senaryo B'de CS02 KUT'a taşınır; çekirdek switch'i 'sw' sayımına girmediği için binalar aynı kalır."""
    binalar, h = firat_hesabi(klasor)
    farklar = [(b["kod"], s, b[s], h[b["kod"]][s]) for b in binalar for s in HESAPLANAN_SUTUNLAR if b[s] != h[b["kod"]][s]]
    assert farklar == []
    assert len(binalar) * len(HESAPLANAN_SUTUNLAR) == 240


def test_kural_degerleri_muh():
    assert kural_degerleri(2200, 5, None, A) == dict(eszamanli=1320, cihaz=1584, ap_onerilen=64, kablolu=330,
                                                     port=473, sw_onerilen=10)


def test_kural_degerleri_her_katta_en_az_bir_ap_ve_switch():
    k = kural_degerleri(10, 4, None, A)                    # 10 kullanıcı, 4 kat: kural 1 AP der, kat 4 der
    assert (k["ap_onerilen"], k["sw_onerilen"]) == (4, 4)


def test_elle_deger_kuralin_yerine_gecer_bidb():
    elle = elle_degerleri_ayikla({"deger_turu": "manuel: ap, kablolu, sw | hesaplanan: eszamanli, cihaz, port",
                                  "ap": "6", "kablolu": "60", "sw": "2"})
    assert elle == {"ap": 6, "kablolu": 60, "sw": 2}
    k = kural_degerleri(120, 3, elle, A)
    assert (k["eszamanli"], k["cihaz"], k["port"]) == (72, 87, 80)          # port = ⌈(6 + 60) × 1,2⌉
    assert deger_turu_metni(elle) == "manuel: ap, kablolu, sw | hesaplanan: eszamanli, cihaz, port"
    assert deger_turu_metni(None) == "hesaplanan"


def test_elle_girilemeyen_alan_hata():
    with pytest.raises(ValueError, match="port"):
        elle_degerleri_ayikla({"deger_turu": "manuel: port", "port": "9"})


@pytest.mark.parametrize("kul, kritik, vm, metin, gerekli", [
    (2200, False, False, "kullanıcı ≥ 1.500", True),
    (900, True, False, "kritik hizmet", True),
    (900, False, False, "kullanıcı < 1.500, kritik değil", False),
    (120, True, True, "Çekirdek katmanı", True),
])
def test_k7_metni_ve_yedek_gerekli_mi(kul, kritik, vm, metin, gerekli):
    assert kural_yedek_metni(kul, kritik, vm, A) == metin
    assert yedek_gerekli_mi(kul, kritik, A) is gerekli


def test_k7_esigi_ayardan():
    assert kural_yedek_metni(1000, False, False, KampusAyarlari(yedek_hat_esigi=800)) == "kullanıcı ≥ 800"


def test_sayilanlar_ornek_agda():
    """X: birincil D1, yedek D2 (B1/B2 binalarının bölgesi); Y: yalnız birincil. ap/sw sayılır."""
    binalar = [{"kod": k, "kat": "1", "kullanici": "100", "kritik": "False", "bolge": bz}
               for k, bz in [("DC", "Çekirdek"), ("B1", "Batı"), ("B2", "Doğu"), ("X", "Batı"), ("Y", "Batı")]]
    hatlar = [dict(h, fiber_length_m="700" if h["link_id"] == "L6" else "") for h in HATLAR]
    h = hesaplanan_sutunlar(binalar, {}, CIHAZLAR, hatlar, "DC", A)
    x, y, dc = h["X"], h["Y"], h["DC"]
    assert (x["birincil"], x["birincil_m"], x["yedek"], x["yedek_m"]) == ("D1 (Batı)", "700", "D2 (Doğu)", "0")
    assert (y["yedek"], y["yedek_m"]) == ("Yok", "0")
    assert (x["ap"], x["sw"], y["ap"], y["sw"]) == ("2", "2", "1", "1")
    assert (dc["birincil"], dc["yedek"], dc["kural_yedek"]) == ("—", "—", "Çekirdek katmanı")
    assert h["B1"]["birincil"] == "Yok"                  # dağıtımın binası: bina hattı yok


def test_dagitim_kendi_binasindaysa_metni():
    cihazlar = [{"device_id": "M-AS01", "device_type": "ACCESS", "building_id": "M"},
                {"device_id": "M-DS01", "device_type": "DISTRIBUTION", "building_id": "M"}]
    hat = [{"link_id": "L1", "source_device": "M-AS01", "target_device": "M-DS01", "link_type": "BUILDING_UPLINK",
            "primary_or_backup": "PRIMARY", "fiber_length_m": ""}]
    b = [{"kod": "M", "kat": "2", "kullanici": "300", "kritik": "False", "bolge": "Batı"}]
    assert hesaplanan_sutunlar(b, {}, cihazlar, hat, None, A)["M"]["birincil"] == "Kendi binası (dağıtım burada)"
