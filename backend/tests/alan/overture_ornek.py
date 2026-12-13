"""Küçük, UYDURMA Overture bina ve yer verisi (testler için; gerçek bir yer değildir, koordinatlar kurgusal).

Biçim overturemaps'in GeoJSON çıktısıyla aynıdır (kimlik özellik dışında 'id'; sources listesi; names.primary; bazı
yazıcılarda iç içe alanlar JSON metni). Gerçek Fırat verisi test klasörüne GİRMEZ (13 Aralık kararı, ODbL).

Kampüs sınırı tests/alan/osm_ornek.py'deki way 100: 0,0 – 0,01 kare (≈ 1,1 km × 1,1 km). İçinde 9 bina:
  OSM_ADLI      OpenStreetMap, kendi adı "Kurgu Mühendislik Fakültesi", class university  → ad kaynağı OSM, Fakülte
  AVLULU        OpenStreetMap, avlulu (delikli), num_floors 4, adsız                      → 4 kat (kaynaktan), Bina N
  KUCUK_SINIFLI OpenStreetMap, ≈ 31 m², class transformer_tower, adsız                   → eşikte de alınır (sınıflı)
  VETERINER     Microsoft, adsız; içinde 3 yer: fakülte (0,9, Meta) ✓, ATM (0,95) ✗ kategori,
                dekanlık (0,5) ✗ güven                                                    → ad Meta yerinden, Fakülte
  KITAPLIK      Microsoft; içinde kütüphane yeri (0,8, AllThePlaces)                      → Kütüphane (yer türünden)
  DUSUK_GUVEN   Microsoft; içinde güveni 0,6 fakülte yeri                                 → Bina N (eşik 0,7)
  KUCUK_ADSIZ   Microsoft, ≈ 31 m², hiçbir şey                                            → eşik 100'de ELENİR
  KUCUK_YERLI   Microsoft, ≈ 31 m², içinde "campus_building" yeri                         → eşikte de alınır (yerli)
  GOOGLE        Google Open Buildings; iç içe alanları JSON metni                         → biçim farkı okunur
Dışarıda: DISARIDA (merkezi sınırın dışında). Ayrıca nokta geometrili bozuk bir kayıt (atlanır).
100 m² altında: 3 (KUCUK_*). Yerlerden biri (KAMPUS_DISI_YER) sınır dışında: hiçbir binaya ad vermez.
"""
import json

from backend.tests.alan.osm_ornek import SINIR

ODBL = "ODbL-1.0"


def poligon(x0, y0, x1, y1, delik=None):
    dis = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
    halkalar = [dis]
    if delik:
        a0, b0, a1, b1 = delik
        halkalar.append([[a0, b0], [a0, b1], [a1, b1], [a1, b0], [a0, b0]])
    return {"type": "Polygon", "coordinates": halkalar}


def kaynak(dataset, record_id, lisans=ODBL):
    return [{"property": "", "dataset": dataset, "license": lisans, "record_id": record_id, "provider": "x"}]


def bina(kimlik, geometri, dataset, record_id, **ozellik):
    return {"type": "Feature", "id": kimlik, "geometry": geometri,
            "properties": {"sources": kaynak(dataset, record_id), "version": 1, **ozellik}}


def yer(kimlik, x, y, ad, kategori, guven, dataset="meta"):
    return {"type": "Feature", "id": kimlik, "geometry": {"type": "Point", "coordinates": [x, y]},
            "properties": {"names": {"primary": ad}, "basic_category": kategori, "confidence": guven,
                           "sources": [{"dataset": dataset, "provider": dataset},
                                       {"dataset": "Overture", "provider": "overture"}]}}


OSM_ADLI = bina("ov-osm-adli", poligon(0.004, 0.008, 0.005, 0.009), "OpenStreetMap", "w501@2",
                names={"primary": "Kurgu Mühendislik Fakültesi"}, **{"class": "university"})
AVLULU = bina("ov-avlulu", poligon(0.002, 0.004, 0.0035, 0.006, delik=(0.0025, 0.0045, 0.003, 0.0055)),
              "OpenStreetMap", "r601@1", num_floors=4)
KUCUK_SINIFLI = bina("ov-kucuk-sinifli", poligon(0.0090, 0.0090, 0.00905, 0.00905), "OpenStreetMap", "w701@1",
                     **{"class": "transformer_tower"})
VETERINER = bina("ov-veteriner", poligon(0.006, 0.004, 0.008, 0.006), "Microsoft ML Buildings", "m-1")
KITAPLIK = bina("ov-kitaplik", poligon(0.006, 0.001, 0.007, 0.002), "Microsoft ML Buildings", "m-2")
DUSUK_GUVEN = bina("ov-dusuk-guven", poligon(0.001, 0.001, 0.003, 0.002), "Microsoft ML Buildings", "m-3")
KUCUK_ADSIZ = bina("ov-kucuk-adsiz", poligon(0.0010, 0.0090, 0.00105, 0.00905), "Microsoft ML Buildings", "m-4")
KUCUK_YERLI = bina("ov-kucuk-yerli", poligon(0.0020, 0.0090, 0.00205, 0.00905), "Microsoft ML Buildings", "m-5")
GOOGLE = {"type": "Feature", "id": "ov-google", "geometry": poligon(0.0045, 0.0015, 0.0055, 0.0025),
          "properties": {"sources": json.dumps(kaynak("Google Open Buildings", "g-1")), "names": "null"}}
DISARIDA = bina("ov-disarida", poligon(0.012, 0.012, 0.013, 0.013), "Microsoft ML Buildings", "m-9")
NOKTA = {"type": "Feature", "id": "ov-nokta", "geometry": {"type": "Point", "coordinates": [0.005, 0.005]},
         "properties": {"sources": kaynak("OpenStreetMap", "n1@1")}}

BINALAR = {"type": "FeatureCollection", "features": [
    VETERINER, OSM_ADLI, KITAPLIK, DUSUK_GUVEN, AVLULU, KUCUK_ADSIZ, KUCUK_YERLI, KUCUK_SINIFLI, GOOGLE, DISARIDA,
    NOKTA]}

VETERINER_YERI = yer("y-vet", 0.007, 0.005, "Kurgu Üniversitesi Veteriner Fakültesi", "college_university", 0.9)
ATM = yer("y-atm", 0.0071, 0.0051, "Kurgu Üniv. Veteriner Fakültesi ATM", "atm", 0.95)
DEKANLIK = yer("y-dekan", 0.0069, 0.0049, "Veteriner Dekanlık Binası", "college_university", 0.5)
KITAPLIK_YERI = yer("y-kitap", 0.0065, 0.0015, "Kurgu Merkez Kitaplığı", "library", 0.8, dataset="AllThePlaces")
DUSUK_YER = yer("y-dusuk", 0.002, 0.0015, "Kurgu Eğitim Fakültesi", "college_university", 0.6)
TRAFO_YERI = yer("y-trafo", 0.002025, 0.009025, "Kurgu Isı Merkezi", "campus_building", 0.85)
KAMPUS_DISI_YER = yer("y-disari", 0.0125, 0.0125, "Kurgu Dış Kampüs Fakültesi", "college_university", 0.99)

YERLER = {"type": "FeatureCollection", "features": [VETERINER_YERI, ATM, DEKANLIK, KITAPLIK_YERI, DUSUK_YER,
                                                    TRAFO_YERI, KAMPUS_DISI_YER]}


def sinir_geometrisi():
    """osm_ornek.SINIR'ın GeoJSON geometrisi (sinir_cikar'ın çıktısıyla aynı biçim)."""
    return {"type": "Polygon", "coordinates": [[[p["lon"], p["lat"]] for p in SINIR["geometry"]]]}
