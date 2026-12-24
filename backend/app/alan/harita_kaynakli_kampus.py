"""Açık harita verisinden kampüs: kaynaktan bağımsız ortak kurallar (ADR-034, ADR-035; 13 Aralık).

Neden ayrı modül? Kampüsü iki kaynaktan kurabiliyoruz: OpenStreetMap (alan/osm_kampus.py, Overpass yanıtı) ve
Overture Maps (alan/overture_kampus.py, GeoJSON). İkisinin ortak işi aynıdır ve aynı sonucu vermelidir:
  - şeklin alan merkezi (bina noktası), taban alanı (m²);
  - kod sırası B01, B02 … (kuzeyden güneye 100 m'lik şerit, şerit içinde batıdan doğuya);
  - bina kaydı (topoloji tablosunun alanları) ve 3B'nin/Harita'nın beklediği şekil kaydı ("parcalar" biçimi).
Bu kurallar bir kez burada yazılır; kaynak modülleri yalnız "kendi biçimini KaynakBina listesine çevirmeyi" bilir.
(Önce taşındı, sonra değiştirildi: 13 Aralık'ta Fırat OSM yanıtı taşımadan önce ve sonra bayt bayt aynı 55 kaydı verdi;
değiştirme adımında her kayda yalnız 'ad_kaynagi' ve 'ag_kapsaminda' eklendi.)

Ağ kapsamı (ADR-035): haritadan gelen her bina sisteme girer ama ağ kapsamı DIŞINDA başlar (ag_kapsaminda=False). Ağ
yalnız kapsamdaki binalarda kurulur; kapsam dışı binalar analiz uyarılarına girmez (alan/ag_kapsami.py).

Saf Python: ağ, veritabanı, FastAPI yok.
"""
import math
from dataclasses import dataclass, field
from typing import Any

from backend.app.alan.bina_sekli import KAT_YUKSEKLIGI_M
from backend.app.alan.bina_turu import BinaTuru

SERIT_M = 100                          # numaralamada kuzey–güney şerit genişliği
AD_VARSAYILAN = "varsayılan"           # ad kaynağı: kaynakta ad yok, AD_ADSIZ yazıldı
AD_ADSIZ = "Adsız yapı"                # numaralı ad ("Bina 12") verilmez: gerçek ad sanılıyordu (ADR-038)
AD_ELLE = "elle"                       # ad kaynağı: ağ yöneticisi adı elle girdi ya da değiştirdi
M_DERECE_ENLEM = 111320                # bir enlem derecesi ≈ 111,32 km

# --- geometri (saf; küçük alanlarda düzlem yaklaşımı yeterli) -------------------------------------

Halka = list[tuple[float, float]]      # [(boylam, enlem), ...], ilk nokta sonda tekrar EDİLMEZ
Parca = tuple[Halka, list[Halka]]      # (dış halka, iç halkalar = avlular)


def isaretli_alan(h: Halka) -> float:
    """Ayakkabı bağı (shoelace) formülü, derece² cinsinden; işaret yön bilgisidir."""
    return sum(h[i - 1][0] * h[i][1] - h[i][0] * h[i - 1][1] for i in range(len(h))) / 2


def _alan_ve_merkez(h: Halka) -> tuple[float, float, float]:
    """(|alan|, merkez boylam, merkez enlem). Alan sıfırsa köşe ortalaması."""
    a = isaretli_alan(h)
    if abs(a) < 1e-18:
        return 0.0, sum(p[0] for p in h) / len(h), sum(p[1] for p in h) / len(h)
    cx = cy = 0.0
    for i in range(len(h)):
        (x0, y0), (x1, y1) = h[i - 1], h[i]
        k = x0 * y1 - x1 * y0
        cx += (x0 + x1) * k
        cy += (y0 + y1) * k
    return abs(a), cx / (6 * a), cy / (6 * a)


def alan_merkezi(parcalar: list[Parca]) -> tuple[float, float]:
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


def alan_m2(parcalar: list[Parca]) -> float:
    """Taban alanı (m²), avlular çıkarılmış."""
    if not parcalar:
        return 0.0
    enlem = parcalar[0][0][0][1]
    olcek = M_DERECE_ENLEM * M_DERECE_ENLEM * math.cos(math.radians(enlem))
    return sum(_alan_ve_merkez(d)[0] - sum(_alan_ve_merkez(x)[0] for x in dl) for d, dl in parcalar) * olcek


def icinde_mi(nokta: tuple[float, float], h: Halka) -> bool:
    """Işın atma: (boylam, enlem) noktası halkanın içinde mi?"""
    x, y = nokta
    ic = False
    for i in range(len(h)):
        (x1, y1), (x2, y2) = h[i], h[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ic = not ic
    return ic


def kapat(h: Halka) -> list[list[float]]:
    """Halka → GeoJSON koordinatları (ilk nokta sonda tekrar edilir)."""
    return [[x, y] for x, y in h] + [[h[0][0], h[0][1]]]


def geojson_geometrisi(parcalar: list[Parca]) -> dict[str, Any]:
    """Parçalar → GeoJSON Polygon (tek parça) ya da MultiPolygon."""
    if len(parcalar) == 1:
        return {"type": "Polygon", "coordinates": [kapat(parcalar[0][0])] + [kapat(x) for x in parcalar[0][1]]}
    return {"type": "MultiPolygon", "coordinates": [[kapat(d)] + [kapat(x) for x in dl] for d, dl in parcalar]}


# --- kaynaktan bağımsız bina adayı ve kampüs kurulumu ------------------------------------------------

@dataclass
class KaynakBina:
    """Bir kaynaktan (OSM, Overture) gelen, kampüse girecek bina adayı. Kaynak modülü doldurur.

    ad: kaynakta ad yoksa None (AD_ADSIZ yazılır). sira: aynı konumdaki binalarda tekrarlanabilir sıra için
    kaynak kimliği (ör. ("way", 123)). ad_kaynagi: adın kaynağı (ad yoksa "varsayılan" yazılır). ek: bina kaydının 'ek' alanı (kaynağa dair değişmeyen bilgiler).
    sekil_ek: şekil kaydına eklenecek kaynak alanları (ör. {"osm": "way/123"})."""
    parcalar: list[Parca]
    ad: str | None
    tur: BinaTuru
    kat: int
    kat_kaynaktan: bool
    sira: tuple
    konum_kaynagi: str
    sekil_kaynagi: str
    atif: str
    sablon: str
    ek: dict[str, Any] = field(default_factory=dict)
    sekil_ek: dict[str, Any] = field(default_factory=dict)
    ad_kaynagi: str | None = None      # ad varsa nereden geldiği ("OpenStreetMap", "Meta (Overture yerleri)" …)


def sira_anahtari(enlem: float, boylam: float, sira: tuple) -> tuple:
    """Kuzeyden güneye şerit, şerit içinde batıdan doğuya; eşitlikte kaynak kimliği (tekrarlanabilir sıra)."""
    return (-round(enlem * M_DERECE_ENLEM / SERIT_M), boylam) + tuple(sira)


def binalari_kur(adaylar: list[KaynakBina], kod_oneki: str = "B"
                 ) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], int]:
    """Adaylar → (bina kayıtları, kod → şekil kaydı, katı varsayım olan bina sayısı).

    Kod: B01 … (100'den çok binada B001 …: sıralama bozulmasın, kod 10 karakteri geçmesin). Konum: şeklin alan
    merkezi. Kullanıcı 0, kritik değil, veri merkezi yok: bunları ağ yöneticisi girer (ADR-034)."""
    merkezli = []
    for a in adaylar:
        enlem, boylam = alan_merkezi(a.parcalar)
        merkezli.append((a, enlem, boylam))
    merkezli.sort(key=lambda x: sira_anahtari(x[1], x[2], x[0].sira))
    genislik = max(2, len(str(len(merkezli))))
    binalar: list[dict[str, Any]] = []
    sekiller: dict[str, dict[str, Any]] = {}
    varsayilan_katli = 0
    for no, (a, enlem, boylam) in enumerate(merkezli, 1):
        kod = f"{kod_oneki}{no:0{genislik}d}"
        varsayilan_katli += not a.kat_kaynaktan
        ad = a.ad or AD_ADSIZ
        binalar.append({
            "kod": kod, "ad": ad, "ad_kaynagi": (a.ad_kaynagi or "bilinmiyor") if a.ad else AD_VARSAYILAN,
            "tur": a.tur.value, "kat": a.kat, "kullanici": 0,
            "kritik": False, "enlem": round(enlem, 7), "boylam": round(boylam, 7),
            "konum_kaynagi": a.konum_kaynagi, "ag_kapsaminda": False, "ek": a.ek,
        })
        yukseklik = round(a.kat * KAT_YUKSEKLIGI_M, 2)
        sekiller[kod] = {
            "type": "Feature",
            "properties": {
                "kod": kod, "ad": ad, "kaynak": a.sekil_kaynagi, **a.sekil_ek, "atif": a.atif, "sablon": a.sablon,
                "kat": a.kat, "yukseklik_m": yukseklik,
                "parcalar": [{"d_poligon": kapat(d), "delik": [kapat(x) for x in dl] or None,
                              "yukseklik_m": yukseklik, "cam": False} for d, dl in a.parcalar],
            },
            "geometry": geojson_geometrisi(a.parcalar),
        }
    return binalar, sekiller, varsayilan_katli


def parcalarda_mi(nokta: tuple[float, float], parcalar: list[Parca]) -> bool:
    """Nokta bir parçanın dış halkasında ve avlularının dışında mı?"""
    return any(icinde_mi(nokta, d) and not any(icinde_mi(nokta, x) for x in dl) for d, dl in parcalar)


def ad_kaynagi_guncellemesi(eski: dict[str, Any], alanlar: dict[str, Any]) -> dict[str, str]:
    """Bina düzenlenirken ad değiştiyse ad kaynağı "elle" olur (eski kaynak artık doğru değil).

    Yalnız ad kaynağı izlenen binada (satırda 'ad_kaynagi' sütunu var: OSM/Overture'dan kurulan kampüs). Fırat gibi
    CSV'den gelen kampüste sütun yoktur; değişiklik listesine bir şey eklenmez.
    Örnek: ad_kaynagi_guncellemesi({"ad": "Adsız yapı", "ad_kaynagi": "varsayılan"}, {"ad": "Kütüphane"})
           → {"ad_kaynagi": "elle"}"""
    if "ad_kaynagi" not in eski or "ad" not in alanlar or alanlar["ad"] == eski.get("ad"):
        return {}
    return {"ad_kaynagi": AD_ELLE}
