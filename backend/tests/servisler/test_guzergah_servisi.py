"""servisler/guzergah_servisi.py (ADR-040), test veritabanında, uydurma kampüs (Docker kapalıysa atlanır)."""
import subprocess
import sys

import pytest
from sqlalchemy.orm import Session

from backend.app.alan.hatalar import KorunanKampus
from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.api.semalar import baglanti_satirina, baglanti_yaniti
from backend.app.depo.sql_deposu import SqlDeposu
from backend.app.depo.sql_modelleri import Kampus
from backend.app.servisler.ag_kurulum_servisi import yaz as ag_yaz
from backend.app.servisler.guzergah_servisi import _komut_satiri, planla, yaz
from backend.tests.alan.test_guzergah import yol, zemin
from backend.tests.servisler.test_ag_kurulum_servisi import kampus  # noqa: F401  (fixture)
from backend.tests.servisler.test_bina_adlari_servisi import servis

ZEMIN = zemin(yol((-0.001, 38.0003), (0.01, 38.0003), (0.022, 38.0003)))      # bütün binaların kuzeyinden tek yol


@pytest.fixture
def agli(kampus, motor):  # noqa: F811
    ag_yaz(kampus, "kurgu")
    return kampus


def zemin_koy(motor, s):
    with Session(motor) as o:
        k = o.get(Kampus, SqlDeposu(motor, "kurgu").kampus_id)
        k.ek = {**k.ek, "zemin": ZEMIN}
        o.commit()
    s.onbellek.temizle("kurgu")


def test_zemin_yoksa_yazmadan_durur(agli, capsys):
    assert _komut_satiri(["--kampus", "kurgu", "--yaz"], agli) == 1
    assert "zemin" in capsys.readouterr().err


def test_tablo_yazmaz_yaz_plani_aynen_yazar(agli, motor, capsys, tmp_path):
    zemin_koy(motor, agli)
    once = SqlDeposu(motor, "kurgu")
    surum, hatlar = once.surum(), once.baglantilar()
    _, plan = planla(agli, "kurgu")
    assert _komut_satiri(["--kampus", "kurgu", "--disa", str(tmp_path / "plan")], agli) == 0
    cikti = capsys.readouterr().out
    assert "hiçbir şey yazılmadı" in cikti and "aynı yoldan geçiyor" in cikti
    assert (SqlDeposu(motor, "kurgu").surum(), SqlDeposu(motor, "kurgu").baglantilar()) == (surum, hatlar)
    d = subprocess.run([sys.executable, "scripts/topoloji_dogrula.py", "--genel", str(tmp_path / "plan")],
                       capture_output=True, text=True)
    assert "Binalar arası fiber uzunlukları" in d.stdout
    assert not [s for s in d.stdout.splitlines() if s.startswith("HATA") and "iber" in s], d.stdout

    assert _komut_satiri(["--kampus", "kurgu", "--yaz"], agli) == 0
    depo = SqlDeposu(motor, "kurgu")
    assert depo.surum() == surum + 1 and (depo.baglantilar(), depo.binalar()) == (plan.baglantilar, plan.binalar)
    yaz(agli, "kurgu")                                                     # tekrar: değişiklik yok, sürüm aynı
    assert SqlDeposu(motor, "kurgu").surum() == surum + 1

    hat = next(l for l in depo.baglantilar() if l["route"])                # API: geometri liste olarak, kayıpsız
    y = baglanti_yaniti(hat)
    assert y["guzergah"][0] == [float(x) for x in hat["route"].split(";")[0].split(" ")]
    assert baglanti_satirina(y) == hat
    assert baglanti_yaniti({"route": ""}) == {"guzergah": None}


def test_korunan_kampuse_yazilmaz(agli, motor):
    zemin_koy(motor, agli)
    with pytest.raises(KorunanKampus):
        yaz(servis(motor, KampusKorumasi(frozenset({"kurgu"}))), "kurgu")
    assert all("route" not in l for l in SqlDeposu(motor, "kurgu").baglantilar())
