"""REG: Veriden bulunan roller, Fırat'ta eskiden koda yazılı sabitlerle birebir aynı mı?

29 Kasım'a kadar doğrulayıcıda "BIDB", "BIDB-CS01/02", "BIDB-SS01", ("MUH","TEK","REK") ve
"SRLG-{ds}-BIDB" sabitleri vardı. Artık Ctx ve physical_events bunları veriden bulur. Bu
testler "Fırat'ta sonuç aynı" kabul ölçütünün birim düzeyindeki kanıtıdır (golden master
ise raporun tamamı düzeyindeki kanıttır).
"""
from pathlib import Path

from backend.app.alan.graf import Ctx
from backend.app.alan.senaryolar import physical_events
from backend.app.depo.csv_deposu import CsvDeposu

KOK = Path(__file__).resolve().parents[3]


def ctx_a():
    d = CsvDeposu(KOK / "data")
    return Ctx(d.binalar(), d.cihazlar(), d.baglantilar())


def ctx_b():
    d = CsvDeposu(KOK / "data" / "senaryo_b", bina_klasoru=KOK / "data")
    return Ctx(d.binalar(), d.cihazlar(), d.baglantilar())


def test_roller_eski_sabitlerle_ayni():
    c = ctx_a()
    assert c.veri_merkezi == "BIDB"
    assert c.cores == ["BIDB-CS01", "BIDB-CS02"]
    assert c.sunucu_switchleri == ["BIDB-SS01", "BIDB-SS02"]
    assert c.dagitimlar == ["MUH-DS01", "TEK-DS01", "REK-DS01"]


def test_senaryo_b_veri_merkezi_yine_bidb():
    # B'de CS02 KUT'ta: çekirdekler 1–1 bölünür; sunucu switch'leri BIDB'de olduğu için karar BIDB
    assert ctx_b().veri_merkezi == "BIDB"


def test_fiziksel_olaylar_eski_metinlerle_ayni():
    assert [e[0] for e in physical_events(ctx_a())] == [
        "BIDB binası tümüyle devre dışı (enerji, yangın, su baskını)",
        "CS01 ve CS02 aynı anda arızalı (cihaz arızası)",
        "MUH–BIDB fiber güzergâhı kazıda kesildi (SRLG-MUH-BIDB, 2 hat)",
        "TEK–BIDB fiber güzergâhı kazıda kesildi (SRLG-TEK-BIDB, 2 hat)",
        "REK–BIDB fiber güzergâhı kazıda kesildi (SRLG-REK-BIDB, 2 hat)",
    ]


def test_senaryo_b_srlg_tek_hat():
    # B'de her dağıtımın yalnız CS01 hattı BIDB güzergâhında kalır (CS02 hattı KUT'a gider)
    E = physical_events(ctx_b())
    assert [e[0] for e in E if "güzergâhı" in e[0]] == [
        f"{ds}–BIDB fiber güzergâhı kazıda kesildi (SRLG-{ds}-BIDB, 1 hat)" for ds in ("MUH", "TEK", "REK")
    ]
