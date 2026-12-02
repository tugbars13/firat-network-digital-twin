"""alan/cihaz_tasima.py: cihaz başka binaya taşınınca hatlarının uzunluğu, dayanağı ve SRLG'si.

Kabul (Docker'sız): Fırat'ta BIDB-CS02 → KUT taşıması data/senaryo_b/ ile aynı 7 kaydı değiştirir;
tek fark 6 hattın uzunluk dayanağı METNİDİR (Senaryo B "senaryo B sentetik varsayımı" notu yazar).
Geri taşıyınca veri A ile birebir aynı. Kablo türü (veritabanı) tests/firat/test_firat_cihaz_tasima.py'de.
"""
from pathlib import Path

import pytest

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.cihaz_tasima import K9_DAYANAGI, beklenen_srlg, tasima_degisiklikleri
from backend.app.alan.geo import mesafe
from backend.app.depo.csv_deposu import CsvDeposu
from backend.tests.alan.ornek_ag import tam_kampus

VERI = Path(__file__).resolve().parents[3] / "data"
SENARYO_B_HATLARI = ["L0001", "L0003", "L0005", "L0007", "L0009", "L0011"]


def test_srlg_adlandirmasi():
    assert beklenen_srlg("BIDB", "KUT") == "SRLG-BIDB-KUT" and beklenen_srlg("MUH", "MUH") == "SITE-MUH"


def test_firat_cs02_kut_senaryo_b_ile_ayni_yalniz_dayanak_metni_farkli():
    a, b = CsvDeposu(VERI), CsvDeposu(VERI / "senaryo_b", bina_klasoru=VERI)
    m = AgModeli(a.binalar(), a.cihazlar(), a.baglantilar())
    liste = tasima_degisiklikleri(m, "BIDB-CS02", "KUT", 1.3)
    assert [(v, d.kod) for v, d in liste] == [("cihaz", "BIDB-CS02")] + [("baglanti", k) for k in SENARYO_B_HATLARI]
    sonra = m.uygula(liste)
    assert sonra.cihazlar == b.cihazlar()
    farklar = {(x["link_id"], k) for x, y in zip(sonra.baglantilar, b.baglantilar()) for k in x if x[k] != y[k]}
    assert farklar == {(k, "length_basis") for k in SENARYO_B_HATLARI}      # uzunluk ve SRLG birebir aynı
    assert {l["length_basis"] for l in sonra.baglantilar if l["link_id"] in SENARYO_B_HATLARI} == {K9_DAYANAGI}


def test_firat_geri_tasiyinca_veri_a_ile_ayni():
    a = CsvDeposu(VERI)
    m = AgModeli(a.binalar(), a.cihazlar(), a.baglantilar())
    kut = m.uygula(tasima_degisiklikleri(m, "BIDB-CS02", "KUT", 1.3))
    geri = kut.uygula(tasima_degisiklikleri(kut, "BIDB-CS02", "BIDB", 1.3))
    assert geri.cihazlar == a.cihazlar() and geri.baglantilar == a.baglantilar()


def test_bina_ici_hat_binalar_arasi_olur_elle_srlg_korunur():
    """X-AS02 X'ten Y'ye: halka (L8) ve AP hattı (L10) binalar arası olur (K9 uzunluk, SITE-X → SRLG-X-Y);
    L7'nin SRLG'si ('SRLG-X-D2') ve L10'un boş SRLG'si adlandırmaya uymuyor (elle verilmiş sayılır) → dokunulmaz."""
    m = AgModeli(*tam_kampus())
    liste = tasima_degisiklikleri(m, "X-AS02", "Y", 1.3, ek_alanlar={"building_id": "Y", "floor": "2"})
    assert liste[0][1].veri == {"building_id": "Y", "floor": "2", "region": "Orta"}
    hat = {d.kod: d.veri for v, d in liste if v == "baglanti"}
    x, y, b2 = m.bul("bina", "X"), m.bul("bina", "Y"), m.bul("bina", "B2")
    assert hat["L8"] == {"fiber_length_m": str(mesafe(x, y)), "length_basis": K9_DAYANAGI, "srlg": "SRLG-X-Y"}
    assert hat["L7"] == {"fiber_length_m": str(mesafe(y, b2))}
    assert hat["L10"]["length_basis"] == K9_DAYANAGI and "srlg" not in hat["L10"]   # boş SRLG grubu yok: dokunulmaz


def test_ayni_bina_yalniz_ek_alanlar_olmayan_bina_hata():
    m = AgModeli(*tam_kampus())
    assert tasima_degisiklikleri(m, "X-AS02", "X", 1.3) == []
    assert [d.veri for _, d in tasima_degisiklikleri(m, "X-AS02", "X", 1.3, {"building_id": "X", "floor": "2"})] == [{"floor": "2"}]
    with pytest.raises(ValueError, match="YOK"):
        tasima_degisiklikleri(m, "X-AS02", "YOK", 1.3)
