"""api/binalar.py: POST/PATCH/DELETE /api/kampusler/{k}/binalar — durum kodları ve 422 sınırları.

Boş bir test kampüsünde (ornek-b) veritabanına karşı koşar; Docker kapalıysa atlanır. CSV sürümü
(405) Docker'sız. Fırat'ta taşıma (K9) ve zincirli silme tests/firat/test_firat_bina_yazma.py'de.
"""
import pytest
from sqlalchemy import select
from sqlmodel import Session

from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.depo.sql_modelleri import Bina
from backend.tests.conftest import KOK, api_istemcisi, tablolari_bosalt

ADRES = "/api/kampusler/ornek-b/binalar"
SPR = {"kod": "SPR", "ad": "Spor Salonu", "tur": "Destek binası", "kat": 2, "kullanici": 600,
       "enlem": 38.6745, "boylam": 39.196, "bolge": "Orta"}


@pytest.fixture
def c(motor):
    tablolari_bosalt(motor)
    istemci = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    assert istemci.post("/api/kampusler", json={"kod": "ornek-b", "ad": "Örnek B (kurgusal)"}).status_code == 201
    yield istemci
    tablolari_bosalt(motor)


def test_ekle_201_kayit_oneri_uyari_ve_listede(c):
    r = c.post(ADRES, json=SPR)
    assert r.status_code == 201
    g = r.json()
    k = g["kayit"]
    assert (k["kod"], k["kat"], k["kullanici"], k["enlem"], k["kritik"], k["veri_merkezi"]) == \
           ("SPR", 2, 600, 38.6745, False, False)
    # 600 kullanıcı: K2 ⌈⌈360 × 1,2⌉ / 25⌉ = 18 AP; K4 ⌈(18 + 90) × 1,2⌉ = 130 port → K5 ⌈130/48⌉ = 3
    assert (k["ap_onerilen"], k["sw_onerilen"]) == (18, 3)
    assert [u["kural"] for u in g["uyarilar"]] == ["K2-ap-eksik", "K5-switch-eksik"]   # < 1.500, kritik değil: K7 yok
    assert g["hatalar"] == [] and set(g["ozet"]) == {"once", "sonra"}
    liste = c.get(ADRES).json()
    assert [(b["kod"], b["ap"], b["switch"], b["yedek_hat"]) for b in liste] == [("SPR", 0, 0, False)]


# --- bina türü (3 Aralık, /docs bulgu 1) -------------------------------------------------------

def test_veri_merkezi_yazim_farki_taninir_k7_uyarisi_yok(c, motor):
    """Bulgu: "Veri Merkezi" yazılınca veri_merkezi false geliyor, K7 "yedek hat gerekli" diyordu."""
    r = c.post(ADRES, json={**SPR, "kod": "VM", "tur": "Veri Merkezi", "kullanici": 2000})
    assert r.status_code == 201, r.text
    k, kurallar = r.json()["kayit"], [u["kural"] for u in r.json()["uyarilar"]]
    assert (k["tur"], k["veri_merkezi"]) == ("Veri merkezi", True) and "K7-yedek-hat-eksik" not in kurallar
    with Session(motor) as s:                                   # veritabanına listedeki yazımla, işaretli
        b = s.scalars(select(Bina).where(Bina.kod == "VM")).one()
        assert (b.tur, b.veri_merkezi_mi) == ("Veri merkezi", True)
    assert c.post(ADRES, json={**SPR, "kod": "VM2", "tur": "VERİ MERKEZİ"}).status_code == 409   # ikincisi


def test_tur_patch_ile_de_normallesir(c):
    c.post(ADRES, json=SPR)
    r = c.patch(f"{ADRES}/SPR", json={"tur": "fakulte"})
    assert r.status_code == 200 and r.json()["kayit"]["tur"] == "Fakülte"


@pytest.mark.parametrize("tur", ["Otopark", "Veri", "", 5])
def test_listede_olmayan_tur_422_ve_gecerli_turler_mesajda(c, tur):
    for r in (c.post(ADRES, json={**SPR, "tur": tur}), c.patch(f"{ADRES}/SPR", json={"tur": tur})):
        assert r.status_code == 422, r.text
    if isinstance(tur, str) and tur:
        assert "'Veri merkezi'" in r.text and "/api/bina-turleri" in r.text


def test_kritiklik_turden_turetilmez(c):
    """Kritik ayrı alandır: "Hastane" kritik işaretlenmezse kritik değildir (K7 yok); kritik işaretlenen "Yurt"
    kritiktir (K7 var). Tür yalnız sınıflandırma (3 Aralık)."""
    r = c.post(ADRES, json={**SPR, "kod": "HST", "tur": "hastane"})
    assert r.status_code == 201 and (r.json()["kayit"]["tur"], r.json()["kayit"]["kritik"]) == ("Hastane", False)
    assert "K7-yedek-hat-eksik" not in [u["kural"] for u in r.json()["uyarilar"]]
    r = c.post(ADRES, json={**SPR, "kod": "YRT", "tur": "Yurt", "kritik": True})
    assert (r.json()["kayit"]["tur"], r.json()["kayit"]["kritik"]) == ("Yurt", True)
    assert "K7-yedek-hat-eksik" in [u["kural"] for u in r.json()["uyarilar"]]


def test_bina_turleri_ucu_veritabanisiz_calisir():
    c = api_istemcisi(lambda kod: CsvDeposu(KOK / "data"), CsvKampusDeposu("firat", "Fırat"))
    r = c.get("/api/bina-turleri")
    assert r.status_code == 200
    assert [t["ad"] for t in r.json()] == ["Fakülte", "İdari", "Destek binası", "Veri merkezi", "Rektörlük",
                                           "Kütüphane", "Yurt", "Hastane", "Laboratuvar", "Spor tesisi",
                                           "Yemekhane", "Diğer", "Belirsiz"]
    assert all(t["aciklama"] for t in r.json())


def test_kritik_bina_k7_uyarisi(c):
    g = c.post(ADRES, json={**SPR, "kritik": True}).json()
    assert "K7-yedek-hat-eksik" in [u["kural"] for u in g["uyarilar"]]


@pytest.mark.parametrize("degisen", [
    {"kat": 0}, {"kat": -1}, {"kat": 201}, {"kat": "iki"}, {"kullanici": -1}, {"kullanici": 10**12},
    {"enlem": 90.5}, {"enlem": -91}, {"boylam": 180.1}, {"boylam": -181},
    {"ad": ""}, {"ad": "   "}, {"tur": ""}, {"kod": ""}, {"kod": "spr"}, {"kod": "SP-R"}, {"kod": "S"},
    {"kod": "ÇÜŞ"}, {"bilinmeyen": 1}, {"kritik": "belki"},
])
def test_ekle_gecersiz_govde_422_hicbir_sey_yazilmaz(c, degisen):
    r = c.post(ADRES, json={**SPR, **degisen})
    assert r.status_code == 422, r.text
    assert c.get(ADRES).json() == []


@pytest.mark.parametrize("eksik", ["kod", "ad", "tur", "kat", "kullanici", "enlem", "boylam"])
def test_ekle_zorunlu_alan_eksik_422(c, eksik):
    assert c.post(ADRES, json={k: v for k, v in SPR.items() if k != eksik}).status_code == 422


def test_ayni_kod_409(c):
    c.post(ADRES, json=SPR)
    r = c.post(ADRES, json={**SPR, "ad": "Başka"})
    assert r.status_code == 409 and "zaten var" in r.json()["detail"]


def test_ikinci_veri_merkezi_409_ekle_ve_duzenle(c, motor):
    assert c.post(ADRES, json={**SPR, "kod": "VM", "tur": "Veri merkezi"}).status_code == 201
    r = c.post(ADRES, json={**SPR, "kod": "VM2", "tur": "Veri merkezi"})
    assert r.status_code == 409
    assert {(h["kural"], h["oge"]) for h in r.json()["hatalar"]} == {("tek-veri-merkezi", "VM"), ("tek-veri-merkezi", "VM2")}
    c.post(ADRES, json=SPR)
    assert c.patch(f"{ADRES}/SPR", json={"tur": "Veri merkezi"}).status_code == 409
    with Session(motor) as s:   # işaret tur'dan türedi; yalnız VM işaretli
        assert list(s.scalars(select(Bina.kod).where(Bina.veri_merkezi_mi))) == ["VM"]


def test_veri_merkezi_isareti_turla_birlikte_degisir(c, motor):
    c.post(ADRES, json=SPR)
    assert c.patch(f"{ADRES}/SPR", json={"tur": "Veri merkezi"}).json()["kayit"]["veri_merkezi"] is True
    with Session(motor) as s:
        assert s.scalar(select(Bina.veri_merkezi_mi).where(Bina.kod == "SPR")) is True
    c.patch(f"{ADRES}/SPR", json={"tur": "Destek binası"})
    with Session(motor) as s:
        assert s.scalar(select(Bina.veri_merkezi_mi).where(Bina.kod == "SPR")) is False


def test_duzenle_yalniz_verilen_alanlar_degisir_oneri_yenilenir(c):
    c.post(ADRES, json=SPR)
    r = c.patch(f"{ADRES}/SPR", json={"kullanici": 2000, "ad": "Spor ve Kültür Merkezi"})
    assert r.status_code == 200
    k = r.json()["kayit"]
    assert (k["ad"], k["kullanici"], k["kat"], k["tur"]) == ("Spor ve Kültür Merkezi", 2000, 2, "Destek binası")
    assert k["ap_onerilen"] == 58
    assert [u["kural"] for u in r.json()["uyarilar"]] == ["K7-yedek-hat-eksik"]   # K2/K5 önceden vardı: tekrar yok
    assert c.get(ADRES).json()[0]["kullanici"] == 2000


@pytest.mark.parametrize("govde", [{}, {"kod": "YENI"}, {"ad": None}, {"kat": None}, {"kat": 0},
                                   {"kullanici": -5}, {"enlem": 100}, {"ad": "  "}, {"bilinmeyen": "x"}])
def test_duzenle_gecersiz_govde_422(c, govde):
    c.post(ADRES, json=SPR)
    assert c.patch(f"{ADRES}/SPR", json=govde).status_code == 422
    assert c.get(ADRES).json()[0]["ad"] == "Spor Salonu"


def test_olmayan_bina_ve_kampus_404(c):
    assert c.patch(f"{ADRES}/YOK", json={"ad": "x"}).status_code == 404
    assert c.delete(f"{ADRES}/YOK").status_code == 404
    assert c.post("/api/kampusler/yok/binalar", json=SPR).status_code == 404


def test_bos_bina_silinir_200_govdeli(c):
    c.post(ADRES, json=SPR)
    r = c.delete(f"{ADRES}/SPR")
    assert r.status_code == 200
    assert r.json()["kayit"] == {"silinen": {"bina": "SPR", "cihazlar": [], "baglantilar": []}}
    assert c.get(ADRES).json() == []


def test_her_yazma_surumu_bir_artirir(c, motor):
    c.post(ADRES, json=SPR)
    c.patch(f"{ADRES}/SPR", json={"kat": 3})
    c.delete(f"{ADRES}/SPR")
    assert SqlDeposu(motor, "ornek-b").surum() == 4      # oluşturma 1 + 3 yazma


def test_csv_deposunda_yazma_405():
    c = api_istemcisi(lambda kod: CsvDeposu(KOK / "data"), CsvKampusDeposu("firat", "Fırat (sentetik)"))
    a = "/api/kampusler/firat/binalar"
    assert c.post(a, json=SPR).status_code == 405
    assert c.patch(f"{a}/MUH", json={"ad": "x"}).status_code == 405
    assert c.delete(f"{a}/MUH").status_code == 405
