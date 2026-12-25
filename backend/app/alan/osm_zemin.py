"""Kampüs zemini OpenStreetMap'ten: yollar, yeşil alan, orman, spor sahası, otopark, su (3B Seviye 2, 14 Aralık).

Neden? 3B sahnede zemin tek renkti; binalar boşlukta duruyor gibiydi. Gerçek yol ve yeşil alan çizimleri sahneyi
"tanınır" kılar. Zemin kampus.ek["zemin"]'de durur; kurallar ve analiz onu okumaz. Tek istisna: yol çizgileri
kablo güzergâhı hesabına girer (alan/guzergah.py, ADR-040). Veri açık veridir (© OpenStreetMap katkıcıları, ODbL); atıf her zaman verinin yanında taşınır.

Saf modül (alan/): HTTP isteği yok. Sorgunun METNİ burada, isteği altyapi/overpass_istemcisi.py gönderir;
servisler/zemin_aktarim_servisi.py ikisini bağlar ve sonucu kampus.ek'e yazar.

Seçimler (ve bedeli):
- Kutu sorgusu (bbox), sınır alanı değil: zemin sınırın biraz dışına taşmalı ki kampüs kenarı kesik görünmesin
  (dışarısı 3B'de soluk çizilir). Bedeli: kutuya giren uzun yollar ve büyük alanlar kırpılır (aşağıda).
- Kırpma: çizgi ve alanlar kutuya kırpılır (Sutherland–Hodgman / parça bölme). Kırpılmasa şehir yolları
  kilometrelerce uzanıp veriyi şişirirdi. Kırpma dikdörtgene göredir, sınırın şekline göre değil (basit ve hızlı).
- Yuvarlama: 6 ondalık (~0,1 m). Sahnede görünmeyen bir hassasiyet kaybı; boyutu yaklaşık yarıya indirir.
- Yol genişliği OSM'deki yol sınıfından (highway=*) türetilir; genişlik etiketi çoğu yolda yoktur. Değerler
  GÖRSEL tasarım varsayımıdır (docs/kaynaklar.md), ölçüm değildir.
- Çoklu alan (multipolygon relation): parçalı dış/iç halkalar uç uca eklenir; birden çok dış halkada delikler
  atlanır (yalnız görüntü; bir göl içindeki ada kaybolabilir).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

ZEMIN_ATIF = "© OpenStreetMap katkıcıları (ODbL)"
YUVARLAMA = 6                       # ondalık basamak (~0,1 m)
VARSAYILAN_PAY_M = 200.0            # kutu, sınırın her yönünde bu kadar genişletilir (görsel tercih)

# Sınıflar (3B'de çizim sırası: önce yeşil, en üstte yol). Sıra burada tek kaynaktır.
SINIFLAR = ("yesil", "orman", "saha", "otopark", "su", "yol")

# highway=* → genişlik (m). GÖRSEL tasarım varsayımı (docs/kaynaklar.md); listede olmayan yol türü alınmaz.
YOL_GENISLIGI: dict[str, float] = {
    "motorway": 14, "trunk": 12, "primary": 11, "secondary": 9, "tertiary": 8,
    "motorway_link": 7, "trunk_link": 7, "primary_link": 7, "secondary_link": 6, "tertiary_link": 6,
    "residential": 6, "unclassified": 6, "living_street": 5, "service": 4.5, "road": 5,
    "pedestrian": 4, "track": 3, "footway": 2, "path": 1.8, "cycleway": 2, "steps": 2,
}
# waterway=* (çizgi) → genişlik (m); aynı şekilde görsel varsayım
SU_YOLU_GENISLIGI: dict[str, float] = {"river": 10, "canal": 5, "stream": 2.5, "drain": 1.5, "ditch": 1.2}

# (anahtar, değer) → sınıf. Alan (kapalı çizim) olarak alınır.
ALAN_SINIFI: dict[tuple[str, str], str] = {
    **{("landuse", d): "yesil" for d in ("grass", "meadow", "village_green", "recreation_ground", "orchard",
                                        "allotments", "cemetery", "flowerbed")},
    **{("leisure", d): "yesil" for d in ("park", "garden", "playground", "dog_park")},
    **{("natural", d): "yesil" for d in ("grassland", "scrub", "heath")},
    ("landuse", "forest"): "orman", ("natural", "wood"): "orman",
    **{("leisure", d): "saha" for d in ("pitch", "track", "stadium")},
    ("amenity", "parking"): "otopark",
    ("natural", "water"): "su", ("landuse", "reservoir"): "su", ("landuse", "basin"): "su",
    ("waterway", "riverbank"): "su", ("leisure", "swimming_pool"): "su",
}

Nokta = tuple[float, float]          # (boylam, enlem)


class OsmZeminHatasi(ValueError):
    """Zemin yanıtı ya da kutusu kullanılamıyor."""


@dataclass(frozen=True)
class Kutu:
    """Coğrafi kutu (derece). Overpass sırası: güney, batı, kuzey, doğu."""
    guney: float
    bati: float
    kuzey: float
    dogu: float

    def overpass(self) -> str:
        return f"{self.guney:.7f},{self.bati:.7f},{self.kuzey:.7f},{self.dogu:.7f}"


def kutu_genislet(noktalar: list[Nokta], pay_m: float = VARSAYILAN_PAY_M) -> Kutu:
    """(boylam, enlem) noktalarını çevreleyen kutu, her yönde pay_m metre genişletilmiş.

    Örnek: kutu_genislet([(39.17, 38.67), (39.20, 38.69)], 0) → Kutu(38.67, 39.17, 38.69, 39.20)
    Neden metre? Pay "kampüs kenarının ötesinde ~200 m" demek; derece enleme göre değişir (1° boylam ≠ 1° enlem)."""
    if not noktalar:
        raise OsmZeminHatasi("zemin kutusu için nokta yok (kampüsün sınırı ya da binası olmalı)")
    boylamlar, enlemler = [p[0] for p in noktalar], [p[1] for p in noktalar]
    orta_enlem = (min(enlemler) + max(enlemler)) / 2
    d_enlem = pay_m / 111_320.0
    d_boylam = pay_m / (111_320.0 * max(math.cos(math.radians(orta_enlem)), 1e-6))
    return Kutu(min(enlemler) - d_enlem, min(boylamlar) - d_boylam, max(enlemler) + d_enlem, max(boylamlar) + d_boylam)


def zemin_sorgusu(kutu: Kutu, zaman_asimi_sn: int = 90) -> str:
    """Kutudaki yolları, yeşil alanları, ormanı, sahaları, otoparkları ve suyu geometrisiyle isteyen Overpass sorgusu."""
    alan = ('["landuse"~"^(grass|meadow|village_green|recreation_ground|orchard|allotments|cemetery|flowerbed|forest|'
            'reservoir|basin)$"]', '["leisure"~"^(park|garden|playground|dog_park|pitch|track|stadium|swimming_pool)$"]',
            '["natural"~"^(grassland|scrub|heath|wood|water)$"]', '["amenity"="parking"]', '["waterway"]')
    parcalar = ['way["highway"];'] + [f"way{s};relation{s};" for s in alan]
    return f"[out:json][timeout:{zaman_asimi_sn}][bbox:{kutu.overpass()}];({''.join(parcalar)});out geom tags;"


# --- sınıflandırma --------------------------------------------------------------------------------

def sinif_bul(etiketler: dict[str, str], kapali: bool) -> tuple[str, float | None] | None:
    """Etiketlere göre (sınıf, çizgi genişliği). Alan sınıflarında genişlik None. Alınmayan öğe → None.

    Örnek: sinif_bul({"highway": "service"}, False) → ("yol", 4.5); sinif_bul({"leisure": "pitch"}, True) → ("saha", None)
    Kapalı olmayan bir "alan" çizimi (ör. kopuk park kenarı) alınmaz: içi doldurulamaz."""
    if etiketler.get("area") != "yes" and "highway" in etiketler:
        g = YOL_GENISLIGI.get(etiketler["highway"])
        return ("yol", g) if g is not None else None
    for (anahtar, deger), sinif in ALAN_SINIFI.items():
        if etiketler.get(anahtar) == deger:
            return (sinif, None) if kapali else None
    ww = etiketler.get("waterway")
    if ww in SU_YOLU_GENISLIGI and not kapali:
        return ("su", SU_YOLU_GENISLIGI[ww])
    return None


# --- geometri: kırpma, halka birleştirme --------------------------------------------------------

def _yuvarla(p: Nokta) -> list[float]:
    return [round(p[0], YUVARLAMA), round(p[1], YUVARLAMA)]


def _icinde(p: Nokta, k: Kutu) -> bool:
    return k.bati <= p[0] <= k.dogu and k.guney <= p[1] <= k.kuzey


def cizgi_kirp(noktalar: list[Nokta], k: Kutu) -> list[list[Nokta]]:
    """Çizgiyi kutuya göre parçalara böler: kutudaki ardışık noktalar bir parça, kutu dışına çıkan ilk nokta da
    parçanın ucuna eklenir (yol kenarda kesik bitmesin; en fazla bir segment taşar). Kutuyu hiç görmeyen çizgi → [].

    Örnek: kutu (0,0)-(10,10); [(-5,5), (5,5), (15,5)] → [[(-5,5), (5,5), (15,5)]]"""
    parcalar: list[list[Nokta]] = []
    simdiki: list[Nokta] = []
    for i, p in enumerate(noktalar):
        if _icinde(p, k):
            if not simdiki and i > 0:
                simdiki.append(noktalar[i - 1])
            simdiki.append(p)
        elif simdiki:
            simdiki.append(p)
            parcalar.append(simdiki)
            simdiki = []
    if simdiki:
        parcalar.append(simdiki)
    return [c for c in parcalar if len(c) >= 2]


def halka_kirp(halka: list[Nokta], k: Kutu) -> list[Nokta]:
    """Sutherland–Hodgman: kapalı halkayı (kapanış tekrarı olmadan) kutuya kırpar. Kutu dışındaysa [].
    Dikdörtgene kırpma her zaman tek parça verir (dışbükey kırpıcı); alan doğru kalır."""
    kenarlar = (
        (lambda p: p[0] >= k.bati, lambda a, b: _kes_x(a, b, k.bati)),
        (lambda p: p[0] <= k.dogu, lambda a, b: _kes_x(a, b, k.dogu)),
        (lambda p: p[1] >= k.guney, lambda a, b: _kes_y(a, b, k.guney)),
        (lambda p: p[1] <= k.kuzey, lambda a, b: _kes_y(a, b, k.kuzey)),
    )
    cikti = list(halka)
    for icerde, kes in kenarlar:
        girdi, cikti = cikti, []
        if not girdi:
            break
        onceki = girdi[-1]
        for p in girdi:
            if icerde(p):
                if not icerde(onceki):
                    cikti.append(kes(onceki, p))
                cikti.append(p)
            elif icerde(onceki):
                cikti.append(kes(onceki, p))
            onceki = p
    return cikti if len(cikti) >= 3 else []


def _kes_x(a: Nokta, b: Nokta, x: float) -> Nokta:
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def _kes_y(a: Nokta, b: Nokta, y: float) -> Nokta:
    t = (y - a[1]) / (b[1] - a[1])
    return (a[0] + t * (b[0] - a[0]), y)


def halkalari_birlestir(parcalar: list[list[Nokta]]) -> list[list[Nokta]]:
    """Uç uca gelen çizgi parçalarını kapalı halkalara ekler (OSM çoklu alanlarında bir dış halka birden çok
    way'den oluşabilir). Kapanmayan artık atılır. Halkalar kapanış tekrarı OLMADAN döner.

    Örnek: [[A,B],[B,C],[C,A]] → [[A,B,C]]"""
    kalan = [list(p) for p in parcalar if len(p) >= 2]
    halkalar: list[list[Nokta]] = []
    while kalan:
        halka = kalan.pop(0)
        degisti = True
        while halka[0] != halka[-1] and degisti:
            degisti = False
            for i, p in enumerate(kalan):
                if p[0] == halka[-1]:
                    halka += p[1:]
                elif p[-1] == halka[-1]:
                    halka += p[-2::-1]
                elif p[-1] == halka[0]:
                    halka = p[:-1] + halka
                elif p[0] == halka[0]:
                    halka = p[:0:-1] + halka
                else:
                    continue
                kalan.pop(i)
                degisti = True
                break
        if halka[0] == halka[-1] and len(halka) >= 4:
            halkalar.append(halka[:-1])
    return halkalar


# --- dönüştürme ----------------------------------------------------------------------------------

@dataclass
class Zemin:
    """Dönüştürme sonucu: GeoJSON FeatureCollection + özet (sınıf başına öğe sayısı)."""
    features: list[dict[str, Any]] = field(default_factory=list)
    sayilar: dict[str, int] = field(default_factory=dict)
    osm_tarihi: str = "bilinmiyor"
    kutu: Kutu | None = None

    @property
    def kaynak_metni(self) -> str:
        return f"OpenStreetMap, veri tarihi {self.osm_tarihi}; {ZEMIN_ATIF}"

    def geojson(self) -> dict[str, Any]:
        """kampus.ek["zemin"]'e yazılan biçim. properties.kaynak atıftır; kutu [güney, batı, kuzey, doğu]."""
        k = self.kutu
        return {"type": "FeatureCollection",
                "properties": {"kaynak": self.kaynak_metni, "kutu": [k.guney, k.bati, k.kuzey, k.dogu] if k else None,
                               "siniflar": list(SINIFLAR)},
                "features": self.features}


def _geometri(geom: list[dict[str, float]] | None) -> list[Nokta]:
    return [(g["lon"], g["lat"]) for g in geom or [] if g]


def _ozellik(sinif: str, genislik: float | None, geometri: dict[str, Any]) -> dict[str, Any]:
    props: dict[str, Any] = {"sinif": sinif}
    if genislik is not None:
        props["genislik"] = genislik
    return {"type": "Feature", "properties": props, "geometry": geometri}


def _alan_ozellikleri(sinif: str, dis: list[list[Nokta]], ic: list[list[Nokta]], k: Kutu) -> list[dict[str, Any]]:
    cikti = []
    delikler = [h for h in (halka_kirp(h, k) for h in ic) if h] if len(dis) == 1 else []
    for d in dis:
        kirpik = halka_kirp(d, k)
        if not kirpik:
            continue
        halkalar = [kirpik, *delikler]
        cikti.append(_ozellik(sinif, None, {"type": "Polygon",
                                           "coordinates": [[*map(_yuvarla, h), _yuvarla(h[0])] for h in halkalar]}))
    return cikti


def zemin_donustur(yanit: dict[str, Any], kutu: Kutu) -> Zemin:
    """Overpass yanıtı → Zemin. Bilinmeyen/eksik öğeler sessizce atlanır (zemin süs değil ama hayati de değil:
    bir parkın eksik olması içe aktarmayı durdurmamalı). Sıra: SINIFLAR sırası, sonra OSM kimliği (kararlı çıktı).

    Örnek: zemin_donustur({"elements": [{"type": "way", "id": 1, "tags": {"highway": "service"},
           "geometry": [{"lat": 38.68, "lon": 39.18}, {"lat": 38.681, "lon": 39.181}]}]}, kutu).sayilar → {"yol": 1}"""
    if not isinstance(yanit, dict) or not isinstance(yanit.get("elements"), list):
        raise OsmZeminHatasi("Overpass yanıtı beklenen biçimde değil ('elements' listesi yok)")
    z = Zemin(osm_tarihi=(yanit.get("osm3s") or {}).get("timestamp_osm_base", "bilinmiyor"), kutu=kutu)
    toplanan: list[tuple[int, str, int, dict[str, Any]]] = []
    for e in yanit["elements"]:
        etiket = e.get("tags") or {}
        if e.get("type") == "way":
            noktalar = _geometri(e.get("geometry"))
            if len(noktalar) < 2:
                continue
            kapali = len(noktalar) >= 4 and noktalar[0] == noktalar[-1]
            s = sinif_bul(etiket, kapali)
            if s is None:
                continue
            sinif, genislik = s
            if genislik is not None:
                yeni = [_ozellik(sinif, genislik, {"type": "LineString", "coordinates": [_yuvarla(p) for p in c]})
                        for c in cizgi_kirp(noktalar, kutu)]
            else:
                yeni = _alan_ozellikleri(sinif, [noktalar[:-1]], [], kutu)
        elif e.get("type") == "relation" and etiket.get("type") in ("multipolygon", None):
            s = sinif_bul(etiket, True)
            if s is None or s[1] is not None:
                continue
            uyeler = [m for m in e.get("members") or [] if m.get("type") == "way"]
            dis = halkalari_birlestir([_geometri(m.get("geometry")) for m in uyeler if m.get("role") != "inner"])
            ic = halkalari_birlestir([_geometri(m.get("geometry")) for m in uyeler if m.get("role") == "inner"])
            sinif, yeni = s[0], _alan_ozellikleri(s[0], dis, ic, kutu)
        else:
            continue
        toplanan += [(SINIFLAR.index(sinif), e.get("type", ""), int(e.get("id", 0)), f) for f in yeni]
    toplanan.sort(key=lambda t: t[:3])
    z.features = [t[3] for t in toplanan]
    for f in z.features:
        s = f["properties"]["sinif"]
        z.sayilar[s] = z.sayilar.get(s, 0) + 1
    return z
