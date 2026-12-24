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
- Ad: OSM 'name' (yoksa 'name:tr'); yoksa "Adsız yapı".
- Tür: yalnız binanın KENDİ etiketlerinden (TUR_KURALLARI); çıkarılamıyorsa "Belirsiz". Bina bir hastane alanının
  içinde diye "Hastane" sayılmaz: bu etiket değil konumdan tahmin olurdu.
- Kat: 'building:levels' varsa o; yoksa VARSAYILAN_KAT (2, tasarım varsayımı; docs/kaynaklar.md).
- Kullanıcı 0 (bilinmiyor; ağ yöneticisi girer), kritik değil, veri merkezi yok, bölge boş. Cihaz ve kablo eklenmez.
- Kaynak: © OpenStreetMap katkıcıları, ODbL. Atıf kampüs açıklamasında, sınırda ve her bina şeklinde durur.
"""
from dataclasses import dataclass, field
from typing import Any

from backend.app.alan.bina_turu import BinaTuru
# Ortak geometri ve kampüs kurulumu (ADR-035: OSM ve Overture aynı kuralları kullanır). alan_merkezi ve alan_m2
# buradan da dışa verilir (eski içe aktarmalar ve testler değişmesin).
from backend.app.alan.harita_kaynakli_kampus import (Halka, KaynakBina, Parca, alan_m2, alan_merkezi,  # noqa: F401
                                                     binalari_kur, icinde_mi, kapat)

OSM_ATIF = "© OpenStreetMap katkıcıları (ODbL)"
OSM_KAYNAGI = "OpenStreetMap"          # şekil kaynağı; 3B sahnesi bu değerle "gerçek şekil" olduğunu anlar
VARSAYILAN_KAT = 2                     # tasarım varsayımı: OSM'de building:levels yoksa (docs/kaynaklar.md)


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


def sinir_sorgusu(sinir: OsmKimligi, zaman_asimi_sn: int = 60) -> str:
    """Yalnız kampüs sınırını geometrisiyle isteyen sorgu (Overture kaynağında binalar Overture'dan gelir, ADR-035)."""
    oge = "way" if sinir.tur == "way" else "rel"
    return f"[out:json][timeout:{zaman_asimi_sn}];{oge}({sinir.no});out geom tags;"


def sinir_cikar(yanit: dict[str, Any], sinir: OsmKimligi) -> tuple[dict[str, Any], str]:
    """Overpass yanıtından kampüs sınırı: (GeoJSON geometrisi, OSM veri tarihi). Sınır yoksa OsmKampusHatasi.
    Hem tam OSM yanıtıyla (binalar dahil) hem yalnız sınır yanıtıyla çalışır."""
    oge = next((e for e in yanit.get("elements") or [] if e.get("type") == sinir.tur and e.get("id") == sinir.no), None)
    if oge is None:
        raise OsmKampusHatasi(f"yanıtta kampüs sınırı {sinir} yok (kimlik doğru mu? OSM'de silinmiş olabilir)")
    return _sinir_geojson(oge), (yanit.get("osm3s") or {}).get("timestamp_osm_base", "bilinmiyor")


# --- Overpass geometrisi → halka -----------------------------------------------------------------

def _halka(geometri: list[dict[str, float]]) -> Halka:
    """Overpass 'geometry' listesi → kapalılık tekrarı atılmış (boylam, enlem) halkası."""
    h = [(p["lon"], p["lat"]) for p in geometri if p is not None]
    if len(h) > 1 and h[0] == h[-1]:
        h = h[:-1]
    return h


def _kapali_mi(geometri: list[dict[str, float]]) -> bool:
    return len(geometri) >= 4 and geometri[0] == geometri[-1]


def _parcalar(oge: dict[str, Any]) -> tuple[list[Parca], int]:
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
    parcalar: list[Parca] = [(d, []) for d in dislar]
    for ic in icler:
        sahip = next((p for p in parcalar if icinde_mi(ic[0], p[0])), None)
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
    poligonlar = [[kapat(d)] + [kapat(x) for x in dl] for d, dl in parcalar]
    if len(poligonlar) == 1:
        return {"type": "Polygon", "coordinates": poligonlar[0]}
    return {"type": "MultiPolygon", "coordinates": poligonlar}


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

    @property
    def aciklama(self) -> str:
        """Kampüs açıklaması (servis yazar; Overture sonucu da aynı adla verir)."""
        return (f"Binalar ve kampüs sınırı OpenStreetMap'ten içe aktarıldı ({self.kaynak_metni}). Konumlar ve şekiller "
                f"OSM'dendir; ağ (cihaz, kablo) ve kullanıcı sayıları sentetiktir. OSM'de kat etiketi olmayan "
                f"binalarda kat tasarım varsayımıdır. Binalar ağ kapsamı dışında başlar (ADR-035).")

    @property
    def ek(self) -> dict[str, Any]:
        """kampus.ek'e yazılacak kaynak bilgisi."""
        return {"kaynak": "osm", "osm": {"sinir": str(self.sinir_kimligi), "veri_tarihi": self.osm_tarihi,
                                         "bina": len(self.binalar)}}


def osm_kampusu_donustur(yanit: dict[str, Any], sinir: OsmKimligi, *, varsayilan_kat: int = VARSAYILAN_KAT,
                         kod_oneki: str = "B") -> OsmKampusu:
    """Overpass JSON yanıtı → OsmKampusu. Sınır yanıtta yoksa ya da sınırda hiç bina yoksa OsmKampusuHatasi.

    Örnek: osm_kampusu_donustur(yanit, OsmKimligi("way", 438269427)).binalar[0]
           → {"kod": "B01", "ad": "Adsız yapı", "tur": "Belirsiz", "kat": 2, "kullanici": 0, "enlem": 38.69…, ...}"""
    ogeler = yanit.get("elements") or []
    sinir_ogesi = next((e for e in ogeler if e.get("type") == sinir.tur and e.get("id") == sinir.no), None)
    if sinir_ogesi is None:
        raise OsmKampusHatasi(f"yanıtta kampüs sınırı {sinir} yok (kimlik doğru mu? OSM'de silinmiş olabilir)")
    sonuc = OsmKampusu(sinir_kimligi=sinir, sinir=_sinir_geojson(sinir_ogesi),
                       osm_tarihi=(yanit.get("osm3s") or {}).get("timestamp_osm_base", "bilinmiyor"))

    adaylar: list[KaynakBina] = []
    for e in ogeler:
        etiketler = e.get("tags") or {}
        if "building" not in etiketler or (e.get("type") == sinir.tur and e.get("id") == sinir.no):
            continue
        parcalar, atlanan = _parcalar(e)
        sonuc.atlanan_uye += atlanan
        parcalar = [p for p in parcalar if len(p[0]) >= 3]
        if not parcalar:
            continue
        kimlik = f"{e['type']}/{e['id']}"
        kat, osmden = kat_cikar(etiketler, varsayilan_kat)
        adaylar.append(KaynakBina(
            parcalar=parcalar, ad=etiketler.get("name") or etiketler.get("name:tr") or None, ad_kaynagi=OSM_KAYNAGI,
            tur=bina_turu_cikar(etiketler), kat=kat, kat_kaynaktan=osmden, sira=(e["type"], e["id"]),
            konum_kaynagi=f"{OSM_KAYNAGI} şekil merkezi ({kimlik})", sekil_kaynagi=OSM_KAYNAGI, atif=OSM_ATIF,
            sablon="OSM",
            # Kaynağa dair değişmeyen bilgiler: içe aktarma anındaki OSM etiketleri ve kat etiketi vardı mı.
            # (Kat sonradan elle değişse de bu bilgiler doğru kalır; "şu anki kat varsayım mı" sorusu için değil.)
            ek={"osm": kimlik, "osm_etiketleri": etiketler, "osm_kat_etiketi": osmden},
            sekil_ek={"osm": kimlik}))
    if not adaylar:
        raise OsmKampusHatasi(f"{sinir} sınırı içinde building=* etiketli çizim yok")
    sonuc.binalar, sonuc.sekiller, sonuc.varsayilan_katli = binalari_kur(adaylar, kod_oneki)
    return sonuc
