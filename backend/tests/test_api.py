"""Genel API testleri (her kampüs için geçerli). Fırat'a özel sayılar backend/tests/firat/test_firat_api.py'de.

İstemci CSV deposuyla kurulur (conftest: csv_istemci); böylece bu testler Docker kapalıyken de
koşar ve asıl veritabanına hiç dokunmaz.

Çalıştırma: python3 -m pytest backend/tests -q
"""
import pytest
from sqlalchemy.exc import OperationalError

from backend.app.alan.depo_arayuzu import KampusBulunamadi
from backend.app.main import VERITABANI_YOK
from backend.tests.conftest import api_istemcisi

ONEKLER = ["/api", "/api/kampusler/firat"]          # eski adres (karar 9) ve yeni adres (karar 10)


def test_saglik(csv_istemci):
    r = csv_istemci.get("/api/saglik").json()
    assert r["durum"] == "ok" and r["sentetik_veri"] is True and r["depo"] in ("sql", "csv")


@pytest.mark.parametrize("onek", ONEKLER)
def test_senaryo_ariza_yok(csv_istemci, onek):
    r = csv_istemci.post(f"{onek}/senaryo", json={}).json()
    assert r["cevrimdisi_binalar"] == [] and r["kaybedilen_ap"] == 0


@pytest.mark.parametrize("onek", ONEKLER)
def test_senaryo_bilinmeyen_cihaz(csv_istemci, onek):
    assert csv_istemci.post(f"{onek}/senaryo", json={"arizali_cihazlar": ["YOK-01"]}).status_code == 400


def test_olmayan_kampus_404(csv_istemci):
    r = csv_istemci.get("/api/kampusler/olmayan/binalar")
    assert r.status_code == 404 and "olmayan" in r.json()["detail"]


def test_veritabanina_ulasilamazsa_503_ve_cozum_mesaji():
    """ADR-015: sessizce CSV'ye düşülmez; kullanıcıya ne yapacağı söylenir."""
    def kapali(kod):
        raise OperationalError("SELECT 1", None, ConnectionRefusedError("bağlantı reddedildi"))
    c = api_istemcisi(kapali)
    for adres in ("/api/binalar", "/api/kampusler/firat/binalar"):
        r = c.get(adres)
        assert r.status_code == 503 and r.json()["detail"] == VERITABANI_YOK


def test_kampus_modeli_bir_kez_kurulur():
    """Önbellek: aynı kampüs için depo yalnız ilk istekte okunur."""
    from backend.app.altyapi.yapilandirma import Ayarlar
    from backend.app.api.bagimliliklar import depo_fabrikasi
    fabrika, sayac = depo_fabrikasi(Ayarlar(depo_turu="csv")), []

    def sayan(kod):
        sayac.append(kod)
        return fabrika(kod)
    c = api_istemcisi(sayan)
    c.get("/api/ozet"), c.get("/api/kampusler/firat/binalar"), c.get("/api/cihazlar")
    assert sayac == ["firat"]


def test_csv_fabrikasi_yalniz_ayardaki_kampusu_tanir():
    from backend.app.altyapi.yapilandirma import Ayarlar
    from backend.app.api.bagimliliklar import depo_fabrikasi
    with pytest.raises(KampusBulunamadi):
        depo_fabrikasi(Ayarlar(depo_turu="csv"))("baska")


def test_sql_deposunda_olmayan_kampus_404(motor):
    from backend.app.depo.sql_deposu import SqlDeposu
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod))
    assert c.get("/api/kampusler/olmayan/ozet").status_code == 404


def test_siniri_olmayan_kampus_sinir_404(csv_istemci):
    """ADR-034: Fırat'ın sınırı bilinmiyor (data/kampus_siniri.geojson yok) → 404 ve açıklama; Harita sınırı çizmez."""
    r = csv_istemci.get("/api/kampusler/firat/sinir")
    assert r.status_code == 404 and "sınırı bilinmiyor" in r.json()["detail"]
