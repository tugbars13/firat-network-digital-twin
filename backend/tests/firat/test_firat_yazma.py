"""REG: Fırat'ın veritabanı kopyasına yazma yolu (SqlDeposu.uygula) ile Senaryo B uygulanır.

Kanıt 4'ün veritabanı hâli: Senaryo B taslağının 7 değişikliği, H2'nin yazma yolundan (aynı
uygula metodu; H4'te taslak onayı da bunu çağıracak) asıl tablolara yazılınca, veritabanından
okunan satırlar data/senaryo_b/ CSV'leriyle birebir aynı olmalı. Böylece "taslak onayı Fırat'ı
doğru değiştirir" daha H4 gelmeden kanıtlanır. Test veritabanında koşar; Docker kapalıysa atlanır.
"""
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu
from backend.tests.firat.conftest import TASLAK_AD, VERI


def test_senaryo_b_yazma_yoluyla_uygulaninca_senaryo_b_klasoru(firat_veritabaninda):
    d = SqlDeposu(firat_veritabaninda, "firat")
    degisiklikler = d.taslak_degisiklikleri(TASLAK_AD)
    assert len(degisiklikler) == 7 and d.surum() == 1
    d.uygula(degisiklikler)
    b = CsvDeposu(VERI / "senaryo_b", bina_klasoru=VERI)
    assert d.cihazlar() == b.cihazlar()
    assert d.baglantilar() == b.baglantilar()
    assert d.binalar() == b.binalar()
    assert d.surum() == 2
