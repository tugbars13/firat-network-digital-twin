"""alan/ag_kurulumu.py + alan/ag_uretici.py (ADR-039): uydurma küçük kampüse K1–K9 ile ağ kurma."""
import pytest

from backend.app.alan.ag_kurulumu import kurulum_degisiklikleri, uretici_satirlari, yakin_dagitimlar
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.ag_uretici import DIST_BY_REGION
from backend.app.alan.hatalar import Cakisma, GecersizIstek
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, denetle

ELLE = {"BIDB": {"ap": 6, "kablolu": 60, "sw": 2}}


def bina(kod, boylam, kullanici=500, kritik=False, kat=2, tur="Fakülte", kapsam="True"):
    return {"kod": kod, "ad": kod, "tur": tur, "kat": str(kat), "kullanici": str(kullanici), "kritik": str(kritik),
            "bolge": "", "yerleske": "", "enlem": "38.0", "boylam": str(boylam), "ag_kapsaminda": kapsam}


# batıdan doğuya: MUH 0.000 · X 0.002 · TEK 0.010 · Y 0.013 · REK 0.020 · BIDB 0.021
BINALAR = [bina("MUH", 0.0, 2200), bina("X", 0.002), bina("TEK", 0.010), bina("Y", 0.013, kritik=True),
           bina("REK", 0.020), bina("BIDB", 0.021, 120, True, 3, "Veri merkezi"), bina("B9", 0.5, kapsam="False")]


@pytest.fixture
def kurulu():
    ag = AgModeli(BINALAR, [], [], KampusAyarlari())
    return ag.uygula(kurulum_degisiklikleri(ag, ELLE))


def test_yakin_dagitimlar_uzakliga_gore():
    byc = {b["kod"]: b for b in BINALAR}
    assert yakin_dagitimlar(byc["Y"], byc, DIST_BY_REGION) == ["Orta", "Doğu", "Batı"]
    assert yakin_dagitimlar(byc["MUH"], byc, DIST_BY_REGION)[0] == "Batı"


def test_yedek_ikinci_en_yakin_dagitima_yalniz_k7_binasina():
    s = {x["kod"]: x for x in uretici_satirlari(BINALAR[:6], "BIDB", DIST_BY_REGION, ELLE, KampusAyarlari())}
    assert (s["Y"]["birincil"], s["Y"]["yedek"]) == ("TEK-DS01 (Orta)", "REK-DS01 (Doğu)")      # kritik
    assert (s["MUH"]["birincil_m"], s["MUH"]["yedek"]) == (0, "TEK-DS01 (Orta)")                # ≥ 1.500
    assert s["X"]["yedek"] == "Yok" and s["BIDB"]["yedek"] == "—"


def test_kurulan_ag_kurallara_uyar(kurulu):
    turler = {d["device_id"]: d for d in kurulu.cihazlar}
    assert [d for d in turler if turler[d]["device_type"] == "CORE"] == ["BIDB-CS01", "BIDB-CS02"]
    cekirdek = {(l["source_device"], l["target_device"]) for l in kurulu.baglantilar if l["link_type"] == "DIST_CORE"}
    assert cekirdek == {(f"{b}-DS01", f"BIDB-CS0{i}") for b in ("MUH", "TEK", "REK") for i in (1, 2)}
    assert not {d["building_id"] for d in kurulu.cihazlar} & {"B9"}                             # kapsam dışı
    b = {x["kod"]: x for x in kurulu.binalar}
    assert (b["BIDB"]["ap"], b["BIDB"]["sw"], b["BIDB"]["deger_turu"][:7]) == ("6", "2", "manuel:")
    assert b["Y"]["bolge"] == "Orta" and b["Y"]["yedek"] == "REK-DS01 (Doğu)"
    assert {x.kural for x in denetle(VARSAYILAN_KURALLAR, kurulu, kurulu, [])} <= {"SPOF", "20:1-asimi"}


def test_var_olan_agin_ustune_kurulmaz(kurulu):
    with pytest.raises(Cakisma):
        kurulum_degisiklikleri(kurulu, ELLE)


@pytest.mark.parametrize("eksik, mesaj", [("TEK", "dağıtım"), ("BIDB", "veri merkezi")])
def test_gerekli_bina_kapsamda_degilse_reddedilir(eksik, mesaj):
    with pytest.raises(GecersizIstek, match=mesaj):
        kurulum_degisiklikleri(AgModeli([b for b in BINALAR if b["kod"] != eksik], [], [], KampusAyarlari()), ELLE)
