"""alan/bina_sekli.py: taşımada şekil kaydırma (ADR-029).

Ne sınanıyor? Kaydırma şekli BOZMAZ: köşe sayısı ve alan aynı, her köşe tam Δ kadar ötelenir, girdi
değişmez, şekilsiz bina None kalır. Fırat'ın 20 gerçek şekli (17 temsilî + 3 OSM) üzerinde de denenir.
"""
import json
from pathlib import Path

import pytest

from backend.app.alan.bina_sekli import sekli_kaydir

VERI = Path(__file__).resolve().parents[3] / "data"
D_ENLEM, D_BOYLAM = 0.002, -0.003


def alan(halka: list[list[float]]) -> float:
    """Shoelace (ayakkabı bağı) formülü: düzlemsel poligon alanı (derece²). Öteleme alanı değiştirmemeli.
    İlk köşeye göre hesaplanır: 39 × 38 gibi büyük sayıların çarpımındaki yuvarlama, küçük alanı bozmasın."""
    x0, y0 = halka[0][0], halka[0][1]
    yerel = [(x - x0, y - y0) for x, y, *_ in halka]
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(yerel, yerel[1:] + yerel[:1]))) / 2


def halkalar(sekil: dict) -> list[list[list[float]]]:
    """Şekildeki bütün halkalar: geometri (Polygon / MultiPolygon) + parçaların d_poligon ve delik halkaları."""
    g = sekil["geometry"]
    poligonlar = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    sonuc = [h for p in poligonlar for h in p]
    for parca in sekil["properties"].get("parcalar", []):
        sonuc.append(parca["d_poligon"])
        sonuc += parca.get("delik") or []
    return sonuc


def kare(x=39.0, y=38.0, k=0.001, delik=None):
    halka = [[x, y], [x + k, y], [x + k, y + k], [x, y + k], [x, y]]
    return {"type": "Feature",
            "properties": {"kod": "X", "kaynak": "OpenStreetMap", "kat": 3, "yukseklik_m": 10.5,
                           "parcalar": [{"d_poligon": [list(p) for p in halka], "delik": delik,
                                         "yukseklik_m": 10.5, "cam": False}]},
            "geometry": {"type": "Polygon", "coordinates": [[list(p) for p in halka]]}}


def test_her_kose_tam_delta_kadar_otelenir():
    s = kare()
    y = sekli_kaydir(s, D_ENLEM, D_BOYLAM)
    for eski, yeni in zip(halkalar(s), halkalar(y)):
        for (bx, ex), (by, ey) in zip(eski, yeni):
            assert by == pytest.approx(bx + D_BOYLAM) and ey == pytest.approx(ex + D_ENLEM)


def test_kose_sayisi_ve_alan_ayni_ozellikler_korunur():
    s = kare()
    y = sekli_kaydir(s, D_ENLEM, D_BOYLAM)
    assert [len(h) for h in halkalar(y)] == [len(h) for h in halkalar(s)]
    assert [alan(h) for h in halkalar(y)] == pytest.approx([alan(h) for h in halkalar(s)], rel=1e-9)
    # kaynak (OSM atfı), kat, yükseklik aynı kalır
    assert {k: v for k, v in y["properties"].items() if k != "parcalar"} == \
           {k: v for k, v in s["properties"].items() if k != "parcalar"}


def test_girdi_degismez_yeni_sozluk_doner():
    s = kare()
    once = json.dumps(s)
    y = sekli_kaydir(s, D_ENLEM, D_BOYLAM)
    assert json.dumps(s) == once and y is not s


def test_delikli_parca_ve_cok_parcali_geometri():
    """Avlulu bina (delik halkası) ve MultiPolygon: her derinlikteki nokta ötelenir."""
    delik = [[[39.0003, 38.0003], [39.0006, 38.0003], [39.0006, 38.0006], [39.0003, 38.0003]]]
    s = kare(delik=delik)
    s["geometry"] = {"type": "MultiPolygon", "coordinates": [s["geometry"]["coordinates"],
                                                             kare(39.01)["geometry"]["coordinates"]]}
    y = sekli_kaydir(s, D_ENLEM, D_BOYLAM)
    assert y["properties"]["parcalar"][0]["delik"][0][0] == pytest.approx([39.0003 + D_BOYLAM, 38.0003 + D_ENLEM])
    assert y["geometry"]["coordinates"][1][0][0] == pytest.approx([39.01 + D_BOYLAM, 38.0 + D_ENLEM])
    assert [alan(h) for h in halkalar(y)] == pytest.approx([alan(h) for h in halkalar(s)], rel=1e-9)


def test_sekilsiz_bina_none_kalir():
    assert sekli_kaydir(None, D_ENLEM, D_BOYLAM) is None


def test_sifir_kaydirma_sekli_degistirmez():
    s = kare()
    assert sekli_kaydir(s, 0.0, 0.0) == s


def test_firatin_20_sekli_bozulmadan_kayar():
    """Gerçek veri: 17 temsilî (T, U, L, avlu, kademeli ...) + 3 OpenStreetMap şekli."""
    sekiller = json.loads((VERI / "bina_sekilleri.geojson").read_text())["features"]
    assert len(sekiller) == 20
    for s in sekiller:
        y = sekli_kaydir(s, D_ENLEM, D_BOYLAM)
        assert [len(h) for h in halkalar(y)] == [len(h) for h in halkalar(s)], s["properties"]["kod"]
        assert [alan(h) for h in halkalar(y)] == pytest.approx([alan(h) for h in halkalar(s)], rel=1e-6), \
            s["properties"]["kod"]
        assert y["properties"]["kaynak"] == s["properties"]["kaynak"]


# --- kat değişince yükseklik (13 Aralık, ADR-034) ----------------------------------------------------

def test_yukseklik_kat_oraninda_olceklenir_girdi_degismez():
    from backend.app.alan.bina_sekli import sekli_yukselt
    sekil = {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
             "properties": {"kat": 2, "yukseklik_m": 7.0,
                            "parcalar": [{"d_poligon": [[0, 0], [1, 0], [1, 1], [0, 0]], "yukseklik_m": 7.0},
                                         {"d_poligon": [[0, 0], [1, 0], [1, 1], [0, 0]], "yukseklik_m": 4.9, "cam": True}]}}
    yeni = sekli_yukselt(sekil, 2, 5)
    assert yeni["properties"]["yukseklik_m"] == 17.5 and yeni["properties"]["kat"] == 5
    assert [p["yukseklik_m"] for p in yeni["properties"]["parcalar"]] == [17.5, 12.25]   # parçalar arası oran korunur
    assert sekil["properties"]["yukseklik_m"] == 7.0                                      # girdi değişmedi
    assert sekli_yukselt(sekil, 2, 2) is sekil and sekli_yukselt(None, 2, 5) is None


def test_firat_sekilleri_yukseltilebilir():
    from backend.app.alan.bina_sekli import sekli_yukselt
    for f in json.loads((VERI / "bina_sekilleri.geojson").read_text(encoding="utf-8"))["features"]:
        kat = f["properties"]["kat"]
        geri = sekli_yukselt(sekli_yukselt(f, kat, kat * 2), kat * 2, kat)
        assert geri["properties"]["yukseklik_m"] == pytest.approx(f["properties"]["yukseklik_m"])
