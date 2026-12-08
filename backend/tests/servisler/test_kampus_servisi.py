"""servisler/kampus_servisi.py: okuma işleri ve önbellek, küçük sentetik ağla (Docker gerekmez).

Depo olarak bellek içi bir sınıf kullanılır: servisin yalnız DepoArayuzu'na bağlı olduğunu,
CSV'yi de veritabanını da bilmediğini gösterir (ADR-008).
"""
import pytest

from backend.app.alan.depo_arayuzu import DepoArayuzu
from backend.app.servisler import kampus_servisi as servis
from backend.app.servisler.kampus_servisi import BilinmeyenOge, KampusModeli, KampusOnbellegi
from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR

EK = {"ad": "Bina", "tur": "Fakülte", "kat": "2", "kullanici": "100", "sw": "1", "bolge": "Batı",
      "yerleske": "Örnek", "enlem": "38.1", "boylam": "39.1"}
YEDEK = {"DC": "—", "X": "X-AS02 → D2", "Y": "Yok"}


class BellekDeposu:
    def binalar(self):
        return [b | EK | {"yedek": YEDEK[b["kod"]]} for b in BINALAR]

    def cihazlar(self):
        return CIHAZLAR

    def baglantilar(self):
        return HATLAR

    def bina_sekilleri(self):
        return None

    def kablolar(self):
        return []


@pytest.fixture
def m():
    return KampusModeli.yukle("ornek", BellekDeposu())


def test_bellek_deposu_arayuze_uyar():
    assert isinstance(BellekDeposu(), DepoArayuzu)


def test_ozet(m):
    o = servis.ozet(m)
    assert (o["bina"], o["cihaz"], o["baglanti"]) == (3, 10, 12)
    assert o["cihaz_turleri"] == {"CORE": 2, "DISTRIBUTION": 2, "ACCESS": 3, "AP": 3}


def test_binalar_gorunumu_turleri_cevirir_ve_yedek_hatti_isaretler(m):
    b = {x["kod"]: x for x in servis.binalar_gorunumu(m)}
    assert b["X"]["ap"] == 2 and b["X"]["switch"] == 1 and b["X"]["enlem"] == 38.1
    assert (b["X"]["yedek_hat"], b["Y"]["yedek_hat"], b["DC"]["yedek_hat"]) == (True, False, False)


def test_suzme(m):
    assert [d["device_id"] for d in servis.cihazlari_suz(m, bina="X", tur="ACCESS")] == ["X-AS01", "X-AS02"]
    assert {l["link_id"] for l in servis.baglantilari_suz(m)} == {"L1", "L2", "L3", "L4", "L5", "L6", "L7", "L11"}
    assert len(servis.baglantilari_suz(m, hepsi=True)) == 12


def test_senaryo_yedeksiz_bina_cevrimdisi_yedekli_bina_ayakta(m):
    r = servis.senaryo_etkisi(m, ["D1"], [])
    assert r["cevrimdisi_binalar"] == ["Y"]                    # Y yalnız D1'e bağlı
    assert r["bina_durumu"]["X"] == "ayakta"                   # X halka + D2 üzerinden ayakta


def test_senaryo_bilinmeyen_oge(m):
    with pytest.raises(BilinmeyenOge) as h:
        servis.senaryo_etkisi(m, ["YOK"], ["L99"])
    assert h.value.ayrinti == {"bilinmeyen_cihaz": ["YOK"], "bilinmeyen_baglanti": ["L99"]}


def test_onbellek_bir_kez_kurar_temizleyince_yeniden_kurar():
    sayac = []
    o = KampusOnbellegi(lambda kod: sayac.append(kod) or BellekDeposu())
    assert o.getir("a") is o.getir("a") and sayac == ["a"]
    o.temizle("a")
    o.getir("a")
    assert sayac == ["a", "a"]


def test_senaryo_kopan_cihazlar_ve_yedege_gecen_bina(m):
    """ADR-032: D1 arızalı → Y'nin cihazları kopar; X'in birincili D1'deydi, trafiği yedek hat taşır."""
    r = servis.senaryo_etkisi(m, ["D1"], [])
    assert r["kopan_cihazlar"] == ["Y-AP1", "Y-AS01"]
    assert r["yedege_gecen_binalar"] == ["X"]
    yedek = next(l["link_id"] for l in m.ag.baglantilar if l["link_type"] == "BUILDING_UPLINK"
                 and l["primary_or_backup"] == "BACKUP")
    assert r["devreye_giren_yedekler"] == [yedek]


def test_senaryo_arizasizda_yedekte_bina_yok(m):
    r = servis.senaryo_etkisi(m, [], [])
    assert (r["kopan_cihazlar"], r["yedege_gecen_binalar"], r["devreye_giren_yedekler"]) == ([], [], [])
