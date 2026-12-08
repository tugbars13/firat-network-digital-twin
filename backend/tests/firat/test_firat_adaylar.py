"""Kabul (ADR-028): aday ucu POST /baglantilar'ın sonucunu ÖNCEDEN doğru söyler (Fırat'ın veritabanı kopyasında).

Her kaynak için: listedeki adaylardan örnekler gerçekten eklenir (tür ve rol aday kaydındakiyle aynı) ve geri
silinir; her elenme nedeninden bir cihaz eklenmeye çalışılır ve beklenen hatayla reddedilir (tanimsiz-tur → 422,
diğerleri → 409). Docker kapalıysa atlanır.
"""
import pytest
from sqlmodel import Session

from backend.app.alan.hatalar import Cakisma, GecersizIstek
from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.app.servisler.kampus_servisi import KampusOnbellegi
from backend.app.servisler.topoloji_servisi import TopolojiServisi
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import VERI

BEKLENEN_HATA = {"tanimsiz-tur": GecersizIstek, "ayni-kablo": Cakisma, "port-dolu": Cakisma, "ust-hat-siniri": Cakisma}


@pytest.fixture(scope="module")
def firat(motor):
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)")
    yield motor
    tablolari_bosalt(motor)


@pytest.fixture(scope="module")
def servis(firat):
    return TopolojiServisi(KampusOnbellegi(lambda kod: SqlDeposu(firat, kod)), SqlKampusDeposu(firat))


@pytest.mark.parametrize("kaynak", ["MUH-DS01", "MUH-AS01", "TIP-AS02", "BIDB-SS01", "BIDB-CS01"])
def test_aday_eklenir_elenen_reddedilir(servis, firat, kaynak):
    a = servis.baglanti_adaylari("firat", kaynak)
    assert not a.kaynak_dolu
    ornekler = [a.adaylar[0], a.adaylar[len(a.adaylar) // 2], a.adaylar[-1]] if a.adaylar else []
    for x in {o.kod: o for o in ornekler}.values():
        sonuc = servis.baglanti_ekle("firat", {"uclar": [kaynak, x.kod]})
        k = sonuc.kayit
        assert k["link_type"] == x.baglanti_turu and k["bandwidth_gbps"] == x.hiz_gbps
        if x.yedek is not None:
            assert k["primary_or_backup"] == ("BACKUP" if x.yedek else "PRIMARY")
        servis.baglanti_sil("firat", k["link_id"])
    for neden, kodlar in a.elenen.items():
        if kodlar:
            with pytest.raises(BEKLENEN_HATA[neden]):
                servis.baglanti_ekle("firat", {"uclar": [kaynak, kodlar[0]]})


def test_dolu_ap_kaynak_dolu_ve_uc(servis, firat):
    """AP'nin tek portu dolu: hiçbir cihaz aday değil. Uç: yanıt biçimi ve 404."""
    assert servis.baglanti_adaylari("firat", "MUH-AP001").kaynak_dolu
    c = api_istemcisi(lambda kod: SqlDeposu(firat, kod), SqlKampusDeposu(firat))
    j = c.get("/api/kampusler/firat/baglantilar/adaylar", params={"kaynak": "MUH-DS01"}).json()
    assert set(j) == {"kaynak", "kaynak_dolu", "kaynak_port", "adaylar", "elenen"}
    ap = c.get("/api/kampusler/firat/baglantilar/adaylar", params={"kaynak": "MUH-AP001"}).json()
    assert ap["kaynak_dolu"] and ap["kaynak_port"] == {"kullanilan": 1, "kapasite": 1, "bos": 0}   # "1/1 dolu"
    assert j["adaylar"][0].keys() == {"kod", "baglanti_turu", "hiz_gbps", "yedek"}
    assert type(j["adaylar"][0]["hiz_gbps"]) is int
    assert "MUH-AS01" in j["elenen"]["ayni-kablo"]                       # L0047
    assert c.get("/api/kampusler/firat/baglantilar/adaylar", params={"kaynak": "YOK-AS01"}).status_code == 404
    assert c.get("/api/kampusler/firat/baglantilar/adaylar").status_code == 422          # kaynak zorunlu


def test_csv_deposunda_okunur():
    c = api_istemcisi(lambda kod: CsvDeposu(VERI), CsvKampusDeposu("firat", "Fırat (sentetik)"))
    r = c.get("/api/kampusler/firat/baglantilar/adaylar", params={"kaynak": "MUH-AP001"})
    assert r.status_code == 200 and not r.json()["kaynak_dolu"]           # model yok: port denetlenmez
    assert r.json()["kaynak_port"] in (None, {"kullanilan": 1, "kapasite": None, "bos": None})
