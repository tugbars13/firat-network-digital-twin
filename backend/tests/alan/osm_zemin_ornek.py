"""UYDURMA Overpass zemin yanıtı (3B Seviye 2). Gerçek bir yerin verisi DEĞİLDİR: koordinatlar (0°, 0°) yakınında,
osm_ornek.py'deki kurgusal kampüsle aynı bölgede. Kutu: güney 0, batı 0, kuzey 0.01, doğu 0.01.

İçerik: bir servis yolu (kutunun içinden dışına taşar), bir bilinmeyen yol türü (atlanır), bir park (alan), bir
spor sahası, bir otopark, yarısı kutu dışında bir orman (kırpılır), iki way'den oluşan delikli göl (relation),
bir dere (çizgi), kapanmamış "park" (atlanır), kutu dışındaki bir yol (atlanır).
"""


def _g(*noktalar):
    return [{"lat": y, "lon": x} for x, y in noktalar]


KARE = [(0.002, 0.002), (0.003, 0.002), (0.003, 0.003), (0.002, 0.003), (0.002, 0.002)]

TAM = {
    "osm3s": {"timestamp_osm_base": "2026-12-14T09:00:00Z"},
    "elements": [
        {"type": "way", "id": 11, "tags": {"highway": "service"}, "geometry": _g((0.001, 0.005), (0.005, 0.005),
                                                                                 (0.012, 0.005), (0.02, 0.005))},
        {"type": "way", "id": 12, "tags": {"highway": "proposed"}, "geometry": _g((0.001, 0.001), (0.002, 0.001))},
        {"type": "way", "id": 13, "tags": {"leisure": "park"}, "geometry": _g(*KARE)},
        {"type": "way", "id": 14, "tags": {"leisure": "pitch", "sport": "soccer"},
         "geometry": _g((0.006, 0.006), (0.007, 0.006), (0.007, 0.007), (0.006, 0.007), (0.006, 0.006))},
        {"type": "way", "id": 15, "tags": {"amenity": "parking"},
         "geometry": _g((0.004, 0.001), (0.005, 0.001), (0.005, 0.0015), (0.004, 0.0015), (0.004, 0.001))},
        {"type": "way", "id": 16, "tags": {"natural": "wood"},
         "geometry": _g((0.008, 0.008), (0.012, 0.008), (0.012, 0.009), (0.008, 0.009), (0.008, 0.008))},
        {"type": "relation", "id": 17, "tags": {"type": "multipolygon", "natural": "water"}, "members": [
            {"type": "way", "role": "outer", "geometry": _g((0.001, 0.007), (0.003, 0.007), (0.003, 0.009))},
            {"type": "way", "role": "outer", "geometry": _g((0.003, 0.009), (0.001, 0.009), (0.001, 0.007))},
            {"type": "way", "role": "inner", "geometry": _g((0.0018, 0.0078), (0.0022, 0.0078), (0.0022, 0.0082),
                                                            (0.0018, 0.0082), (0.0018, 0.0078))},
        ]},
        {"type": "way", "id": 18, "tags": {"waterway": "stream"}, "geometry": _g((0.009, 0.0), (0.009, 0.004))},
        {"type": "way", "id": 19, "tags": {"leisure": "park"}, "geometry": _g((0.0, 0.0), (0.001, 0.0), (0.001, 0.001))},
        {"type": "way", "id": 20, "tags": {"highway": "primary"}, "geometry": _g((0.05, 0.05), (0.06, 0.05))},
    ],
}
