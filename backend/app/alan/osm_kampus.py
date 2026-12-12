"""OpenStreetMap'ten kampüs: Overpass yanıtı → kampüs sınırı + bina kayıtları + bina şekilleri (ADR-034, 13 Aralık).

Neden var? Danışman, Fırat haritasındaki bina konumlarının ve şekillerinin yanlış olduğunu söyledi (17 bina temsilî
şablondu, koordinatların çoğu elle girilmişti). Yol B: kampüsü OSM'den olduğu gibi almak. Bu modül herhangi bir
üniversite için çalışır; tek girdi OSM'deki kampüs sınırının kimliğidir (ör. Fırat: way 438269427).

Neden alan/'da ve saf? "OSM etiketinden bina türü", "kat yoksa ne varsayılır", "konum = şeklin merkezi", "kod sırası"
iş kurallarıdır; ağ ya da veritabanı bilmeden küçük bir örnek yanıtla test edilir (tests/alan/test_osm_kampus.py).
Ağa çıkmak altyapi/overpass_istemcisi.py'nin, veritabanına yazmak servisler/osm_aktarim_servisi.py'nin işidir.

Kurallar (13 Aralık kararları; docs/mimari_kararlar.md ADR-034):
- Her building=* çizimi bir bina olur. Şekil = OSM şekli; konum = şeklin ALAN merkezi (köşe ortalaması değil:
  köşesi sık çizilmiş kenara kayardı). U/L biçimli binada merkez binanın dışına düşebilir; kabul edildi.
- Kod: B01, B02 … (öneki ve genişliği değiştirilebilir). Sıra: kuzeyden güneye 100 m'lik şeritler, şerit içinde
  batıdan doğuya; yan yana binalar yakın numara alır ve OSM verisi aynı kaldıkça numaralar değişmez.
- Ad: OSM 'name' (yoksa 'name:tr'); yoksa "Bina <numara>".
- Tür: yalnız binanın KENDİ etiketlerinden (TUR_KURALLARI); çıkarılamıyorsa "Belirsiz". Bina bir hastane alanının
  içinde diye "Hastane" sayılmaz: bu etiket değil konumdan tahmin olurdu.
- Kat: 'building:levels' varsa o; yoksa VARSAYILAN_KAT (2, tasarım varsayımı; docs/kaynaklar.md).
- Kullanıcı 0 (bilinmiyor; ağ yöneticisi girer), kritik değil, veri merkezi yok, bölge boş. Cihaz ve kablo eklenmez.
- Kaynak: © OpenStreetMap katkıcıları, ODbL. Atıf kampüs açıklamasında, sınırda ve her bina şeklinde durur.
"""
import math
from dataclasses import dataclass, field
from typing import Any

from backend.app.alan.bina_sekli import KAT_YUKSEKLIGI_M
from backend.app.alan.bina_turu import BinaTuru

OSM_ATIF = "© OpenStreetMap katkıcıları (ODbL)"
OSM_KAYNAGI = "OpenStreetMap"          # şekil kaynağı; 3B sahnesi bu değerle "gerçek şekil" olduğunu anlar
VARSAYILAN_KAT = 2                     # tasarım varsayımı: OSM'de building:levels yoksa (docs/kaynaklar.md)
SERIT_M = 100                          # numaralamada kuzey–güney şerit genişliği
M_DERECE_ENLEM = 111320                # bir enlem derecesi ≈ 111,32 km


class OsmKampusHatasi(ValueError):
    """OSM yanıtı kampüse çevrilemiyor (sınır yok, sınırda bina yok, geçersiz kimlik)."""


@dataclass(frozen=True)
class OsmKimligi:
    """OSM öğesi: 'way' ya da 'relation' + sayı. Kampüs sınırı ikisinden biri olabilir (Fırat: way)."""
    tur: str
    no: int

    def __str__(self) -> str:
        return f"{self.tur}/{self.no}"


def osm_kimligi_coz(metin: str) -> OsmKimligi:
    """'way/438269427', 'relation/123' ya da yalnız '438269427' (way sayılır) → OsmKimligi.

    Örnek: osm_kimligi_coz("438269427") → OsmKimligi("way", 438269427)"""
    tur, _, no = metin.strip().rpartition("/")
    tur = {"": "way", "w": "way", "way": "way", "r": "relation", "rel": "relation", "relation": "relation"}.get(tur)
    if tur is None or not no.isdigit():
        raise OsmKampusHatasi(f"geçersiz OSM kimliği '{metin}'; örnek: way/438269427 ya da relation/123")
    return OsmKimligi(tur, int(no))


def overpass_sorgusu(sinir: OsmKimligi, zaman_asimi_sn: int = 90) -> str:
    """Sınırın kendisini ve alanındaki bütün building=* çizimlerini (way ve relation) geometrisiyle isteyen sorgu.

    map_to_area: sınır çizgisini bir alana çevirir; '(area.k)' o alanla kesişen binaları seçer (sınırı kesen bina da
    gelir). 'out geom': düğümleri ayrıca istemeden her öğenin koordinatları yanıtın içinde gelir."""
    oge = "way" if sinir.tur == "way" else "rel"
    return (f"[out:json][timeout:{zaman_asimi_sn}];{oge}({sinir.no})->.s;.s map_to_area->.k;"
            f"(.s;way[\"building\"](area.k);relation[\"building\"](area.k););out geom tags;")


# --- geometri (saf; küçük alanlarda düzlem yaklaşımı yeterli) -------------------------------------

Halka = list[tuple[float, float]]      # [(boylam, enlem), ...], ilk nokta sonda tekrar EDİLMEZ


def _halka(geometri: list[dict[str, float]]) -> Halka:
    """Overpass 'geometry' listesi → kapalılık tekrarı atılmış (boylam, enlem) halkası."""
    h = [(p["lon"], p["lat"]) for p in geometri if p is not None]
    if len(h) > 1 and h[0] == h[-1]:
        h = h[:-1]
    return h


def _kapali_mi(geometri: list[dict[str, float]]) -> bool:
    return len(geometri) >= 4 and geometri[0] == geometri[-1]


def _isaretli_alan(h: Halka) -> float:
    """Ayakkabı bağı (shoelace) formülü, derece² cinsinden; işaret yön bilgisidir."""
    return sum(h[i - 1][0] * h[i][1] - h[i][0] * h[i - 1][1] for i in range(len(h))) / 2


def _alan_ve_merkez(h: Halka) -> tuple[float, float, float]:
    """(|alan|, merkez boylam, merkez enlem). Alan sıfırsa köşe ortalaması."""
    a = _isaretli_alan(h)
    if abs(a) < 1e-18:
        return 0.0, sum(p[0] for p in h) / len(h), sum(p[1] for p in h) / len(h)
    cx = cy = 0.0
    for i in range(len(h)):
        (x0, y0), (x1, y1) = h[i - 1], h[i]
        k = x0 * y1 - x1 * y0
        cx += (x0 + x1) * k
        cy += (y0 + y1) * k
    return abs(a), cx / (6 * a), cy / (6 * a)


def alan_merkezi(parcalar: list[tuple[Halka, list[Halka]]]) -> tuple[float, float]:
    """Dış halkalardan iç halkalar (avlu) çıkarılarak alan ağırlıklı merkez: (enlem, boylam).

    Neden derece üzerinde hesap doğru? Küçük bir alanda boylam/enlem → metre dönüşümü doğrusaldır (afin); afin
    dönüşüm merkezi korur. Örnek: 0..2 × 0..1 dikdörtgenin merkezi (0,5, 1,0)."""
    toplam = sx = sy = 0.0
    for dis, delikler in parcalar:
        for h, isaret in [(dis, 1)] + [(d, -1) for d in delikler]:
            a, cx, cy = _alan_ve_merkez(h)
            toplam += isaret * a
            sx += isaret * a * cx
            sy += isaret * a * cy
    if toplam <= 0:     # bozuk/çizgi şekil: bütün köşelerin ortalaması
        noktalar = [p for dis, _ in parcalar for p in dis]
        return sum(p[1] for p in noktalar) / len(noktalar), sum(p[0] for p in noktalar) / len(noktalar)
    return sy / toplam, sx / toplam


def alan_m2(parcalar: list[tuple[Halka, list[Halka]]]) -> float:
    """Taban alanı (m²), avlular çıkarılmış. Yalnız bilgi amaçlı (özet ve test)."""
    if not parcalar:
        return 0.0
    enlem = parcalar[0][0][0][1]
    olcek = M_DERECE_ENLEM * M_DERECE_ENLEM * math.cos(math.radians(enlem))
    return sum(_alan_ve_merkez(d)[0] - sum(_alan_ve_merkez(x)[0] for x in dl) for d, dl in parcalar) * olcek


def _icinde_mi(nokta: tuple[float, float], h: Halka) -> bool:
    """Işın atma: (boylam, enlem) noktası halkanın içinde mi?"""
    x, y = nokta
    ic = False
    for i in range(len(h)):
        (x1, y1), (x2, y2) = h[i], h[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ic = not ic
    return ic


def _parcalar(oge: dict[str, Any]) -> tuple[list[tuple[Halka, list[Halka]]], int]:
    """Bir OSM bina öğesinin (dış halka, iç halkalar) listesi ve atlanan (kapanmamış) üye sayısı.

    way: tek dış halka. relation (multipolygon): her KAPALI 'outer' üye bir parça, her kapalı 'inner' üye
    içinde kaldığı parçanın deliği. Parçalara bölünmüş (birkaç way'den oluşan) halkalar birleştirilmez,
    atlanır ve sayısı bildirilir (YAGNI: Fırat'ta bina ilişkisi yok; ADR-034 Bedeli)."""
    if oge["type"] == "way":
        g = oge.get("geometry") or []
        return ([(_halka(g), [])] if _kapali_mi(g) or len(g) >= 3 else []), 0
    dislar, icler, atlanan = [], [], 0
    for u in oge.get("members", []):
        g = u.get("geometry") or []
        if u.get("type") != "way" or u.get("role") not in ("outer", "inner"):
            continue
        if not _kapali_mi(g):
            atlanan += 1
            continue
        (dislar if u["role"] == "outer" else icler).append(_halka(g))
    parcalar: list[tuple[Halka, list[Halka]]] = [(d, []) for d in dislar]
    for ic in icler:
        sahip = next((p for p in parcalar if _icinde_mi(ic[0], p[0])), None)
        if sahip is None:
            atlanan += 1
        else:
            sahip[1].append(ic)
    return parcalar, atlanan


def _sinir_geojson(oge: dict[str, Any]) -> dict[str, Any]:
    """Sınır öğesi → GeoJSON geometrisi (Polygon ya da MultiPolygon; koordinatlar [boylam, enlem], halkalar kapalı)."""
    parcalar, _ = _parcalar(oge)
    if not parcalar:
        raise OsmKampusHatasi(f"{oge['type']}/{oge['id']}: kampüs sınırı kapalı bir alan değil")
    poligonlar = [[_kapat(d)] + [_kapat(x) for x in dl] for d, dl in parcalar]
    if len(poligonlar) == 1:
        return {"type": "Polygon", "coordinates": poligonlar[0]}
    return {"type": "MultiPolygon", "coordinates": poligonlar}


def _kapat(h: Halka) -> list[list[float]]:
    return [[x, y] for x, y in h] + [[h[0][0], h[0][1]]]


# --- etiketler → bina alanları -------------------------------------------------------------------

# (etiket, değerler, tür): sırayla denenir, ilk eşleşen kazanır. Yalnız binanın kendi etiketleri.
TUR_KURALLARI: list[tuple[str, set[str], BinaTuru]] = [
    ("amenity", {"library"}, BinaTuru.KUTUPHANE),
    ("building", {"hospital"}, BinaTuru.HASTANE),
    ("amenity", {"hospital", "clinic"}, BinaTuru.HASTANE),
    ("building", {"dormitory"}, BinaTuru.YURT),
    ("amenity", {"canteen", "restaurant", "food_court", "cafe"}, BinaTuru.YEMEKHANE),
    ("leisure", {"fitness_centre", "sports_centre", "sports_hall", "stadium", "swimming_pool"}, BinaTuru.SPOR_TESISI),
    ("building", {"sports_hall", "sports_centre", "stadium", "grandstand"}, BinaTuru.SPOR_TESISI),
    # İşlevi belli ama listede karşılığı yok: "Diğer" (Belirsiz değil; ne olduğu biliniyor)
    ("building", {"apartments", "house", "residential", "mosque", "church", "chapel", "religious", "garage",
                  "garages", "parking", "kiosk", "greenhouse", "service", "transformer_tower", "hut", "shed"},
     BinaTuru.DIGER),
    ("amenity", {"place_of_worship", "parking", "fuel"}, BinaTuru.DIGER),
]


def _ad_kucuk(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower()


def bina_turu_cikar(etiketler: dict[str, str]) -> BinaTuru:
    """OSM etiketlerinden bina türü; çıkarılamıyorsa BinaTuru.BELIRSIZ.

    Adında "Fakülte" geçen bina Fakülte sayılır (building=university tek başına yetmez: rektörlük, kütüphane,
    laboratuvar da 'university' etiketli olabilir). Örnek: {"building": "yes", "amenity": "library"} → Kütüphane."""
    for anahtar, degerler, tur in TUR_KURALLARI:
        if etiketler.get(anahtar) in degerler:
            return tur
    ad = _ad_kucuk(etiketler.get("name") or etiketler.get("name:tr") or "")
    if "fakülte" in ad or "fakulte" in ad:
        return BinaTuru.FAKULTE
    return BinaTuru.BELIRSIZ


def kat_cikar(etiketler: dict[str, str], varsayilan: int = VARSAYILAN_KAT) -> tuple[int, bool]:
    """(kat, OSM'den mi). 'building:levels' "3", "3.5", "3;4" gibi gelebilir: ilk sayının tam kısmı (en az 1).
    Yoksa ya da okunamazsa varsayılan (tasarım varsayımı) ve False."""
    metin = (etiketler.get("building:levels") or "").split(";")[0].strip().replace(",", ".")
    try:
        kat = int(float(metin))
    except ValueError:
        return varsayilan, False
    return (kat, True) if kat >= 1 else (varsayilan, False)


# --- ana dönüşüm -------------------------------------------------------------------------------

@dataclass
class OsmKampusu:
    """Dönüşümün sonucu. binalar: tablo alanlarıyla bina kayıtları (sırası = kod sırası); sekiller: kod → GeoJSON
    Feature (3B'nin ve Harita'nın beklediği 'parcalar' biçimi); sinir: GeoJSON geometrisi."""
    sinir_kimligi: OsmKimligi
    sinir: dict[str, Any]
    osm_tarihi: str
    binalar: list[dict[str, Any]] = field(default_factory=list)
    sekiller: dict[str, dict[str, Any]] = field(default_factory=dict)
    atlanan_uye: int = 0
    varsayilan_katli: int = 0

    @property
    def kaynak_metni(self) -> str:
        """Sınırın ve kampüs açıklamasının kaynak satırı."""
        return f"{OSM_KAYNAGI} {self.sinir_kimligi}, veri tarihi {self.osm_tarihi}; {OSM_ATIF}"


def osm_kampusu_donustur(yanit: dict[str, Any], sinir: OsmKimligi, *, varsayilan_kat: int = VARSAYILAN_KAT,
                         kod_oneki: str = "B") -> OsmKampusu:
    """Overpass JSON yanıtı → OsmKampusu. Sınır yanıtta yoksa ya da sınırda hiç bina yoksa OsmKampusuHatasi.

    Örnek: osm_kampusu_donustur(yanit, OsmKimligi("way", 438269427)).binalar[0]
           → {"kod": "B01", "ad": "Bina 1", "tur": "Belirsiz", "kat": 2, "kullanici": 0, "enlem": 38.69…, ...}"""
    ogeler = yanit.get("elements") or []
    sinir_ogesi = next((e for e in ogeler if e.get("type") == sinir.tur and e.get("id") == sinir.no), None)
    if sinir_ogesi is None:
        raise OsmKampusHatasi(f"yanıtta kampüs sınırı {sinir} yok (kimlik doğru mu? OSM'de silinmiş olabilir)")
    sonuc = OsmKampusu(sinir_kimligi=sinir, sinir=_sinir_geojson(sinir_ogesi),
                       osm_tarihi=(yanit.get("osm3s") or {}).get("timestamp_osm_base", "bilinmiyor"))

    adaylar = []
    for e in ogeler:
        etiketler = e.get("tags") or {}
        if "building" not in etiketler or (e.get("type") == sinir.tur and e.get("id") == sinir.no):
            continue
        parcalar, atlanan = _parcalar(e)
        sonuc.atlanan_uye += atlanan
        parcalar = [p for p in parcalar if len(p[0]) >= 3]
        if not parcalar:
            continue
        enlem, boylam = alan_merkezi(parcalar)
        adaylar.append((e, etiketler, parcalar, enlem, boylam))
    if not adaylar:
        raise OsmKampusHatasi(f"{sinir} sınırı içinde building=* etiketli çizim yok")

    # Kuzeyden güneye şerit, şerit içinde batıdan doğuya; eşitlikte OSM kimliği (tekrarlanabilir sıra)
    adaylar.sort(key=lambda a: (-round(a[3] * M_DERECE_ENLEM / SERIT_M), a[4], a[0]["type"], a[0]["id"]))
    genislik = max(2, len(str(len(adaylar))))
    for no, (e, etiketler, parcalar, enlem, boylam) in enumerate(adaylar, 1):
        kod = f"{kod_oneki}{no:0{genislik}d}"
        kimlik = f"{e['type']}/{e['id']}"
        kat, osmden = kat_cikar(etiketler, varsayilan_kat)
        sonuc.varsayilan_katli += not osmden
        ad = etiketler.get("name") or etiketler.get("name:tr") or f"Bina {no}"
        sonuc.binalar.append({
            "kod": kod, "ad": ad, "tur": bina_turu_cikar(etiketler).value, "kat": kat, "kullanici": 0,
            "kritik": False, "enlem": round(enlem, 7), "boylam": round(boylam, 7),
            "konum_kaynagi": f"{OSM_KAYNAGI} şekil merkezi ({kimlik})",
            # Kaynağa dair değişmeyen bilgiler: içe aktarma anındaki OSM etiketleri ve kat etiketi vardı mı.
            # (Kat sonradan elle değişse de bu bilgiler doğru kalır; "şu anki kat varsayım mı" sorusu için değil.)
            "ek": {"osm": kimlik, "osm_etiketleri": etiketler, "osm_kat_etiketi": osmden},
        })
        yukseklik = round(kat * KAT_YUKSEKLIGI_M, 2)
        sonuc.sekiller[kod] = {
            "type": "Feature",
            "properties": {
                "kod": kod, "ad": ad, "kaynak": OSM_KAYNAGI, "osm": kimlik, "atif": OSM_ATIF, "sablon": "OSM",
                "kat": kat, "yukseklik_m": yukseklik,
                "parcalar": [{"d_poligon": _kapat(d), "delik": [_kapat(x) for x in dl] or None,
                              "yukseklik_m": yukseklik, "cam": False} for d, dl in parcalar],
            },
            "geometry": ({"type": "Polygon", "coordinates": [_kapat(parcalar[0][0])] + [_kapat(x) for x in parcalar[0][1]]}
                         if len(parcalar) == 1 else
                         {"type": "MultiPolygon", "coordinates": [[_kapat(d)] + [_kapat(x) for x in dl] for d, dl in parcalar]}),
        }
    return sonuc
