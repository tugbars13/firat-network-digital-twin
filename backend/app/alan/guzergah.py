"""Kablo güzergâhı: binalar arası hatların yol ağı üzerinde en kısa yolu (ADR-040, 25 Aralık).

Neden? K9 uzunluğu kuş uçuşu × 1,3'tür; gerçekte kablo yolu ve kanalı izler. Zemindeki yol çizimleri
(kampus.ek["zemin"], ADR-036) bir grafa çevrilir: düğüm = yolun köşe noktası, kenar = iki köşe arası, ağırlık = metre.

Adımlar:
1. yol_agi(): yolların en büyük bağlı parçası alınır; her bina kendine en yakın yola dik iner (bağlantı noktası) ve
   o yol parçası orada bölünür. Bölme bütün binalar için BİR kez yapılır: iki hat aynı yoldan geçiyorsa aynı
   kenarları kullanır, ortak yol birebir karşılaştırılabilir.
2. guzergah(): Dijkstra (networkx) ile en düşük maliyetli yol: bina → bağlantı noktası → yol → bağlantı noktası → bina.
   Maliyet = metre; kampüs sınırının dışındaki metre KAMPUS_DISI_CEZA ile çarpılır. Neden ceza, yasak değil? Kampüsün
   iki parçası arasında tek geçiş dış yol olabilir; yasak o hatları güzergâhsız bırakırdı. Uzunluğa ceza girmez.
3. hat_guzergahi(): uzunluk = güzergâh + iki uçta bina içi pay. Güzergâh yoksa K9 ve "güzergâh yok" dayanağı.

Saklama: bağlantı satırının "route" sütunu ("boylam enlem;boylam enlem;..."), yöntem "length_basis"te. Geometri
hatta durduğu için hat silinince gider, bina taşınınca temizlenir; ayrı tabloyla eşzamanlama derdi yoktur.

Sınırlar: yol çizgisinin altında kanal olduğu tasarım varsayımıdır (gerçek altyapı verisi yok). Yan yana çizilmiş iki
şerit (bölünmüş yol) ayrı yol sayılır. Saf modül: veritabanı ve HTTP yok.
"""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import networkx as nx

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.cihaz_tasima import K9_DAYANAGI
from backend.app.alan.depo_arayuzu import Satir, VarlikDegisikligi
from backend.app.alan.fark import Degisiklik
from backend.app.alan.geo import DUNYA_YARICAPI_M, mesafe, nokta_mesafesi_m
from backend.app.alan.harita_kaynakli_kampus import Parca, parcalarda_mi

GUZERGAH_SUTUNU = "route"
# Tasarım varsayımı (docs/kaynaklar.md): bina girişinden kabine kadar yatay + düşey yol ve servis payı, her uçta
BINA_ICI_PAY_M = 20
# Tasarım varsayımı: bundan uzaktaki yola bina bağlanmaz (firat-osm'de en uzak bina ~70 m)
EN_UZAK_YOL_M = 150
# Tasarım varsayımı: kampüs dışındaki 1 m yol, içerideki 10 m kadar "pahalı" (kazı izni, başkasının arazisi)
KAMPUS_DISI_CEZA = 10
GUZERGAH_DAYANAGI = f"Güzergâh (yol ağı + bina içi 2 × {BINA_ICI_PAY_M} m)"
GUZERGAH_YOK_DAYANAGI = "K9 (kuş uçuşu × güzergâh katsayısı; güzergâh yok)"

Nokta = tuple[float, float]          # (boylam, enlem), GeoJSON sırası


def noktalar(metin: str | None) -> list[Nokta]:
    """"39.1 38.6;39.2 38.6" → [(39.1, 38.6), (39.2, 38.6)]; boş → []."""
    return [(float(b), float(e)) for b, e in (p.split(" ") for p in (metin or "").split(";") if p)]


def metne(yol: Iterable[Nokta]) -> str:
    return ";".join(f"{b} {e}" for b, e in yol)


def yol_uzunlugu_m(yol: list[Nokta]) -> float:
    return sum(nokta_mesafesi_m(a, b) for a, b in zip(yol, yol[1:]))


def _dik_in(p: Nokta, a: Nokta, b: Nokta) -> tuple[float, float]:
    """p'nin a–b parçasına en yakın noktası: (parça üzerindeki oran 0–1, metre cinsinden uzaklık).
    Birkaç yüz metrede yer düz sayılır (boylam cos(enlem) ile ölçeklenir)."""
    k = math.cos(math.radians(p[1]))
    ax, ay, bx, by = (a[0] - p[0]) * k, a[1] - p[1], (b[0] - p[0]) * k, b[1] - p[1]
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
    return t, math.radians(math.hypot(ax + t * dx, ay + t * dy)) * DUNYA_YARICAPI_M


def kampus_disi_m(a: Nokta, b: Nokta, sinir: list[Parca]) -> float:
    """a–b yol parçasının kampüs sınırı dışında kalan uzunluğu (m); sınır bilinmiyorsa 0.
    Parça, sınırı kestiği yerlerden bölünür ve her dilimin ortası sınanır: uzun bir parça sınırı geçse de doğru."""
    if not sinir:
        return 0.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    kesim = {0.0, 1.0}
    for dis, icler in sinir:
        for halka in (dis, *icler):
            for (x1, y1), (x2, y2) in zip(halka, [*halka[1:], halka[0]]):
                ex, ey = x2 - x1, y2 - y1
                payda = dx * ey - dy * ex
                if payda:
                    t = ((x1 - a[0]) * ey - (y1 - a[1]) * ex) / payda
                    u = ((x1 - a[0]) * dy - (y1 - a[1]) * dx) / payda
                    if 0 < t < 1 and 0 <= u <= 1:
                        kesim.add(t)
    ts = sorted(kesim)
    disarida = sum(t2 - t1 for t1, t2 in zip(ts, ts[1:])
                   if not parcalarda_mi((a[0] + (t1 + t2) / 2 * dx, a[1] + (t1 + t2) / 2 * dy), sinir))
    return disarida * nokta_mesafesi_m(a, b)


@dataclass(frozen=True)
class YolAgi:
    """graf: yol ağı; giris: bina kodu → yola bağlandığı düğüm (yola uzak bina yok)."""
    graf: nx.Graph
    giris: dict[str, Nokta]
    konum: dict[str, Nokta]
    sinir: list[Parca]

    def guzergah(self, a: str, b: str) -> list[Nokta] | None:
        """İki bina arası en uygun yol, bina merkezleri dahil; bulunamazsa None."""
        if a not in self.giris or b not in self.giris:
            return None
        yol = nx.shortest_path(self.graf, self.giris[a], self.giris[b], weight="maliyet")     # tek parça: yol hep var
        return [self.konum[a], *yol, self.konum[b]]


def _kenar(a: Nokta, b: Nokta, sinir: list[Parca]) -> dict[str, float]:
    m, dis = nokta_mesafesi_m(a, b), kampus_disi_m(a, b, sinir)
    return {"maliyet": m + (KAMPUS_DISI_CEZA - 1) * dis, "dista": dis > m / 2}


def yol_agi(zemin: dict[str, Any] | None, binalar: Iterable[Satir], sinir: list[Parca] | None = None) -> YolAgi:
    """Zemin GeoJSON'ı + binalar + kampüs sınırı → YolAgi. Bina yola inerken de aynı ceza geçerlidir: dış yol daha
    yakın olsa bile içeride uygun (ceza katı içinde) bir yol varsa ona iner. Yalnız en büyük bağlı parça kullanılır: kopuk küçük bir yola bağlanan
    bina hiçbir yere ulaşamazdı."""
    sinir = sinir or []
    graf = nx.Graph()
    for f in (zemin or {}).get("features", []):
        if f["properties"].get("sinif") == "yol" and f["geometry"]["type"] == "LineString":
            c = [(float(p[0]), float(p[1])) for p in f["geometry"]["coordinates"]]
            graf.add_edges_from((a, b, _kenar(a, b, sinir)) for a, b in zip(c, c[1:]) if a != b)
    konum = {b["kod"]: (float(b["boylam"]), float(b["enlem"])) for b in binalar}
    if not graf:
        return YolAgi(graf, {}, konum, sinir)
    graf = graf.subgraph(max(nx.connected_components(graf), key=len)).copy()
    kenarlar = [(a, b, KAMPUS_DISI_CEZA if v["dista"] else 1) for a, b, v in graf.edges(data=True)]
    giris: dict[str, Nokta] = {}
    bolunecek: dict[tuple[Nokta, Nokta], list[tuple[float, Nokta]]] = defaultdict(list)
    for kod, p in konum.items():
        adaylar = [(uzak * ceza, t, a, b) for a, b, ceza in kenarlar
                   for t, uzak in (_dik_in(p, a, b),) if uzak <= EN_UZAK_YOL_M]
        if not adaylar:
            continue
        _, t, a, b = min(adaylar)
        n = (round(a[0] + t * (b[0] - a[0]), 6), round(a[1] + t * (b[1] - a[1]), 6))
        giris[kod] = n
        if n not in (a, b):
            bolunecek[a, b].append((t, n))
    for (a, b), ara in bolunecek.items():
        zincir = [a, *dict.fromkeys(n for _, n in sorted(ara)), b]
        graf.remove_edge(a, b)
        graf.add_edges_from((x, y, _kenar(x, y, sinir)) for x, y in zip(zincir, zincir[1:]))
    return YolAgi(graf, giris, konum, sinir)


def hat_guzergahi(ag: YolAgi, a: Satir, b: Satir, katsayi: float) -> dict[str, str]:
    """İki bina arasındaki hattın uzunluğu, yöntemi ve geometrisi (bağlantı satırının üç sütunu)."""
    yol = ag.guzergah(a["kod"], b["kod"])
    if yol is None:
        return {"fiber_length_m": str(mesafe(a, b, katsayi)), "length_basis": GUZERGAH_YOK_DAYANAGI, GUZERGAH_SUTUNU: ""}
    dis = guzergah_disi_m(yol, ag.sinir)
    return {"fiber_length_m": str(guzergahli_uzunluk(yol)),
            "length_basis": GUZERGAH_DAYANAGI + (f"; {dis} m kampüs dışında" if dis else ""),
            GUZERGAH_SUTUNU: metne(yol)}


def guzergah_disi_m(yol: list[Nokta], sinir: list[Parca]) -> int:
    return round(sum(kampus_disi_m(a, b, sinir) for a, b in zip(yol, yol[1:])))


def guzergahli_uzunluk(yol: list[Nokta]) -> int:
    return round(yol_uzunlugu_m(yol)) + 2 * BINA_ICI_PAY_M


def guzergah_degisiklikleri(model: AgModeli, zemin: dict[str, Any] | None,
                            katsayi: float, sinir: list[Parca] | None = None) -> list[VarlikDegisikligi]:
    """Binalar arası bütün hatların güzergâhı; yalnız değişen sütunlar listeye girer (tekrarı boş liste verir)."""
    cihaz_binasi = {d["device_id"]: d["building_id"] for d in model.cihazlar}
    binalar = {b["kod"]: b for b in model.binalar}
    hatlar = [(l, cihaz_binasi[l["source_device"]], cihaz_binasi[l["target_device"]]) for l in model.baglantilar]
    hatlar = [x for x in hatlar if x[1] != x[2]]
    ag = yol_agi(zemin, [binalar[k] for k in dict.fromkeys(k for _, a, b in hatlar for k in (a, b))], sinir)
    liste: list[VarlikDegisikligi] = []
    for l, a, b in hatlar:
        degisen = {k: v for k, v in hat_guzergahi(ag, binalar[a], binalar[b], katsayi).items() if l.get(k, "") != v}
        if degisen:
            liste.append(("baglanti", Degisiklik("guncelle", l["link_id"], degisen)))
    return liste


def guzergahi_temizle(l: Satir) -> dict[str, str]:
    """Hattın ucu taşınınca eski güzergâh geçersizdir: geometri boşalır, dayanak K9'a döner. Güzergâhı olmayan hatta
    (Fırat'ın bütün hatları) boş sözlük: satır biçimi değişmez."""
    return {GUZERGAH_SUTUNU: "", "length_basis": K9_DAYANAGI} if l.get(GUZERGAH_SUTUNU) else {}


def ortak_yol_m(a: Satir, b: Satir) -> int:
    """İki hattın aynı yol parçalarından geçen uzunluğu (m). İlk ve son parça (binadan yola iniş) sayılmaz: aynı
    binadan çıkan iki hat orada zaten yan yanadır."""
    def parcalar(l: Satir) -> set[frozenset[Nokta]]:
        yol = noktalar(l.get(GUZERGAH_SUTUNU))[1:-1]
        return {frozenset(p) for p in zip(yol, yol[1:]) if p[0] != p[1]}
    return round(sum(nokta_mesafesi_m(*p) for p in parcalar(a) & parcalar(b)))
