"""servisler/zemin_aktarim_servisi.py: var olan kampüse zemin yazar (kampus.ek["zemin"]), API'den okunur (3B Seviye 2).
Test veritabanında (Docker kapalıysa atlanır); kampüs ve zemin uydurmadır (osm_ornek, osm_zemin_ornek)."""
import json

import pytest
from sqlalchemy import select

from backend.app.alan.osm_kampus import OsmKimligi
from backend.app.alan.osm_zemin import Kutu
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.depo.sql_modelleri import Kampus
from backend.app.servisler.osm_aktarim_servisi import osm_kampus_aktar
from backend.app.servisler.zemin_aktarim_servisi import (ZeminHatasi, _komut_satiri, kampus_kutusu, zemin_kaldir,
                                                        zemin_yaz)
from backend.tests.alan import osm_ornek as o
from backend.tests.alan import osm_zemin_ornek as oz
from backend.tests.conftest import api_istemcisi

KUTU = Kutu(0.0, 0.0, 0.01, 0.01)


@pytest.fixture
def kampus(oturum):
    osm_kampus_aktar(oturum, "kurgu-osm", "Kurgusal (sentetik ağ)", o.TAM, OsmKimligi("way", 100))
    oturum.commit()
    return "kurgu-osm"


def test_zemin_yazilir_api_den_okunur_surum_ve_binalar_degismez(oturum, motor, kampus):
    k = oturum.scalars(select(Kampus).where(Kampus.kod == kampus)).one()
    surum, basliklar = k.surum, k.ek["csv_basliklari"]
    ozet = zemin_yaz(oturum, kampus, oz.TAM, KUTU)
    assert ozet.sayilar == {"yesil": 1, "orman": 1, "saha": 1, "otopark": 1, "su": 2, "yol": 1} and ozet.boyut_kb < 10
    oturum.refresh(k)
    assert k.surum == surum and k.ek["csv_basliklari"] == basliklar      # ağ değişikliği değil; eski ek korunur
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    r = c.get(f"/api/kampusler/{kampus}/zemin")
    assert r.status_code == 200 and len(r.json()["features"]) == 7
    assert "© OpenStreetMap" in r.json()["properties"]["kaynak"]
    assert len(c.get(f"/api/kampusler/{kampus}/binalar").json()) == 5


def test_zemin_kaldirilir_404(oturum, motor, kampus):
    zemin_yaz(oturum, kampus, oz.TAM, KUTU)
    assert zemin_kaldir(oturum, kampus) is True and zemin_kaldir(oturum, kampus) is False
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    assert c.get(f"/api/kampusler/{kampus}/zemin").status_code == 404


def test_firat_ve_olmayan_kampus_reddedilir(oturum):
    with pytest.raises(ZeminHatasi, match="korunan"):
        zemin_yaz(oturum, "firat", oz.TAM, KUTU)
    with pytest.raises(ZeminHatasi, match="yok"):
        kampus_kutusu(oturum, "boyle-bir-kampus-yok")


def test_kutu_sinirdan_pay_ile(oturum, kampus):
    k = kampus_kutusu(oturum, kampus, 0)
    assert (k.guney, k.bati) == (pytest.approx(0.0), pytest.approx(0.0))
    assert kampus_kutusu(oturum, kampus, 500).guney < k.guney


def test_komut_satiri_dosyadan(oturum, motor, kampus, tmp_path, monkeypatch, capsys):
    from backend.app.altyapi import veritabani
    monkeypatch.setattr(veritabani, "motor", lambda: motor)
    yol = tmp_path / "zemin.json"
    yol.write_text(json.dumps(oz.TAM), encoding="utf-8")
    assert _komut_satiri(["--kampus", kampus, "--dosya", str(yol), "--pay", "0"]) == 0
    assert "zemini yazıldı" in capsys.readouterr().out
    assert _komut_satiri(["--kampus", "firat", "--dosya", str(yol)]) == 1


def test_csv_deposunda_zemin_yok(tmp_path):
    assert CsvDeposu(tmp_path).zemin() is None
    (tmp_path / "kampus_zemini.geojson").write_text('{"type": "FeatureCollection", "features": []}', encoding="utf-8")
    assert CsvDeposu(tmp_path).zemin()["features"] == []
