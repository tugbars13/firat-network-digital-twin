"""Kabul testi (H2 3a, cihaz taşıma): Fırat'ın veritabanı kopyasında API ile BIDB-CS02 → KUT.

Beklenen (2 Aralık kararı):
- cihazlar ve binalar data/senaryo_b/ ile birebir aynı;
- bağlantılarda uzunluk ve SRLG aynı; fark yalnız 6 hattın uzunluk dayanağı metni (Senaryo B'nin
  "senaryo B sentetik varsayımı" notu);
- kablo türü (CSV'de yok, veritabanında): binalar arası olan L0001/L0009/L0011 çok modlu → tek modlu fibere
  geçer. Senaryo B TASLAĞI uygulanınca da artık aynısı olur (bilinen eksiklik kapandı, ayrıca sınanır);
- geri taşıyınca her şey (kablo türleri dahil) başlangıçla aynı.
Docker kapalıysa atlanır.
"""
import pytest
from sqlmodel import Session

from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI

A, B = CsvDeposu(VERI), CsvDeposu(VERI / "senaryo_b", bina_klasoru=VERI)
SENARYO_B_HATLARI = ["L0001", "L0003", "L0005", "L0007", "L0009", "L0011"]
TEK_MODLU_40 = "Tek modlu fiber OS2 40G (binalar arası)"
TEK_MODLU_10 = "Tek modlu fiber OS2 10G (binalar arası)"
COK_MODLU_40 = "Çok modlu fiber OM4 40G (bina içi)"
COK_MODLU_10 = "Çok modlu fiber OM4 10G (bina içi)"


@pytest.fixture
def firat(motor):
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor, api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    tablolari_bosalt(motor)


def test_cs02_kut_senaryo_b_ile_karsilastirma_ve_geri(firat):
    motor, c = firat
    once_kablo = SqlDeposu(motor, "firat").baglanti_kablo_turleri()
    assert [once_kablo[k] for k in ("L0001", "L0009", "L0011")] == [COK_MODLU_40, COK_MODLU_10, COK_MODLU_10]

    r = c.patch("/api/kampusler/firat/cihazlar/BIDB-CS02", json={"bina": "KUT"})
    assert r.status_code == 200, r.text
    assert (r.json()["kayit"]["building_id"], r.json()["kayit"]["region"]) == ("KUT", "Orta")
    d = SqlDeposu(motor, "firat")
    assert d.cihazlar() == B.cihazlar() and d.binalar() == B.binalar()
    farklar = {(x["link_id"], k) for x, y in zip(d.baglantilar(), B.baglantilar()) for k in x if x[k] != y[k]}
    assert farklar == {(k, "length_basis") for k in SENARYO_B_HATLARI}
    sonra_kablo = d.baglanti_kablo_turleri()
    degisen = {k: (once_kablo[k], sonra_kablo[k]) for k in once_kablo if once_kablo[k] != sonra_kablo[k]}
    assert degisen == {"L0001": (COK_MODLU_40, TEK_MODLU_40), "L0009": (COK_MODLU_10, TEK_MODLU_10),
                       "L0011": (COK_MODLU_10, TEK_MODLU_10)}
    assert d.surum() == 2                                    # tek işlem

    assert c.patch("/api/kampusler/firat/cihazlar/BIDB-CS02", json={"bina": "BIDB"}).status_code == 200
    d = SqlDeposu(motor, "firat")
    assert d.cihazlar() == A.cihazlar() and d.binalar() == A.binalar() and d.baglantilar() == A.baglantilar()
    assert d.baglanti_kablo_turleri() == once_kablo


def test_bilinen_eksiklik_kapandi_senaryo_b_taslagi_da_kablo_turunu_yeniler(firat):
    """Bilinen eksiklik (30 Kasım, plan 4.2): Senaryo B taslağı iki CSV'nin satır farkıdır; CSV'de kablo türü
    olmadığı için taslak uygulanınca L0001/L0009/L0011 binalar arası olduğu hâlde çok modlu KALIYORDU.
    2 Aralık'tan beri depo, cihazın binası değişince bağlı hatların kablo türünü aynı işlemde yeniden seçer;
    taslak da BIDB-CS02'nin bina değişikliğini içerdiği için artık tek modlu olur. Bu test eksikliğin
    kapandığını kanıtlar (H4'te taslak onayı aynı uygula yolunu kullanır)."""
    motor, _ = firat
    d = SqlDeposu(motor, "firat")
    d.uygula(d.taslak_degisiklikleri(TASLAK_AD))
    kablo = d.baglanti_kablo_turleri()
    assert [kablo[k] for k in ("L0001", "L0009", "L0011")] == [TEK_MODLU_40, TEK_MODLU_10, TEK_MODLU_10]
    assert d.baglantilar() == B.baglantilar()          # satırlar Senaryo B ile birebir (Kanıt 4 bozulmadı)
