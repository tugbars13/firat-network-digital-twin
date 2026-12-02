"""api/kampusler.py: GET/POST /api/kampusler ve hata kodları (H2-K10).

SQL sürümü test veritabanına karşı koşar (Docker kapalıysa atlanır); CSV sürümü Docker'sız.
"""
import pytest

from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.tests.conftest import KOK, api_istemcisi, tablolari_bosalt

ORNEK = {"kod": "ornek-b", "ad": "Örnek Kampüs B (kurgusal)", "aciklama": "Bütün veriler sentetiktir."}


@pytest.fixture
def c(motor):
    """Boş test veritabanına bağlı istemci; test bitince tablolar boşaltılır."""
    tablolari_bosalt(motor)
    yield api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    tablolari_bosalt(motor)


def test_bos_liste_ekle_listede(c):
    assert c.get("/api/kampusler").json() == []
    r = c.post("/api/kampusler", json=ORNEK)
    assert r.status_code == 201
    g = r.json()
    assert g["kayit"] == {"kod": "ornek-b", "ad": ORNEK["ad"], "aciklama": ORNEK["aciklama"],
                          "sentetik": True, "surum": 1}
    assert g["hatalar"] == [] and g["uyarilar"] == []
    assert [k["kod"] for k in c.get("/api/kampusler").json()] == ["ornek-b"]


def test_yeni_kampus_bos_okunur(c):
    c.post("/api/kampusler", json=ORNEK)
    o = c.get("/api/kampusler/ornek-b/ozet").json()
    assert (o["bina"], o["cihaz"], o["baglanti"]) == (0, 0, 0)
    assert c.get("/api/kampusler/ornek-b/binalar").json() == []


def test_ayni_kod_409(c):
    c.post("/api/kampusler", json=ORNEK)
    r = c.post("/api/kampusler", json={**ORNEK, "ad": "Başka"})
    assert r.status_code == 409 and "zaten var" in r.json()["detail"]


@pytest.mark.parametrize("govde", [{**ORNEK, "kod": "Fırat!"}, {**ORNEK, "kod": "a"}, {**ORNEK, "ad": ""},
                                   {"ad": "kodsuz"}])
def test_gecersiz_govde_422(c, govde):
    assert c.post("/api/kampusler", json=govde).status_code == 422
    assert c.get("/api/kampusler").json() == []


def test_olmayan_kampus_404(c):
    assert c.get("/api/kampusler/yok/ozet").status_code == 404


def test_csv_deposunda_liste_tek_kampus_ekleme_405():
    c = api_istemcisi(lambda kod: CsvDeposu(KOK / "data"), CsvKampusDeposu("firat", "Fırat (sentetik)"))
    assert [k["kod"] for k in c.get("/api/kampusler").json()] == ["firat"]
    r = c.post("/api/kampusler", json=ORNEK)
    assert r.status_code == 405 and "DEPO_TURU" in r.json()["detail"]


def test_yazmada_veritabanina_ulasilamazsa_503():
    """Yazma yolu da okuma gibi 503 + çözüm mesajı verir (ADR-015); 409/422'ye çevrilmez."""
    from sqlalchemy.exc import OperationalError

    from backend.app.main import VERITABANI_YOK

    class KapaliDepo:
        def kampusler(self):
            return []

        def kampus_ekle(self, *a, **k):
            raise OperationalError("INSERT", None, ConnectionRefusedError("bağlantı reddedildi"))
    c = api_istemcisi(lambda kod: CsvDeposu(KOK / "data"), KapaliDepo())
    r = c.post("/api/kampusler", json=ORNEK)
    assert r.status_code == 503 and r.json()["detail"] == VERITABANI_YOK
