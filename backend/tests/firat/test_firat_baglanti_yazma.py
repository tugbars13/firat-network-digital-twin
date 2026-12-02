"""Fırat'ın veritabanı kopyasında bağlantı yazma (parça 4a), API üzerinden. Docker kapalıysa atlanır.

- L0047 (MUH'un birincil bina hattı) silinip yeni üst hat eklenince PRIMARY olur (rol eksik olana göre).
- MUH'un yedek hattı (L0048) birincil yapılınca eski birincil (L0047) aynı işlemde yedek olur; bina iki hatlı
  kalır, yeni uyarı yok; geri alınca başlangıçla birebir.
- Yeni binalar arası hat K9 ile doğru uzunlukta ve tek modlu fiberde (plan 7 Ara ölçütü).
- Dolu AP'ye kablo API'den 409 (port-dolu).
"""
import pytest
from sqlmodel import Session

from backend.app.alan.geo import mesafe
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI

A = CsvDeposu(VERI)
ADRES = "/api/kampusler/firat/baglantilar"


@pytest.fixture
def firat(motor):
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor, api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    tablolari_bosalt(motor)


def test_birincil_silinip_yeni_ust_hat_primary_olur(firat):
    _, c = firat
    r = c.delete(f"{ADRES}/L0047")
    assert r.status_code == 200
    assert ("K7-yedek-hat-eksik", "MUH") in {(u["kural"], u["oge"]) for u in r.json()["uyarilar"]}  # yalnız yedek kaldı
    # 4c: yalnız yedeği kalan MUH kapasite hesabından düşmez (yedek birincil sayılır); özet "iyileşme" göstermez
    oz = r.json()["ozet"]
    assert oz["sonra"]["asiri_abonelik_20_1"] == oz["once"]["asiri_abonelik_20_1"]
    assert ("20:1-asimi", "MUH") in {(u["kural"], u["oge"]) for u in c.get("/api/kampusler/firat/uyarilar").json()["uyarilar"]}
    r = c.post(ADRES, json={"uclar": ["MUH-AS01", "MUH-DS01"]})
    assert r.status_code == 201
    k = r.json()["kayit"]
    assert (k["link_id"], k["primary_or_backup"], k["link_type"], k["fiber_length_m"]) == ("L0764", "PRIMARY", "BUILDING_UPLINK", "")
    assert r.json()["ozet"]["sonra"]["yedeksiz_bina"] == r.json()["ozet"]["once"]["yedeksiz_bina"] - 1
    assert r.json()["uyarilar"] == []          # 4c öncesi burada yapay bir "yeni" 20:1 (MUH) uyarısı dönüyordu


def test_yedek_birincil_yer_degistirme_ve_geri_birebir(firat):
    motor, c = firat
    r = c.patch(f"{ADRES}/L0048", json={"yedek": False})
    assert r.status_code == 200
    g = r.json()
    assert g["uyarilar"] == [] and g["ozet"]["once"]["yedeksiz_bina"] == g["ozet"]["sonra"]["yedeksiz_bina"]
    roller = {l["link_id"]: l["primary_or_backup"] for l in SqlDeposu(motor, "firat").baglantilar()}
    assert (roller["L0047"], roller["L0048"]) == ("BACKUP", "PRIMARY")
    assert SqlDeposu(motor, "firat").surum() == 2                       # iki hat, tek işlem
    assert c.patch(f"{ADRES}/L0048", json={"yedek": True}).status_code == 200
    d = SqlDeposu(motor, "firat")
    assert d.baglantilar() == A.baglantilar() and d.binalar() == A.binalar()


def test_yeni_binalar_arasi_hat_k9_uzunlugunda_tek_modlu(firat):
    motor, c = firat
    c.delete(f"{ADRES}/L0047")
    r = c.post(ADRES, json={"uclar": ["MUH-AS01", "TEK-DS01"]})      # MUH → Orta dağıtım (binalar arası)
    assert r.status_code == 201, r.text
    binalar = {b["kod"]: b for b in A.binalar()}
    k = r.json()["kayit"]
    assert k["fiber_length_m"] == str(mesafe(binalar["MUH"], binalar["TEK"])) and k["srlg"] == "SRLG-MUH-TEK"
    assert SqlDeposu(motor, "firat").baglanti_kablo_turleri()[k["link_id"]] == "Tek modlu fiber OS2 10G (binalar arası)"


def test_dolu_apye_kablo_api_409(firat):
    _, c = firat
    r = c.post(ADRES, json={"uclar": ["MUH-AP001", "MUH-AS03"]})
    assert r.status_code == 409 and [h["kural"] for h in r.json()["hatalar"]] == ["port-dolu"]
