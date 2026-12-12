"""Küçük, UYDURMA bir Overpass yanıtı (testler için; gerçek bir yer değildir, koordinatlar kurgusal).

Kampüs sınırı way 100: 0,0 – 0,01 kare (boylam, enlem; derece). İçinde:
  way 201: 0,002×0,001 dikdörtgen, adsız, building=yes                     → Belirsiz
  way 202: aynı şeritte daha doğuda, amenity=library, building:levels=4     → Kütüphane, 4 kat
  way 203: daha kuzeyde, adında "Fakültesi", building=university            → Fakülte
  relation 301: avlulu bina (dış kare + iç kare), building=yes, leisure=sports_centre → Spor tesisi
  way 204: kapalı değil ve 2 noktalı (bozuk) → atlanır
  way 205: building=apartments, building:levels="3;4"                       → Diğer, 3 kat
"""


def nokta(lon, lat):
    return {"lon": lon, "lat": lat}


def kare(x0, y0, x1, y1):
    """Kapalı dikdörtgen halkası (Overpass 'geometry' biçimi; ilk nokta sonda tekrar)."""
    return [nokta(x0, y0), nokta(x1, y0), nokta(x1, y1), nokta(x0, y1), nokta(x0, y0)]


SINIR = {"type": "way", "id": 100, "tags": {"amenity": "university", "name": "Kurgusal Üniversite"},
         "geometry": kare(0.0, 0.0, 0.01, 0.01)}


def yanit(*ogeler, sinir=SINIR):
    return {"osm3s": {"timestamp_osm_base": "2026-12-12T20:18:20Z"},
            "elements": ([sinir] if sinir else []) + list(ogeler)}


GUNEY_BATI = {"type": "way", "id": 201, "tags": {"building": "yes"}, "geometry": kare(0.001, 0.001, 0.003, 0.002)}
GUNEY_DOGU = {"type": "way", "id": 202, "tags": {"building": "yes", "amenity": "library", "building:levels": "4"},
              "geometry": kare(0.006, 0.001, 0.007, 0.002)}
KUZEY = {"type": "way", "id": 203, "tags": {"building": "university", "name": "Kurgu Mühendislik Fakültesi"},
         "geometry": kare(0.004, 0.008, 0.005, 0.009)}
AVLULU = {"type": "relation", "id": 301, "tags": {"type": "multipolygon", "building": "yes", "leisure": "sports_centre"},
          "members": [{"type": "way", "ref": 1, "role": "outer", "geometry": kare(0.002, 0.004, 0.006, 0.006)},
                      {"type": "way", "ref": 2, "role": "inner", "geometry": kare(0.003, 0.0045, 0.004, 0.0055)}]}
BOZUK = {"type": "way", "id": 204, "tags": {"building": "yes"}, "geometry": [nokta(0.008, 0.008), nokta(0.009, 0.008)]}
LOJMAN = {"type": "way", "id": 205, "tags": {"building": "apartments", "building:levels": "3;4"},
          "geometry": kare(0.008, 0.001, 0.009, 0.0015)}

TAM = yanit(GUNEY_DOGU, KUZEY, GUNEY_BATI, AVLULU, BOZUK, LOJMAN)
