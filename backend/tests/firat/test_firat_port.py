"""Kabul (plan 6 Ara): dolu switch'e/cihaza bağlantı reddediliyor; cihaz detayında port doluluğu.

Fırat'ın veritabanı kopyasında. Bağlantı uç noktası parça 4'te gelecek; o zamana kadar kablo, API'nin
kullandığı servis yolundan (TopolojiServisi.degisiklikleri_isle) eklenir: kurallar ve işlem aynıdır.
Docker kapalıysa atlanır.
"""
import pytest
from sqlmodel import Session

from backend.app.alan.fark import Degisiklik
from backend.app.alan.hatalar import Cakisma
from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.app.servisler.kampus_servisi import KampusOnbellegi
from backend.app.servisler.topoloji_servisi import TopolojiServisi
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI


@pytest.fixture
def firat(motor):
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor
    tablolari_bosalt(motor)


def kablo(kod, a, b, tur="AP_ACCESS", hiz="1"):
    return ("baglanti", Degisiklik("ekle", kod, {
        "link_id": kod, "source_device": a, "target_device": b, "link_type": tur, "bandwidth_gbps": hiz,
        "fiber_length_m": "", "primary_or_backup": "PRIMARY", "status": "up", "synthetic_data": "True",
        "length_basis": "bina içi bakır kablo – uzunluk tanımlanmadı", "srlg": ""}))


def test_dolu_apye_kablo_409_bos_switche_kablo_kaydedilir(firat):
    servis = TopolojiServisi(KampusOnbellegi(lambda kod: SqlDeposu(firat, kod)), SqlKampusDeposu(firat))
    with pytest.raises(Cakisma) as h:
        servis.degisiklikleri_isle("firat", [kablo("L9001", "MUH-AP001", "MUH-AS02")])
    assert [(b.kural, b.oge) for b in h.value.hatalar] == [("port-dolu", "MUH-AP001")]
    assert SqlDeposu(firat, "firat").surum() == 1
    # Boş portlu iki switch arasına kablo (bina içi halka): kaydedilir
    servis.degisiklikleri_isle("firat", [kablo("L9002", "MUH-AS01", "MUH-AS03", "ACCESS_RING", "10")])
    assert SqlDeposu(firat, "firat").surum() == 2


def test_cihaz_detayi_port_dolulugu(firat):
    c = api_istemcisi(lambda kod: SqlDeposu(firat, kod), SqlKampusDeposu(firat))
    kullanim = sum(1 for l in CsvDeposu(VERI).baglantilar() if "MUH-AS01" in (l["source_device"], l["target_device"]))
    d = c.get("/api/kampusler/firat/cihazlar/MUH-AS01").json()
    assert d["port"] == {"kullanilan": kullanim, "kapasite": 52, "bos": 52 - kullanim}
    assert d["model"] == "Erişim switch 48×1G + 4×10G" and d["device_id"] == "MUH-AS01"
    assert c.get("/api/kampusler/firat/cihazlar/MUH-AP001").json()["port"] == {"kullanilan": 1, "kapasite": 1, "bos": 0}
    assert c.get("/api/kampusler/firat/cihazlar/YOK-AS01").status_code == 404
    assert c.get("/api/kampusler/firat/cihazlar/oneri", params={"bina": "MUH", "tur": "AP"}).json()["device_id"] == "MUH-AP065"


def test_csv_deposunda_detay_kapasitesiz():
    c = api_istemcisi(lambda kod: CsvDeposu(VERI), CsvKampusDeposu("firat", "Fırat (sentetik)"))
    d = c.get("/api/kampusler/firat/cihazlar/MUH-AP001").json()
    assert d["port"] == {"kullanilan": 1, "kapasite": None, "bos": None} and d["model"] is None
