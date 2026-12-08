"""GET /api/kampusler/firat/uyarilar ve 4b'nin Fırat kanıtları. Docker kapalıysa SQL testleri atlanır.

- Fırat'ta uyarılar = doğrulama raporu: 25 SPOF + 20:1'i aşan 9 bina; CSV-API = SQL-API (golden master gibi).
- Kablo türü tek kaynaktan: modelin seçtiği tür (alan/kablo_turu.py) = veritabanına yazılan tür, 763 hattın hepsinde.
- Yazma yanıtı yeni SPOF'u söyler (H2-K8); /uyarilar yazmadan sonra günceldir (önbellek temizlenir).
"""
import pytest
from sqlmodel import Session

from backend.app.altyapi.yapilandirma import Ayarlar
from backend.app.api.bagimliliklar import depo_fabrikasi
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.app.servisler.kampus_servisi import KampusModeli
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI


@pytest.fixture
def firat(motor):
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor, api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    tablolari_bosalt(motor)


def test_csv_uyarilari_dogrulama_raporuyla_ayni():
    c = api_istemcisi(depo_fabrikasi(Ayarlar(depo_turu="csv")))
    g = c.get("/api/kampusler/firat/uyarilar").json()
    assert g["sayilar"] == {"SPOF": 25, "20:1-asimi": 9}
    assert g["ozet"] == {"spof": 25, "yedeksiz_bina": 11, "asiri_abonelik_20_1": 9, "cevrimdisi_bina": 0}
    assert c.get("/api/kampusler/yok/uyarilar").status_code == 404


def test_uyarilarda_ipucu_var_ve_semada_tanimli():
    """H3 P6a: her bulguda kural, seviye (önem), öğe, mesaj (açıklama) ve kuralının "Nasıl düzeltirim?" ipucu."""
    c = api_istemcisi(depo_fabrikasi(Ayarlar(depo_turu="csv")))
    g = c.get("/api/kampusler/firat/uyarilar").json()
    assert g["uyarilar"] and all(u["ipucu"].strip() for u in g["uyarilar"])
    assert all({"kural", "kural_adi", "seviye", "oge", "mesaj", "ipucu"} <= u.keys() for u in g["uyarilar"])
    adlar = {u["kural"]: u["kural_adi"] for u in g["uyarilar"]}
    assert adlar == {"SPOF": "Tek hata noktası (SPOF)", "20:1-asimi": "Aşırı abonelik 20:1 aşımı"}
    ipuclari = {u["kural"]: u["ipucu"] for u in g["uyarilar"]}
    assert "1.500" not in ipuclari["SPOF"] and "20:1 (Cisco 2013)" in ipuclari["20:1-asimi"]
    sema = c.get("/openapi.json").json()["components"]["schemas"]["BulguDTO"]
    assert {"ipucu", "kural_adi"} <= sema["properties"].keys()


def test_sql_uyarilari_csv_ile_ayni_ve_yazmadan_sonra_guncel(firat):
    motor, c = firat
    csv = api_istemcisi(depo_fabrikasi(Ayarlar(depo_turu="csv"))).get("/api/kampusler/firat/uyarilar").json()
    assert c.get("/api/kampusler/firat/uyarilar").json() == csv
    r = c.delete("/api/kampusler/firat/baglantilar/L0047")          # MUH yalnız yedekle kalır
    yeni = {(u["kural"], u["oge"]) for u in r.json()["uyarilar"]}
    assert ("SPOF", "L0048") in yeni and ("K7-yedek-hat-eksik", "MUH") in yeni   # H2-K8: asıl sonuç "artık SPOF"
    sonra = c.get("/api/kampusler/firat/uyarilar").json()
    assert sonra["sayilar"]["SPOF"] > 25 and ("SPOF", "L0048") in {(u["kural"], u["oge"]) for u in sonra["uyarilar"]}


def test_kablo_turu_tek_kaynak_model_ile_veritabani_ayni(firat):
    motor, c = firat
    d = SqlDeposu(motor, "firat")
    m = KampusModeli.yukle("firat", d).ag
    yazilan = d.baglanti_kablo_turleri()
    assert len(yazilan) == 763
    assert all(m.kablo_turu(l)["ad"] == yazilan[l["link_id"]] for l in m.baglantilar)
    # /docs bulgu 5 (3 Aralık): GET .../baglantilar'daki kablo_turu = veritabanına yazılan, 763 hattın hepsinde
    okunan = {l["kod"]: l["kablo_turu"] for l in c.get("/api/kampusler/firat/baglantilar?hepsi=true").json()}
    assert okunan == yazilan


def test_kablo_katalogunda_azami_uzunluk(firat):
    _, c = firat
    k = {x["ad"]: x["azami_uzunluk_m"] for x in c.get("/api/kampusler/firat/katalog/kablolar").json()}
    assert k == {"Bakır Cat6 1G": 100, "Çok modlu fiber OM4 10G (bina içi)": 400,
                 "Çok modlu fiber OM4 40G (bina içi)": 150, "Tek modlu fiber OS2 10G (binalar arası)": 10000,
                 "Tek modlu fiber OS2 40G (binalar arası)": 10000}
