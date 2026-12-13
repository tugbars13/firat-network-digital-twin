"""Overture Maps'ten kampüs: bina ve yer (places) GeoJSON'u + OSM kampüs sınırı → bina kayıtları ve şekiller (ADR-035).

Neden Overture? OSM'de Fırat kampüs sınırı içinde 55 bina çizimi var; kampüsün çoğu eksik. Overture Maps aynı OSM
çizimlerini (55'in 55'i) ve onlarla çakışmayan Microsoft ML Buildings çizimlerini birleştirip tek veri seti olarak
yayımlıyor (2026-11-18.0: Fırat sınırı içinde 327 bina). Adlar için Overture "places" (Meta, Microsoft, AllThePlaces …)
kullanılır: bir yer (ör. "Fırat Üniversitesi Veteriner Fakültesi") bir binanın içine düşüyorsa ad oradan gelir.

Neden saf ve ayrı? Hangi binanın alınacağı, adın nereden geleceği, türün neye göre seçileceği iş kurallarıdır; ağ ve
veritabanı olmadan uydurma bir örnekle test edilir (tests/alan/test_overture_kampus.py; gerçek veri test klasörüne
girmez). İndirme altyapi/overture_istemcisi.py'nin, yazma servisler/osm_aktarim_servisi.py'nin işidir. Kod sırası, alan
merkezi, şekil kaydı ve ağ kapsamı OSM ile ORTAKTIR (alan/harita_kaynakli_kampus.py).

Kurallar (13 Aralık kararları; ADR-035):
- Sınır: Overture'da üniversite sınırı yok; sınır OSM'den gelir (ör. way 438269427). Şeklinin alan merkezi sınır
  içinde kalan HER bina alınır.
- Küçük yapı eşiği: en_kucuk_alan_m2 (varsayılan 0 = hepsi). Verilirse altındaki yapı alınmaz; adı, içine binaya özgü bir
  yer düşmesi ya da OSM işlev etiketi (Overture 'class') varsa yine alınır. Kaç binanın 100 m² altında olduğu sonuçta
  sayılır (KUCUK_YAPI_SINIRI_M2; yalnız bilgi).
- Ad önceliği: binanın kendi adı (Overture names.primary) → içine düşen, kategorisi binaya özgü (BINA_KATEGORILERI) ve
  güveni AD_GUVEN_ESIGI (0,7, tasarım varsayımı) ya da üstü olan yerlerin en güvenilirinin adı → "Bina <numara>".
  Adın kaynağı her binada ayrı alan (ad_kaynagi).
- Tür: OSM ile aynı kurallar (alan/osm_kampus.py: bina_turu_cikar; 'class' OSM'nin building etiketidir); çıkmazsa adı
  veren yerin kategorisinden (YER_TURU); o da yoksa "Belirsiz".
- Kat: Overture num_floors; yoksa varsayılan (2, tasarım varsayımı). Fırat'ta hiçbir binada yok.
- Şekil kaynağı: binanın asıl kaynağı (sources[0].dataset: "OpenStreetMap", "Microsoft ML Buildings" …). Şekil gerçek
  taban izidir (properties.gercek = True: 3B büyütmez). Atıf: "© OpenStreetMap katkıcıları, Overture Maps Foundation".
- Ağ kapsamı: her bina kapsam DIŞINDA başlar (ag_kapsaminda=False); ağ yöneticisi kapsamı açar.
"""
import json
from dataclasses import dataclass, field
from typing import Any

from backend.app.alan.bina_turu import BinaTuru
from backend.app.alan.harita_kaynakli_kampus import (AD_VARSAYILAN, KaynakBina, Parca, alan_m2, alan_merkezi,
                                                     binalari_kur, parcalarda_mi)
from backend.app.alan.osm_kampus import VARSAYILAN_KAT, OsmKimligi, bina_turu_cikar

OVERTURE_ATIF = "© OpenStreetMap katkıcıları, Overture Maps Foundation"
EN_KUCUK_ALAN_M2 = 0            # varsayılan: sınır içindeki BÜTÜN binalar (13 Aralık kararı; komut satırından değişir)
KUCUK_YAPI_SINIRI_M2 = 100      # yalnız rapor: bunun altındaki bina sayısı (trafo, kulübe olabilir)
AD_GUVEN_ESIGI = 0.7            # tasarım varsayımı: Overture yer güveni (0–1) bunun altındaysa ad alınmaz

# Bina olmayan yerler ad vermez (ATM, kafe, mağaza, park …): adı fakülteyi ansa da binayı göstermez. Fırat'ta
# "Fırat Üniv. Veterinerlik Fakültesi" adlı bir ATM var (13 Aralık raporu).
BINA_KATEGORILERI = frozenset({"college_university", "campus_building", "library", "museum", "event_venue",
                               "specialty_school", "hospital", "gym", "lodging", "emergency_department"})
# Ad veren yerin kategorisi → tür (yalnız binanın kendi etiketinden tür çıkmazsa). lodging yalnız adında yurt varsa.
YER_TURU = {"library": BinaTuru.KUTUPHANE, "hospital": BinaTuru.HASTANE, "emergency_department": BinaTuru.HASTANE,
            "gym": BinaTuru.SPOR_TESISI, "museum": BinaTuru.DESTEK, "event_venue": BinaTuru.DESTEK}


class OvertureKampusHatasi(ValueError):
    """Overture verisi kampüse çevrilemiyor (biçim bozuk, sınırda bina yok)."""


@dataclass
class OvertureKampusu:
    """Dönüşümün sonucu; alanlar OsmKampusu ile aynı anlamda (servis ikisini aynı yoldan yazar)."""
    sinir_kimligi: OsmKimligi
    sinir: dict[str, Any]
    osm_tarihi: str
    surum: str
    binalar: list[dict[str, Any]] = field(default_factory=list)
    sekiller: dict[str, dict[str, Any]] = field(default_factory=dict)
    atlanan_uye: int = 0
    varsayilan_katli: int = 0
    disarida: int = 0                   # merkezi sınırın dışında kalan (indirme kutusunda olup kampüste olmayan)
    elenen_kucuk: int = 0               # eşiğin altında, istisnası olmayan
    elenen_kaynak: int = 0              # izin verilmeyen kaynaktan
    kucuk_yapi: int = 0                 # alınanlardan KUCUK_YAPI_SINIRI_M2 altında olan (bilgi)
    en_kucuk_alan_m2: float = EN_KUCUK_ALAN_M2
    kaynak_sayilari: dict[str, int] = field(default_factory=dict)
    ad_kaynak_sayilari: dict[str, int] = field(default_factory=dict)

    @property
    def kaynak_metni(self) -> str:
        """Sınırın ve kampüs açıklamasının kaynak satırı."""
        return (f"Overture Maps {self.surum} (binalar: {', '.join(sorted(self.kaynak_sayilari))}; ODbL); sınır "
                f"OpenStreetMap {self.sinir_kimligi}, veri tarihi {self.osm_tarihi}; {OVERTURE_ATIF}")

    @property
    def aciklama(self) -> str:
        esik = (f" {self.en_kucuk_alan_m2:g} m²'den küçük yapılar alınmadı (tasarım varsayımı)."
                if self.en_kucuk_alan_m2 > 0 else "")
        return (f"Binalar Overture Maps'ten içe aktarıldı ({self.kaynak_metni}). Konumlar ve şekiller açık harita "
                f"verisidir; adlar binanın kendi adından ya da içine düşen Overture yerinden gelir (her binada ad "
                f"kaynağı yazılı).{esik} Binalar ağ kapsamı dışında başlar. Ağ (cihaz, kablo) ve kullanıcı sayıları "
                f"sentetiktir; kat bilgisi olmayan binalarda kat tasarım varsayımıdır (2).")

    @property
    def ek(self) -> dict[str, Any]:
        """kampus.ek'e yazılacak kaynak bilgisi."""
        return {"kaynak": "overture",
                "overture": {"surum": self.surum, "bina": len(self.binalar), "kaynaklar": self.kaynak_sayilari,
                             "ad_kaynaklari": self.ad_kaynak_sayilari, "en_kucuk_alan_m2": self.en_kucuk_alan_m2,
                             "elenen_kucuk": self.elenen_kucuk, "elenen_kaynak": self.elenen_kaynak,
                             "kucuk_yapi_100_m2_alti": self.kucuk_yapi},
                "osm": {"sinir": str(self.sinir_kimligi), "veri_tarihi": self.osm_tarihi}}


# --- GeoJSON okuma yardımcıları ------------------------------------------------------------------

def _deger(v: Any) -> Any:
    """Bazı yazıcılar iç içe alanları JSON metni olarak yazar ('{"primary": ...}'); ikisini de kabul et."""
    if v == "null":
        return None
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def _ozellikler(f: dict[str, Any]) -> dict[str, Any]:
    return {k: _deger(v) for k, v in (f.get("properties") or {}).items()}


def _ad(p: dict[str, Any]) -> str | None:
    """names.primary; names yoksa, null ya da sözlük değilse None."""
    adlar = p.get("names")
    ad = adlar.get("primary") if isinstance(adlar, dict) else None
    return ad.strip() or None if isinstance(ad, str) else None


def _halka(koordinatlar: list[list[float]]) -> list[tuple[float, float]]:
    h = [(float(p[0]), float(p[1])) for p in koordinatlar]
    if len(h) > 1 and h[0] == h[-1]:
        h = h[:-1]
    return h


def geojson_parcalari(geometri: dict[str, Any] | None) -> list[Parca]:
    """GeoJSON Polygon/MultiPolygon → parçalar (dış halka, avlular). Başka geometri ya da bozuk halka: boş liste."""
    if not geometri:
        return []
    if geometri.get("type") == "Polygon":
        poligonlar = [geometri.get("coordinates") or []]
    elif geometri.get("type") == "MultiPolygon":
        poligonlar = geometri.get("coordinates") or []
    else:
        return []
    parcalar: list[Parca] = []
    for pg in poligonlar:
        if not pg:
            continue
        dis = _halka(pg[0])
        if len(dis) >= 3:
            parcalar.append((dis, [h for h in (_halka(x) for x in pg[1:]) if len(h) >= 3]))
    return parcalar


def _ana_kaynak(p: dict[str, Any]) -> dict[str, Any]:
    kaynaklar = p.get("sources") or []
    return kaynaklar[0] if kaynaklar else {}


def _osm_kimligi(record_id: str | None) -> str | None:
    """Overture'da OSM kaydı 'w772244034@1' biçiminde → 'way/772244034'."""
    if not record_id or record_id[0] not in "nwr" or not record_id[1:].split("@")[0].isdigit():
        return None
    return f"{ {'n': 'node', 'w': 'way', 'r': 'relation'}[record_id[0]]}/{record_id[1:].split('@')[0]}"


def _kategori(p: dict[str, Any]) -> str:
    """Yer kategorisi: yeni şemada basic_category, eskide categories.primary."""
    kat = p.get("categories")
    return p.get("basic_category") or (kat.get("primary") if isinstance(kat, dict) else None) or ""


def _yer_kaynagi(p: dict[str, Any]) -> str:
    """Yerin veri kaynağı (Overture'ın kendi güven hesabı satırı sayılmaz): 'Meta', 'AllThePlaces' …"""
    adlar = []
    for k in p.get("sources") or []:
        if k.get("provider") == "overture" or k.get("dataset") == "Overture":
            continue
        d = k.get("dataset") or "?"
        adlar.append({"meta": "Meta"}.get(d, d))
    return ", ".join(dict.fromkeys(adlar)) or "?"


@dataclass
class _Yer:
    ad: str
    kategori: str
    guven: float
    kaynak: str
    kimlik: str
    nokta: tuple[float, float]


def ad_veren_yerler(yerler: dict[str, Any] | None) -> list[_Yer]:
    """Ad verebilecek yerler: adı var, kategorisi binaya özgü, güveni eşiğin üstünde, geometrisi nokta."""
    sonuc = []
    for f in (yerler or {}).get("features") or []:
        p = _ozellikler(f)
        g = f.get("geometry") or {}
        ad = _ad(p)
        guven = float(p.get("confidence") or 0)
        if g.get("type") != "Point" or not ad or _kategori(p) not in BINA_KATEGORILERI or guven < AD_GUVEN_ESIGI:
            continue
        x, y = g["coordinates"][:2]
        sonuc.append(_Yer(ad, _kategori(p), guven, _yer_kaynagi(p), str(p.get("id") or f.get("id") or ""),
                          (float(x), float(y))))
    return sonuc


def _tur(sinif: str, ad: str | None, yer: _Yer | None) -> BinaTuru:
    tur = bina_turu_cikar({"building": sinif or "yes", **({"name": ad} if ad else {})})
    if tur is BinaTuru.BELIRSIZ and yer is not None:
        if yer.kategori == "lodging" and ("yurt" in yer.ad.lower() or "yurd" in yer.ad.lower()):
            return BinaTuru.YURT
        return YER_TURU.get(yer.kategori, BinaTuru.BELIRSIZ)
    return tur


def _kat(p: dict[str, Any], varsayilan: int) -> tuple[int, bool]:
    try:
        kat = int(float(p.get("num_floors")))
    except (TypeError, ValueError):
        return varsayilan, False
    return (kat, True) if kat >= 1 else (varsayilan, False)


# --- ana dönüşüm -------------------------------------------------------------------------------

def overture_kampusu_donustur(binalar: dict[str, Any], yerler: dict[str, Any] | None, sinir: dict[str, Any],
                              sinir_kimligi: OsmKimligi, osm_tarihi: str, surum: str, *,
                              en_kucuk_alan_m2: float = EN_KUCUK_ALAN_M2, varsayilan_kat: int = VARSAYILAN_KAT,
                              kaynaklar: set[str] | None = None, kod_oneki: str = "B") -> OvertureKampusu:
    """Overture bina ve yer FeatureCollection'ları + sınır (GeoJSON geometrisi) → OvertureKampusu.

    kaynaklar: yalnız bu veri setlerinden gelen binalar (ör. {"OpenStreetMap", "Microsoft ML Buildings"}); None = hepsi.
    Örnek: overture_kampusu_donustur(binalar, yerler, sinir, OsmKimligi("way", 438269427), "2026-12-12T…",
           "2026-11-18.0").binalar[0] → {"kod": "B001", "ad": …, "ad_kaynagi": "varsayılan", "ag_kapsaminda": False, …}
    Hata: OvertureKampusHatasi (biçim bozuk ya da sınırda bina yok)."""
    if not isinstance(binalar, dict) or binalar.get("type") != "FeatureCollection":
        raise OvertureKampusHatasi("bina dosyası bir GeoJSON FeatureCollection değil")
    sinir_parcalari = geojson_parcalari(sinir)
    if not sinir_parcalari:
        raise OvertureKampusHatasi("kampüs sınırı kapalı bir alan değil")
    sonuc = OvertureKampusu(sinir_kimligi=sinir_kimligi, sinir=sinir, osm_tarihi=osm_tarihi, surum=surum,
                            en_kucuk_alan_m2=en_kucuk_alan_m2)
    ad_yerleri = [y for y in ad_veren_yerler(yerler) if parcalarda_mi(y.nokta, sinir_parcalari)]

    adaylar: list[KaynakBina] = []
    for f in binalar.get("features") or []:
        p = _ozellikler(f)
        parcalar = geojson_parcalari(f.get("geometry"))
        if not parcalar:
            continue
        enlem, boylam = alan_merkezi(parcalar)
        if not parcalarda_mi((boylam, enlem), sinir_parcalari):
            sonuc.disarida += 1
            continue
        ana = _ana_kaynak(p)
        veri_seti = ana.get("dataset") or "bilinmeyen kaynak"
        if kaynaklar is not None and veri_seti not in kaynaklar:
            sonuc.elenen_kaynak += 1
            continue
        kendi_adi = _ad(p)
        icindekiler = sorted((y for y in ad_yerleri if parcalarda_mi(y.nokta, parcalar)), key=lambda y: -y.guven)
        sinif = p.get("class") or ""
        alan = alan_m2(parcalar)
        if alan < en_kucuk_alan_m2 and not (kendi_adi or icindekiler or sinif):
            sonuc.elenen_kucuk += 1
            continue
        sonuc.kucuk_yapi += alan < KUCUK_YAPI_SINIRI_M2
        yer = icindekiler[0] if (icindekiler and not kendi_adi) else None
        if kendi_adi:
            ad, ad_kaynagi = kendi_adi, veri_seti
        elif yer:
            ad, ad_kaynagi = yer.ad, f"{yer.kaynak} (Overture yerleri)"
        else:
            ad, ad_kaynagi = None, AD_VARSAYILAN
        kat, kaynaktan = _kat(p, varsayilan_kat)
        kimlik = str(p.get("id") or f.get("id") or "")
        osm = _osm_kimligi(ana.get("record_id")) if veri_seti == "OpenStreetMap" else None
        lisans = ana.get("license") or "lisans belirtilmemiş"
        ek: dict[str, Any] = {
            "overture": {"id": kimlik, "surum": surum, "kaynak": veri_seti, "kayit": ana.get("record_id"),
                         "lisans": lisans, "sinif": sinif or None},
            "alan_m2": round(alan), "kat_kaynaktan": kaynaktan,
        }
        if osm:
            ek["osm"] = osm
        if yer:
            ek["ad_yeri"] = {"ad": yer.ad, "kategori": yer.kategori, "guven": round(yer.guven, 3),
                             "kaynak": yer.kaynak, "id": yer.kimlik}
        adaylar.append(KaynakBina(
            parcalar=parcalar, ad=ad, ad_kaynagi=ad_kaynagi, tur=_tur(sinif, ad, yer), kat=kat, kat_kaynaktan=kaynaktan,
            sira=("overture", kimlik),
            konum_kaynagi=f"{veri_seti} şekil merkezi (Overture {surum}{', ' + osm if osm else ''})",
            sekil_kaynagi=veri_seti, atif=f"{OVERTURE_ATIF} ({surum}); {veri_seti}, {lisans}", sablon="GERCEK",
            ek=ek, sekil_ek={"overture": kimlik, **({"osm": osm} if osm else {}), "gercek": True}))
        sonuc.kaynak_sayilari[veri_seti] = sonuc.kaynak_sayilari.get(veri_seti, 0) + 1
    if not adaylar:
        raise OvertureKampusHatasi(f"{sinir_kimligi} sınırı içinde (eşik ve kaynak süzgecinden sonra) bina yok")
    sonuc.binalar, sonuc.sekiller, sonuc.varsayilan_katli = binalari_kur(adaylar, kod_oneki)
    for b in sonuc.binalar:
        sonuc.ad_kaynak_sayilari[b["ad_kaynagi"]] = sonuc.ad_kaynak_sayilari.get(b["ad_kaynagi"], 0) + 1
    return sonuc
