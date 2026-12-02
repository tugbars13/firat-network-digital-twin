"""REG: Fırat'ın veritabanı kopyasında cihaz ekle/sil (H2 3a), API üzerinden.

- Varsayılanlarla eklenen AP, Fırat'ın düzenini sürdürür (MUH-AP065, 10.2.3.65); silinince veri
  CSV ile birebir aynı (Fırat REG bozulmuyor).
- İçe aktarılan her cihazın modeli türünün tohum modelidir (katalog_id).
- Bağlantılı dağıtım switch'i önce 409 + liste.
Her test Fırat'ı yeniden içe aktarır; Docker kapalıysa atlanır.
"""
import pytest
from sqlmodel import Session

from backend.app.depo.aktarim_eslemesi import katalog_modeli
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI

ADRES = "/api/kampusler/firat/cihazlar"
CSV = CsvDeposu(VERI)


@pytest.fixture
def firat(motor):
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor, api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    tablolari_bosalt(motor)


def test_ap_ekle_firat_duzeninde_sil_veri_ayni(firat):
    motor, c = firat
    r = c.post(ADRES, json={"bina": "MUH", "tur": "AP", "kat": 5})
    assert r.status_code == 201, r.text
    k = r.json()["kayit"]
    assert (k["device_id"], k["management_ip"], k["region"], k["layer"]) == ("MUH-AP065", "10.2.3.65", "Batı", "Kablosuz")
    muh = next(b for b in c.get("/api/kampusler/firat/binalar").json() if b["kod"] == "MUH")
    assert muh["ap"] == 65
    assert c.delete(f"{ADRES}/MUH-AP065").status_code == 200
    d = SqlDeposu(motor, "firat")
    assert d.cihazlar() == CSV.cihazlar() and d.binalar() == CSV.binalar() and d.baglantilar() == CSV.baglantilar()


def test_iceri_aktarilan_cihazlarin_modeli_turun_tohum_modeli(firat):
    motor, _ = firat
    modeller = SqlDeposu(motor, "firat").cihaz_modelleri()
    assert len(modeller) == 733
    assert all(modeller[d["device_id"]] == katalog_modeli(d["device_type"]) for d in CSV.cihazlar())


def test_dagitim_switchi_once_409_liste(firat):
    motor, c = firat
    r = c.delete(f"{ADRES}/MUH-DS01")
    assert r.status_code == 409
    beklenen = [l["link_id"] for l in CSV.baglantilar() if "MUH-DS01" in (l["source_device"], l["target_device"])]
    assert r.json()["ayrinti"]["baglantilar"] == beklenen and len(beklenen) > 2
    assert SqlDeposu(motor, "firat").surum() == 1


def test_bina_kati_cihazlarin_altina_indirilemez_422(firat):
    _, c = firat
    r = c.patch("/api/kampusler/firat/binalar/MUH", json={"kat": 1})
    assert r.status_code == 422 and {h["kural"] for h in r.json()["hatalar"]} == {"cihaz-bina-kat"}
