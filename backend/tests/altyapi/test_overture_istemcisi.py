"""altyapi/overture_istemcisi.py: ağa ÇIKMADAN (sahte indirici) klasör ve kaynak.json davranışı (ADR-035).

overturemaps paketi kurulu olmasa da çalışır: indirici dışarıdan verildiğinde paket hiç içe aktarılmaz.
"""
import json

import pytest

from backend.app.altyapi.overture_istemcisi import DOSYALAR, OvertureHatasi, overture_indir
from backend.app.servisler.osm_aktarim_servisi import overture_surumu

KUTU = (0.0, 0.0, 0.01, 0.01)


def sahte_indirici(cagrilar):
    def indir(tur, kutu, surum, hedef):
        cagrilar.append((tur, kutu, surum, hedef.name))
        hedef.write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
    return indir


def test_iki_dosya_ve_kaynak_yazilir_surum_okunur(tmp_path):
    cagrilar = []
    kaynak = overture_indir(KUTU, tmp_path / "ov", "2026-11-18.0", "way/100", indirici=sahte_indirici(cagrilar))
    assert [c[0] for c in cagrilar] == list(DOSYALAR) and {c[2] for c in cagrilar} == {"2026-11-18.0"}
    assert all((tmp_path / "ov" / ad).exists() for ad in DOSYALAR.values())
    assert kaynak["surum"] == "2026-11-18.0" and kaynak["bbox"] == list(KUTU) and kaynak["sinir"] == "way/100"
    assert overture_surumu(tmp_path / "ov") == "2026-11-18.0"          # servis sürümü kaynak.json'dan okur


def test_dolu_klasorun_ustune_yazilmaz(tmp_path):
    (tmp_path / "binalar.geojson").write_text("{}", encoding="utf-8")
    cagrilar = []
    with pytest.raises(OvertureHatasi, match="zaten binalar.geojson"):
        overture_indir(KUTU, tmp_path, "2026-11-18.0", indirici=sahte_indirici(cagrilar))
    assert cagrilar == [] and (tmp_path / "binalar.geojson").read_text(encoding="utf-8") == "{}"


def test_surum_state_dosyasindan(tmp_path):
    """overturemaps CLI'nin bıraktığı .state dosyası da sürüm kaynağıdır (13 Aralık indirmesi böyle)."""
    (tmp_path / "binalar.geojson.state").write_text(json.dumps({"last_release": "2026-11-18.0"}), encoding="utf-8")
    assert overture_surumu(tmp_path) == "2026-11-18.0"
    assert overture_surumu(tmp_path / "yok") is None
