"""API testleri. Çalıştırma: python3 -m pytest backend/tests -q"""
from fastapi.testclient import TestClient

from backend.app.main import app

c = TestClient(app)


def test_saglik():
    assert c.get("/api/saglik").json()["durum"] == "ok"


def test_ozet_envanter():
    o = c.get("/api/ozet").json()
    assert (o["bina"], o["cihaz"], o["baglanti"]) == (20, 733, 763)
    assert o["cihaz_turleri"] == {"CORE": 2, "DISTRIBUTION": 3, "ACCESS": 109, "SERVER_SWITCH": 2, "AP": 617}


def test_binalar_konumlu():
    b = c.get("/api/binalar").json()
    assert len(b) == 20 and all(38.6 < x["enlem"] < 38.7 and 39.1 < x["boylam"] < 39.3 for x in b)
    assert sum(x["yedek_hat"] for x in b) == 8


def test_omurga_baglantilari():
    assert len(c.get("/api/baglantilar").json()) == 38          # 27 + 6 + 1 + 4
    assert len(c.get("/api/baglantilar?hepsi=true").json()) == 763


def test_senaryo_ariza_yok():
    r = c.post("/api/senaryo", json={}).json()
    assert r["cevrimdisi_binalar"] == [] and r["kaybedilen_ap"] == 0


def test_senaryo_dogrulama_raporuyla_ayni():
    # Doğrulama raporu: TEK-DS01 arızasında yedeksiz Orta bölge binaları çevrimdışı kalır
    r = c.post("/api/senaryo", json={"arizali_cihazlar": ["TEK-DS01"]}).json()
    assert "TEK" not in r["cevrimdisi_binalar"] and r["cevrimdisi_binalar"]
    # İki çekirdek birden giderse bütün kampüs düşer
    r = c.post("/api/senaryo", json={"arizali_cihazlar": ["BIDB-CS01", "BIDB-CS02"]}).json()
    assert len(r["cevrimdisi_binalar"]) == 20


def test_senaryo_bilinmeyen_cihaz():
    assert c.post("/api/senaryo", json={"arizali_cihazlar": ["YOK-01"]}).status_code == 400
