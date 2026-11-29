"""REG: Fırat örnek kampüsü verisinin değişmediğini sınar (yalnız Fırat'ta anlamlı).

Neden ayrı klasör? Bu sayılar genel kural değildir; başka bir kampüste farklı olur.
Genel kurallar backend/tests/alan/ altında, Fırat'a özgü beklentiler burada durur.
"""
from pathlib import Path

from backend.app.alan.geo import mesafe
from backend.app.depo.csv_deposu import CsvDeposu

KOK = Path(__file__).resolve().parents[3]


def test_firat_verisi_sayilari():
    """Fırat örnek kampüsü 20 bina, 733 cihaz, 763 bağlantı; Senaryo B de 733/763."""
    d = CsvDeposu(KOK / "data")
    assert (len(d.binalar()), len(d.cihazlar()), len(d.baglantilar())) == (20, 733, 763)
    b = CsvDeposu(KOK / "data" / "senaryo_b", bina_klasoru=KOK / "data")
    assert (len(b.binalar()), len(b.cihazlar()), len(b.baglantilar())) == (20, 733, 763)


def test_firat_L0002_uzunlugu():
    """Fırat örnek verisinde MUH-DS01 → BIDB-CS01 hattı (L0002) 1663 m'dir (K9)."""
    depo = CsvDeposu(KOK / "data")
    bina = {b["kod"]: b for b in depo.binalar()}
    l = next(x for x in depo.baglantilar() if x["link_id"] == "L0002")
    assert l["fiber_length_m"] == "1663"
    assert mesafe(bina["MUH"], bina["BIDB"]) == 1663
