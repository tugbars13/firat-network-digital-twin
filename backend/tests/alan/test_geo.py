"""alan/geo.py: K9 fiber uzunluğu hesabı."""
from pathlib import Path

from backend.app.alan.geo import mesafe
from backend.app.depo.csv_deposu import CsvDeposu

KOK = Path(__file__).resolve().parents[3]
A = {"enlem": "38.6775", "boylam": "39.1965"}
B = {"enlem": "38.6800", "boylam": "39.2000"}


def test_ayni_nokta_sifir():
    assert mesafe(A, A) == 0


def test_simetrik():
    assert mesafe(A, B) == mesafe(B, A)


def test_katsayi_olcekler():
    # Katsayı 1 → kuş uçuşu; 1,3 → yaklaşık %30 fazlası (yuvarlama payı ±1 m)
    kus = mesafe(A, B, katsayi=1)
    assert abs(mesafe(A, B, katsayi=1.3) - kus * 1.3) <= 1
    assert mesafe(A, B) == mesafe(A, B, katsayi=1.3)      # varsayılan K9 katsayısı 1,3


def test_metin_ve_sayi_ayni_sonuc():
    # CSV'den gelen değerler metindir; sayı verilse de sonuç aynı olmalı
    assert mesafe(A, B) == mesafe({k: float(v) for k, v in A.items()}, {k: float(v) for k, v in B.items()})


def test_firat_L0002_uzunlugu():
    """REG: Fırat örnek verisinde MUH-DS01 → BIDB-CS01 hattı (L0002) 1663 m'dir."""
    depo = CsvDeposu(KOK / "data")
    bina = {b["kod"]: b for b in depo.binalar()}
    l = next(x for x in depo.baglantilar() if x["link_id"] == "L0002")
    assert l["fiber_length_m"] == "1663"
    assert mesafe(bina["MUH"], bina["BIDB"]) == 1663
