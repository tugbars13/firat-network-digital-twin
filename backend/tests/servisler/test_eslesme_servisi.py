"""servisler/eslesme_servisi.py + API (ADR-038), test veritabanında: uydurma Overture kampüsü ve uydurma örnek kampüs.
Docker kapalıysa atlanır. Ne sınanıyor? Karar tek işlemde yazılır (kod, ad …, şekil), geri alınır; notlar saklanır;
korunan/uygun olmayan kampüste ekran yok ve yazma reddedilir; hatada hiçbir şey değişmez."""
from pathlib import Path

import pytest
from sqlalchemy import select

from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.alan.osm_kampus import OsmKimligi
from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.depo.sql_modelleri import Bina
from backend.app.servisler.osm_aktarim_servisi import overture_kampus_aktar
from backend.tests.alan import osm_ornek as o
from backend.tests.alan import overture_ornek as ov
from backend.tests.conftest import api_istemcisi

URL = "/api/kampusler/kurgu/eslesme"
ORNEK = [  # örnek kampüsün ağ binaları; noktaları kurgu kampüsün (0–0,01 kare) içinde
    dict(kod="VET", ad="Veteriner Fakültesi", tur="Fakülte", kat=3, kullanici=900, kritik=False, enlem=0.0045, boylam=0.0065),
    dict(kod="BIDB", ad="Bilgi İşlem", tur="Veri merkezi", kat=4, kullanici=120, kritik=True, enlem=0.0015, boylam=0.0015),
    dict(kod="MUZ", ad="Müze", tur="Destek binası", kat=2, kullanici=200, kritik=False, enlem=0.0075, boylam=0.0015)]


@pytest.fixture
def istemci(oturum, motor):
    overture_kampus_aktar(oturum, "kurgu", "Kurgu", ov.BINALAR, ov.YERLER, o.TAM, OsmKimligi("way", 100), "2026-11-18.0")
    kd = SqlKampusDeposu(motor)
    kd.kampus_ekle("firat", "Örnek")
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), kd)
    for b in ORNEK:
        assert c.post("/api/kampusler/firat/binalar", json=b).status_code == 201
    return c


def durum(c):
    d = c.get(URL).json()
    return d, {b["kod"]: b for b in d["binalar"]}


def karar(c, kod, k, bina=None):
    return c.post(URL, json={"kod": kod, "karar": k, **({"bina": bina} if bina else {})})


def binalar(c):
    return {b["kod"]: b for b in c.get("/api/kampusler/kurgu/binalar").json()}


def test_aday_onay_geri_al(istemci, oturum, motor):
    d, b = durum(istemci)
    assert (d["uygun"], d["toplam"], d["karar_verilen"]) == (True, 3, 0)
    aday = b["VET"]["aday"]
    assert (aday["neden"], aday["ad"]) == ("ad", "Kurgu Üniversitesi Veteriner Fakültesi")
    assert b["BIDB"]["aday"]["neden"] == "konum" and b["BIDB"]["veri_merkezi"] and b["MUZ"]["aday"] is None
    once = binalar(istemci)
    sekil_once = SqlDeposu(motor, "kurgu").bina_sekilleri()
    surum = SqlDeposu(motor, "kurgu").surum()

    r = karar(istemci, "BIDB", "evet", b["BIDB"]["aday"]["kod"])
    assert r.status_code == 200, r.text
    kayit = r.json()["kayit"]
    assert {k: kayit[k] for k in ("kod", "ad", "tur", "kat", "kullanici", "kritik", "veri_merkezi", "ad_kaynagi", "ag_kapsaminda")} == {
        "kod": "BIDB", "ad": "Bilgi İşlem", "tur": "Veri merkezi", "kat": 4, "kullanici": 120, "kritik": True,
        "veri_merkezi": True, "ad_kaynagi": "onaylı eşleşme", "ag_kapsaminda": False}
    depo = SqlDeposu(motor, "kurgu")
    assert depo.surum() == surum + 1 and len(depo.binalar()) == len(once)
    s = next(f["properties"] for f in depo.bina_sekilleri()["features"] if f["properties"]["kod"] == "BIDB")
    assert (s["ad"], s["kat"], s["yukseklik_m"]) == ("Bilgi İşlem", 4, 14.0)          # şekil de aynı işlemde
    assert oturum.scalars(select(Bina).where(Bina.kod == "BIDB", Bina.sekil_kaynagi.isnot(None))).one().veri_merkezi_mi
    d, b = durum(istemci)
    assert d["karar_verilen"] == 1 and b["BIDB"]["durum"] == "eslesti" and b["BIDB"]["geri_alinabilir"]

    assert karar(istemci, "BIDB", "geri_al").status_code == 200
    assert binalar(istemci) == once and SqlDeposu(motor, "kurgu").bina_sekilleri() == sekil_once   # iz kalmaz
    assert durum(istemci)[0]["karar_verilen"] == 0


def test_notlar_saklanir_ve_silinir(istemci, motor):
    surum = SqlDeposu(motor, "kurgu").surum()
    assert karar(istemci, "MUZ", "haritada_yok").status_code == 200
    assert karar(istemci, "VET", "emin_degil").status_code == 200
    d, b = durum(istemci)
    assert (d["karar_verilen"], b["MUZ"]["durum"], b["VET"]["durum"]) == (2, "haritada_yok", "emin_degil")
    assert SqlDeposu(motor, "kurgu").surum() == surum                     # topoloji değişmedi
    assert istemci.get("/api/kampusler/kurgu/sinir").status_code == 200   # kampus.ek'in geri kalanı ve başlıklar durur
    assert len(binalar(istemci)) == 9
    assert karar(istemci, "MUZ", "geri_al").status_code == 200
    assert durum(istemci)[1]["MUZ"]["durum"] == "bekliyor"


def test_hatalarda_hicbir_sey_yazilmaz(istemci):
    vet = durum(istemci)[1]["VET"]["aday"]["kod"]
    assert karar(istemci, "VET", "evet").status_code == 422                # bina verilmedi
    assert karar(istemci, "YOK", "evet", vet).status_code == 422           # ağ binası değil
    assert karar(istemci, "VET", "evet", "B99").status_code == 404
    assert karar(istemci, "VET", "evet", vet).status_code == 200
    once = binalar(istemci)
    r = karar(istemci, "BIDB", "evet", "VET")                               # bu bina VET oldu
    assert r.status_code == 409 and "Veteriner" in r.json()["detail"]
    assert karar(istemci, "VET", "evet", "B01").status_code == 409         # VET zaten eşleşti
    assert karar(istemci, "VET", "emin_degil").status_code == 409
    assert binalar(istemci) == once


def test_ad_sonradan_elle_degisse_de_bina_yeniden_eslesmez(istemci):
    karar(istemci, "VET", "evet", durum(istemci)[1]["VET"]["aday"]["kod"])
    assert istemci.patch("/api/kampusler/kurgu/binalar/VET", json={"ad": "Veteriner"}).status_code == 200
    assert karar(istemci, "BIDB", "evet", "VET").status_code == 409


def test_uygun_olmayan_ve_korunan_kampus(istemci, motor):
    ornek = istemci.get("/api/kampusler/firat/eslesme").json()             # örnek kampüsün kendisi
    assert ornek == {"uygun": False, "toplam": 0, "karar_verilen": 0, "binalar": []}
    SqlKampusDeposu(motor).kampus_ekle("sinirsiz", "Sınırı yok")
    assert not istemci.get("/api/kampusler/sinirsiz/eslesme").json()["uygun"]
    k = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor), KampusKorumasi(frozenset({"kurgu"})))
    assert not k.get(URL).json()["uygun"]
    assert karar(k, "VET", "evet", "B01").status_code == 403 and karar(k, "VET", "emin_degil").status_code == 403


def test_csv_deposunda_uygun_degil():
    """Salt okunur depo (Docker gerekmez): ekran görünmez, hata da vermez."""
    veri = Path(__file__).resolve().parents[3] / "data"
    c = api_istemcisi(lambda kod: CsvDeposu(veri), CsvKampusDeposu("firat", "Fırat"))
    assert not c.get("/api/kampusler/firat/eslesme").json()["uygun"]
