"""depo/sql_deposu.py: CsvDeposu ile aynı biçimde okur (küçük sentetik kampüs; Docker kapalıysa atlanır).

Fırat'ın tamamıyla yapılan karşılaştırma tests/firat/test_firat_kanitlar.py'dedir.
"""
import pytest

from backend.app.alan.depo_arayuzu import DepoArayuzu, KampusBulunamadi
from backend.app.alan.fark import Degisiklik
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.tests.servisler.test_aktarim_servisi import CIHAZLAR, TOPOLOJI, yaz


# Örnek topolojide koordinatlar "38.10" gibi sonu sıfırlı yazılmış; float olarak saklanınca "38.1"
# döner (aşağıdaki sınır testi). Satır karşılaştırması için koordinatları kısa biçimde yazıyoruz.
TOPOLOJI_KISA = [s.replace("38.10,39.10", "38.1,39.1") for s in TOPOLOJI]


def test_csv_deposuyla_ayni_satirlari_ayni_sirayla_verir(oturum, motor, tmp_path):
    klasor = yaz(tmp_path, topoloji=TOPOLOJI_KISA)
    ice_aktar(oturum, klasor, "ornek")
    sql, csv_ = SqlDeposu(motor, "ornek"), CsvDeposu(klasor)
    assert isinstance(sql, DepoArayuzu)
    assert sql.binalar() == csv_.binalar()
    assert sql.cihazlar() == csv_.cihazlar()
    assert sql.baglantilar() == csv_.baglantilar()
    assert list(sql.cihazlar()[0]) == CIHAZLAR[0].split(",")       # sütun sırası asıl CSV'deki gibi
    assert sql.bina_sekilleri() is None                             # şekil yok → None (CSV'de dosya yok gibi)


def test_olmayan_kampus_kampusbulunamadi_verir(oturum, motor):
    with pytest.raises(KampusBulunamadi):
        SqlDeposu(motor, "yok")


def test_yalniz_kendi_kampusunun_verisini_okur(oturum, motor, tmp_path):
    ice_aktar(oturum, yaz(tmp_path / "a"), "a")
    ice_aktar(oturum, yaz(tmp_path / "b"), "b")                     # aynı kodlar başka kampüste
    assert len(SqlDeposu(motor, "a").cihazlar()) == 2
    assert len(SqlDeposu(motor, "b").baglantilar()) == 1


def test_taslak_degisiklikleri_sirayla_gelir(oturum, motor, tmp_path):
    ana = yaz(tmp_path / "ana")
    taslak = yaz(tmp_path / "taslak", cihazlar=[CIHAZLAR[0], CIHAZLAR[1], CIHAZLAR[2].removesuffix(",1") + ",2"])
    ice_aktar(oturum, ana, "ornek", taslak_klasoru=taslak, taslak_ad="T")
    assert SqlDeposu(motor, "ornek").taslak_degisiklikleri("T") == [("cihaz", Degisiklik("guncelle", "FAK-AS01", {"floor": "2"}))]
    with pytest.raises(LookupError):
        SqlDeposu(motor, "ornek").taslak_degisiklikleri("olmayan")


def test_sinir_koordinat_metni_degil_sayisal_degeri_korunur(oturum, motor, tmp_path):
    """BİLİNEN SINIR (3 Aralık): enlem/boylam veritabanında float (double precision) tutulur.
    "38.10" ile "38.1" aynı sayıdır; geri okunan metin "38.1" olur. Fırat verisinde sonu sıfırlı
    koordinat olmadığı için Fırat dosyaları bayt bayt aynı çıkar (test_firat_kanitlar.py).
    Karar (30 Kasım, ADR-016): float kalır; 38.10 ile 38.1 aynı konumdur (YAGNI)."""
    ice_aktar(oturum, yaz(tmp_path), "ornek")
    vm = SqlDeposu(motor, "ornek").binalar()[0]
    assert (vm["enlem"], vm["boylam"]) == ("38.1", "39.1")
    assert float(vm["enlem"]) == float("38.10")
