"""alan/port_dolulugu.py ve AgModeli.port_durumu (H2-K6): kapasite = port + uplink, her kablo 1 port."""
from pathlib import Path

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.port_dolulugu import PortDurumu, port_kapasitesi, port_kullanimi
from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, katalog_kaydi
from backend.app.depo.csv_deposu import CsvDeposu
from backend.tests.alan.ornek_ag import tam_kampus

VERI = Path(__file__).resolve().parents[3] / "data"
KATALOG = tuple(katalog_kaydi(k) for k in CIHAZ_KATALOGU)


def test_port_durumu_ozellikleri():
    assert PortDurumu(12, 52).sozluk() == {"kullanilan": 12, "kapasite": 52, "bos": 40}
    assert PortDurumu(1, 1).bos == 0 and not PortDurumu(1, 1).asildi_mi
    assert PortDurumu(2, 1).asildi_mi
    assert PortDurumu(3, None).bos is None and not PortDurumu(3, None).asildi_mi     # model bilinmiyor


def test_kapasite_port_arti_uplink():
    erisim = next(k for k in KATALOG if k["tur"] == "ACCESS")
    assert port_kapasitesi(erisim) == 52 and port_kapasitesi(None) is None
    assert port_kapasitesi(next(k for k in KATALOG if k["tur"] == "AP")) == 1


def test_kullanim_iki_ucu_da_sayar():
    assert port_kullanimi([{"source_device": "A", "target_device": "B"},
                           {"source_device": "A", "target_device": "C"}]) == {"A": 2, "B": 1, "C": 1}


def test_modelde_port_durumu_ve_varsayilan_model():
    m = AgModeli(*tam_kampus(), KampusAyarlari(), {}, KATALOG)
    # X-AS01: L6 (bina hattı), L8 (halka), L9 (AP) → 3/52; X-AP1: 1/1 dolu; model kaydı yok → türün varsayılanı
    assert m.port_durumu["X-AS01"] == PortDurumu(3, 52) and m.port_durumu["X-AP1"] == PortDurumu(1, 1)
    assert m.cihaz_modeli("X-AS01") == "Erişim switch 48×1G + 4×10G" and m.cihaz_modeli("YOK") is None
    assert AgModeli(*tam_kampus()).port_durumu["X-AS01"] == PortDurumu(3, None)     # katalog yok


def test_firat_hicbir_cihaz_asmiyor_apler_tam_dolu():
    d = CsvDeposu(VERI)
    m = AgModeli(d.binalar(), d.cihazlar(), d.baglantilar(), KampusAyarlari(), {}, KATALOG)
    assert not any(p.asildi_mi for p in m.port_durumu.values())
    tur = {c["device_id"]: c["device_type"] for c in d.cihazlar()}
    assert {k for k, p in m.port_durumu.items() if p.bos == 0} == {k for k, t in tur.items() if t == "AP"}
    en_cok = {t: max(p.kullanilan for k, p in m.port_durumu.items() if tur[k] == t) for t in set(tur.values())}
    assert en_cok == {"CORE": 6, "DISTRIBUTION": 13, "ACCESS": 13, "SERVER_SWITCH": 5, "AP": 1}
