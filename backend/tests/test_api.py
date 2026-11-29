"""Genel API testleri (her kampüs için geçerli). Fırat'a özel sayılar backend/tests/firat/test_firat_api.py'de.

Çalıştırma: python3 -m pytest backend/tests -q
"""
from fastapi.testclient import TestClient

from backend.app.main import app

c = TestClient(app)


def test_saglik():
    assert c.get("/api/saglik").json()["durum"] == "ok"


def test_senaryo_ariza_yok():
    r = c.post("/api/senaryo", json={}).json()
    assert r["cevrimdisi_binalar"] == [] and r["kaybedilen_ap"] == 0


def test_senaryo_bilinmeyen_cihaz():
    assert c.post("/api/senaryo", json={"arizali_cihazlar": ["YOK-01"]}).status_code == 400
