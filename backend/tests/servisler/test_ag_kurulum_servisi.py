"""servisler/ag_kurulum_servisi.py (ADR-039), test veritabanında, uydurma kampüs (Docker kapalıysa atlanır)."""
import pytest
from backend.app.alan.hatalar import Cakisma, KorunanKampus
from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.depo.sql_deposu import SqlDeposu
from backend.app.alan.fark import Degisiklik
from backend.app.servisler.ag_kurulum_servisi import _komut_satiri, planla, yaz
from backend.tests.alan.test_ag_kurulumu import BINALAR, ELLE
from backend.tests.servisler.test_bina_adlari_servisi import servis


@pytest.fixture
def kampus(oturum, motor):
    s = servis(motor)
    for kod in ("firat", "kurgu"):
        s.kampus_deposu.kampus_ekle(kod, kod)
    for b in BINALAR[:6]:                       # B9 kapsam dışı: elle eklenen kampüste kapsam sütunu yok
        s.bina_ekle("kurgu", {k: v for k, v in b.items() if k != "ag_kapsaminda"})
    s.bina_ekle("firat", {k: v for k, v in BINALAR[5].items() if k != "ag_kapsaminda"})
    s.degisiklikleri_isle("firat", [("bina", Degisiklik("guncelle", "BIDB", {"elle_degerler": ELLE["BIDB"]}))])
    return s


def test_ozet_yazmaz_yaz_plani_aynen_yazar(kampus, motor, capsys):
    surum = SqlDeposu(motor, "kurgu").surum()
    plan = planla(kampus, "kurgu")
    assert _komut_satiri(["--kampus", "kurgu"], kampus) == 0 and "hiçbir şey yazılmadı" in capsys.readouterr().out
    assert SqlDeposu(motor, "kurgu").surum() == surum and not SqlDeposu(motor, "kurgu").cihazlar()

    assert _komut_satiri(["--kampus", "kurgu", "--yaz"], kampus) == 0
    depo = SqlDeposu(motor, "kurgu")
    assert depo.surum() == surum + 1                                       # tek işlem
    assert (depo.cihazlar(), depo.baglantilar(), depo.binalar()) == (plan.cihazlar, plan.baglantilar, plan.binalar)
    assert depo.elle_degerler() == ELLE
    kablo = depo.baglanti_kablo_turleri()
    assert kablo == {l["link_id"]: plan.kablo_turu(l)["ad"] for l in plan.baglantilar}      # kural = yazılan
    assert {kablo[l["link_id"]] for l in plan.baglantilar if l["link_type"] == "AP_ACCESS"} == {"Bakır Cat6A PoE 1G"}
    assert "Bakır Cat6A PoE 1G" not in {k["ad"] for k in SqlDeposu(motor, "firat").kablolar()}   # örnek kampüs aynı
    with pytest.raises(Cakisma):
        yaz(kampus, "kurgu")
    depo.kablo_turu_ekle({"ad": "Bakır Cat6A PoE 1G"})                      # ikinci kez: dokunmaz


def test_korunan_kampuse_kurulmaz(kampus, motor):
    with pytest.raises(KorunanKampus):
        yaz(servis(motor, KampusKorumasi(frozenset({"kurgu"}))), "kurgu")
    assert len(SqlDeposu(motor, "kurgu").kablolar()) == 5
