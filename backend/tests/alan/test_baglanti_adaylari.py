"""alan/baglanti_adaylari.py (ADR-028): küçük örnek ağda her elenme nedeni (ornek_ag.py'deki çizim).

    X-AS01: bütün yollar kapalı. D1 ve X-AS02 ile kablosu var (ayni-kablo); X binasının iki üst hattı da var
            (L6 birincil, L7 yedek) → D2, C1, C2 ust-hat-siniri; X-AP2'nin tek portu dolu (port-dolu);
            Y binasındakiler bina dışı halka/bakır (tanimsiz-tur).
    Y-AS01: Y'nin yalnız birincil hattı var → D2, C1, C2 aday ve YEDEK olarak eklenir.
    X-AP1 : tek portu dolu → kaynak_dolu.
"""
import pytest

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.baglanti_adaylari import baglanti_adaylari
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, katalog_kaydi
from backend.tests.alan.ornek_ag import tam_kampus

KATALOG = tuple(katalog_kaydi(k) for k in CIHAZ_KATALOGU)


@pytest.fixture
def ag():
    return AgModeli(*tam_kampus(), KampusAyarlari(), {}, KATALOG)


def test_her_neden_ayri_listede(ag):
    a = baglanti_adaylari(ag, "X-AS01")
    assert not a.kaynak_dolu and a.adaylar == []
    assert a.elenen == {"tanimsiz-tur": ["Y-AP1", "Y-AS01"], "ayni-kablo": ["D1", "X-AP1", "X-AS02"],
                        "port-dolu": ["X-AP2"], "ust-hat-siniri": ["C1", "C2", "D2"]}


def test_eksik_rol_yedek_olarak_aday(ag):
    a = baglanti_adaylari(ag, "Y-AS01")
    assert [(x.kod, x.baglanti_turu, x.hiz_gbps, x.yedek) for x in a.adaylar] == [
        ("C1", "BUILDING_UPLINK", "10", True), ("C2", "BUILDING_UPLINK", "10", True),
        ("D2", "BUILDING_UPLINK", "10", True)]
    assert a.elenen["ayni-kablo"] == ["D1", "Y-AP1"]


def test_ust_hat_olmayan_turde_rol_yok_ve_kaynak_dolu(ag):
    assert baglanti_adaylari(ag, "X-AP1").kaynak_dolu
    p = baglanti_adaylari(ag, "X-AP1").kaynak_port
    assert (p.kullanilan, p.kapasite) == (1, 1)                         # arayüzdeki "1/1 dolu"
    assert baglanti_adaylari(ag, "X-AP1").adaylar == []
    # katalog yoksa (CSV deposu) port denetlenmez: X-AP1 → X-AS02 aday (rol yok)
    katalogsuz = baglanti_adaylari(AgModeli(*tam_kampus()), "X-AP1")
    assert [(x.kod, x.yedek) for x in katalogsuz.adaylar] == [("X-AS02", None)]


def test_bilinmeyen_kaynak(ag):
    with pytest.raises(KeyError):
        baglanti_adaylari(ag, "YOK")
