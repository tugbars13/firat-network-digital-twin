"""alan/osm_zemin.py: Overpass zemin yanıtı → sınıflı, kırpılmış GeoJSON (3B Seviye 2). Yalnız uydurma örnek."""
import json

import pytest

from backend.app.alan.osm_zemin import (SINIFLAR, YOL_GENISLIGI, Kutu, OsmZeminHatasi, cizgi_kirp, halka_kirp,
                                        halkalari_birlestir, kutu_genislet, sinif_bul, zemin_donustur, zemin_sorgusu)
from backend.tests.alan import osm_zemin_ornek as o

KUTU = Kutu(0.0, 0.0, 0.01, 0.01)


def test_siniflar_ve_sayilar():
    z = zemin_donustur(o.TAM, KUTU)
    assert z.sayilar == {"yesil": 1, "orman": 1, "saha": 1, "otopark": 1, "su": 2, "yol": 1}
    assert z.osm_tarihi == "2026-12-14T09:00:00Z"
    # Sıra SINIFLAR sırasıdır (3B çizim sırası: yol en üstte)
    sira = [SINIFLAR.index(f["properties"]["sinif"]) for f in z.features]
    assert sira == sorted(sira)


def test_yol_kirpilir_ve_genislik_siniftan():
    yol = [f for f in zemin_donustur(o.TAM, KUTU).features if f["properties"]["sinif"] == "yol"]
    assert len(yol) == 1 and yol[0]["properties"]["genislik"] == YOL_GENISLIGI["service"]
    # Kutudan çıkan ilk nokta kalır (kenarda kesik bitmesin), ötesi atılır
    assert yol[0]["geometry"]["coordinates"] == [[0.001, 0.005], [0.005, 0.005], [0.012, 0.005]]


def test_orman_kutuya_kirpilir():
    orman = next(f for f in zemin_donustur(o.TAM, KUTU).features if f["properties"]["sinif"] == "orman")
    halka = orman["geometry"]["coordinates"][0]
    assert max(p[0] for p in halka) == pytest.approx(0.01) and halka[0] == halka[-1]


def test_coklu_alan_birlestirilir_delik_korunur():
    gol = next(f for f in zemin_donustur(o.TAM, KUTU).features if f["geometry"]["type"] == "Polygon"
               and f["properties"]["sinif"] == "su")
    assert len(gol["geometry"]["coordinates"]) == 2          # dış halka + delik


def test_dere_cizgi_genislikli():
    dere = next(f for f in zemin_donustur(o.TAM, KUTU).features if f["geometry"]["type"] == "LineString"
                and f["properties"]["sinif"] == "su")
    assert dere["properties"]["genislik"] == 2.5


@pytest.mark.parametrize("etiket,kapali,beklenen", [
    ({"highway": "residential"}, False, ("yol", 6)),
    ({"highway": "proposed"}, False, None),
    ({"leisure": "park"}, False, None),                       # kapanmamış alan doldurulamaz
    ({"natural": "wood"}, True, ("orman", None)),
    ({"amenity": "parking"}, True, ("otopark", None)),
    ({"highway": "pedestrian", "area": "yes"}, True, None),   # yaya meydanı alanı: yol değil, sınıfsız
    ({"building": "yes"}, True, None),
])
def test_sinif_bul(etiket, kapali, beklenen):
    assert sinif_bul(etiket, kapali) == beklenen


def test_kirpma_yardimcilari():
    assert cizgi_kirp([(0.02, 0.02), (0.03, 0.03)], KUTU) == []
    assert halka_kirp([(0.02, 0.02), (0.03, 0.02), (0.03, 0.03)], KUTU) == []
    kare = halka_kirp([(-0.005, 0.002), (0.005, 0.002), (0.005, 0.004), (-0.005, 0.004)], KUTU)
    assert min(p[0] for p in kare) == 0.0 and len(kare) == 4
    a, b, c = (0, 0), (1, 0), (1, 1)
    assert halkalari_birlestir([[a, b], [c, b], [c, a]]) == [[a, b, c]]
    assert halkalari_birlestir([[a, b], [b, c]]) == []         # kapanmayan atılır


def test_kutu_ve_sorgu():
    k = kutu_genislet([(39.17, 38.67), (39.20, 38.69)], 0)
    assert (k.guney, k.bati, k.kuzey, k.dogu) == (38.67, 39.17, 38.69, 39.20)
    genis = kutu_genislet([(0.0, 0.0)], 111.32)
    assert genis.kuzey == pytest.approx(0.001)
    q = zemin_sorgusu(KUTU)
    assert q.startswith("[out:json]") and "[bbox:0.0000000,0.0000000,0.0100000,0.0100000]" in q
    assert 'way["highway"]' in q and "out geom tags;" in q
    with pytest.raises(OsmZeminHatasi):
        kutu_genislet([])


def test_bozuk_yanit_ve_geojson_bicimi():
    with pytest.raises(OsmZeminHatasi):
        zemin_donustur({"x": 1}, KUTU)
    g = zemin_donustur(o.TAM, KUTU).geojson()
    assert g["type"] == "FeatureCollection" and "© OpenStreetMap katkıcıları (ODbL)" in g["properties"]["kaynak"]
    assert g["properties"]["kutu"] == [0.0, 0.0, 0.01, 0.01] and g["properties"]["siniflar"] == list(SINIFLAR)
    json.dumps(g)                                             # JSONB'ye yazılabilir
