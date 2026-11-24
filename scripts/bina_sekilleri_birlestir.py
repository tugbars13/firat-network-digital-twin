"""Bina şekilleri — birleştirme (son sürüm, şablon tabanlı).

Üç bina için gerçek OpenStreetMap poligonu, diğer 17 bina için onaylanmış
mimari şablonlardan (L/U/avlu/T-kule/kademeli+cam/tonoz/geniş-alçak/basit)
üretilmiş taban şekli. Çıktı: data/bina_sekilleri.geojson

Her Feature'ın properties.parcalar alanı, binanın bir ya da birden çok
"parça"dan (taban, kule, kademeli bloklar, cam bağlantı...) oluştuğunu
anlatır. Çatı/pencere/giriş gibi görsel detaylar burada DEĞİL, frontend'de
(Sahne3B.jsx) sablon+tur bilgisine göre üretilir — bu dosya yalnızca
gerçek taban geometrisini ve yüksekliği taşır.

Elle ölçüm aşamasından vazgeçildi (bkz. konuşma geçmişi); data/bina_olculeri.csv
artık kullanılmıyor/yok.

Çalıştırma:
    python3 scripts/bina_sekilleri_birlestir.py
"""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OSM_ESLESME = ROOT / "data" / "_osm_eslesme.json"
TOPOLOJI_CSV = ROOT / "data" / "topoloji.csv"
OUT = ROOT / "data" / "bina_sekilleri.geojson"

KABUL_OSM = {"KUT", "EGT", "TEK"}

# Onaylanan şablon ataması (bkz. konuşma geçmişi — danışman/öğrenci onayı alındı)
SABLON = {
    "REK": "T", "TIP": "KADEMELI", "SPB": "TONOZ",
    "YEM": "GENIS_ALCAK", "AKM": "GENIS_ALCAK",
    "BIDB": "BASIT", "MUZ": "BASIT",
    "MUH": "AVLU", "IIBF": "AVLU",
    "SAG": "U", "ILH": "U", "VET": "U", "MIM": "U", "FEN": "U",
    "ECZ": "L", "SUR": "L", "ITB": "L",
}
ASPECT = {"BASIT": 1.1, "GENIS_ALCAK": 2.0, "AVLU": 1.4, "U": 1.4, "L": 1.4, "TONOZ": 1.7, "T": 1.3, "KADEMELI": 2.4}

M_PER_DEG_LAT = 111320


def m_per_deg_lon(lat):
    return 111320 * math.cos(math.radians(lat))


def boyutlar(kat, kullanici, sablon):
    """Taban alanı kullanıcı/kat ile orantılı; 22-90 x 18-60 m aralığına kelepçelenir.
    Tasarım varsayımıdır, gerçek ölçüm değildir. (Üst sınır, YEM/KUT gibi gerçekte çok
    yakın binalar arasında 8 m boşluk payı bırakabilmek için bilerek ölçülü tutuldu —
    bkz. scripts/bina_cakisma_testi.mjs.)"""
    aspect = ASPECT[sablon]
    alan = max(kullanici, 50) * 10 / max(kat, 1)
    uzun = math.sqrt(alan * aspect)
    kisa = alan / uzun
    return max(22, min(60, round(uzun))), max(18, min(45, round(kisa)))


def sabit_aci(kod):
    """U/L bloklarının yönünü bina koduna göre SABİT (rastgele değil) seçer."""
    h = sum(ord(c) for c in kod)
    return [0, 90, 180, 270][h % 4]


def dikdortgen(uzun, kisa):
    L, S = uzun / 2, kisa / 2
    return [(-S, -L), (S, -L), (S, L), (-S, L)]


def dikdortgen_merkezli(cx, cy, genislik_x, derinlik_y):
    hw, hd = genislik_x / 2, derinlik_y / 2
    return [(cx - hw, cy - hd), (cx + hw, cy - hd), (cx + hw, cy + hd), (cx - hw, cy + hd)]


def kanat(dis, kat):
    return {"dis": dis, "delik": None, "yukseklik_m": round(kat * 3.5, 1), "cam": False}


def l_kanatlari(uzun, kisa, kat):
    """L şekli, SAÇ AYAĞI birleşen iki basit dikdörtgen kanada ayrılır. Her kanat kendi
    çatısını alacağı için (bkz. Cati) bu, tek-parça+çentikli poligondan daha iyi görsel verir."""
    L, S = uzun / 2, kisa / 2
    cutL, cutS = uzun * 0.45, kisa * 0.45
    kanat_a = dikdortgen_merkezli(0, -cutL / 2, kisa, uzun - cutL)              # alt, tam genişlik
    kanat_b = dikdortgen_merkezli(-cutS / 2, L - cutL / 2, kisa - cutS, cutL)   # üst, daralmış
    return [kanat(kanat_a, kat), kanat(kanat_b, kat)]


def u_kanatlari(uzun, kisa, kat):
    L, S = uzun / 2, kisa / 2
    avlu_yarim, avlu_derinlik = kisa * 0.25, uzun * 0.5
    taban = dikdortgen_merkezli(0, -avlu_derinlik / 2, kisa, uzun - avlu_derinlik)
    sol = dikdortgen_merkezli(-(S + avlu_yarim) / 2, L - avlu_derinlik / 2, S - avlu_yarim, avlu_derinlik)
    sag = dikdortgen_merkezli((S + avlu_yarim) / 2, L - avlu_derinlik / 2, S - avlu_yarim, avlu_derinlik)
    return [kanat(taban, kat), kanat(sol, kat), kanat(sag, kat)]


def avlu_kanatlari(uzun, kisa, kat):
    """Avlulu (courtyard) blok: ortada boşluk bırakan 4 kanatlı bir çerçeve. Delikli tek
    poligon yerine 4 ayrı dikdörtgen — her kanat kendi çatısını alır, avlu gerçekten açık kalır."""
    L, S = uzun / 2, kisa / 2
    hole_s, hole_l = kisa * 0.225, uzun * 0.225
    alt = dikdortgen_merkezli(0, -(L + hole_l) / 2, kisa, L - hole_l)
    ust = dikdortgen_merkezli(0, (hole_l + L) / 2, kisa, L - hole_l)
    sol = dikdortgen_merkezli(-(S + hole_s) / 2, 0, S - hole_s, 2 * hole_l)
    sag = dikdortgen_merkezli((S + hole_s) / 2, 0, S - hole_s, 2 * hole_l)
    return [kanat(alt, kat), kanat(ust, kat), kanat(sol, kat), kanat(sag, kat)]


def t_sekli(uzun, kisa, kat):
    return [
        {"dis": dikdortgen(uzun, kisa), "delik": None, "yukseklik_m": round(min(kat, 2) * 3.5, 1), "cam": False},
        {"dis": dikdortgen(uzun * 0.4, kisa * 0.45), "delik": None, "yukseklik_m": round(kat * 3.5, 1), "cam": False},
    ]


def kademeli_sekli(uzun, kisa, kat):
    blok_uzun = uzun * 0.24
    bosluk = uzun * 0.12
    merkezler = [-(blok_uzun + bosluk), 0, (blok_uzun + bosluk)]
    oranlar = [0.7, 1.0, 0.85]
    parcalar = []
    for my, oran in zip(merkezler, oranlar):
        taban = [(x, y + my) for x, y in dikdortgen(blok_uzun, kisa)]
        parcalar.append({"dis": taban, "delik": None, "yukseklik_m": round(kat * 3.5 * oran, 1), "cam": False})
    for i in range(len(merkezler) - 1):
        y0, y1 = merkezler[i] + blok_uzun / 2, merkezler[i + 1] - blok_uzun / 2
        orta, uzunluk = (y0 + y1) / 2, y1 - y0
        bag = [(x, y + orta) for x, y in dikdortgen(uzunluk, kisa * 0.4)]
        h = round(min(oranlar[i], oranlar[i + 1]) * kat * 3.5 * 0.85, 1)
        parcalar.append({"dis": bag, "delik": None, "yukseklik_m": h, "cam": True})
    return parcalar


def sablon_parcalari(sablon, uzun, kisa, kat):
    if sablon == "T":
        return t_sekli(uzun, kisa, kat)
    if sablon == "KADEMELI":
        return kademeli_sekli(uzun, kisa, kat)
    if sablon == "AVLU":
        return avlu_kanatlari(uzun, kisa, kat)
    if sablon == "L":
        return l_kanatlari(uzun, kisa, kat)
    if sablon == "U":
        return u_kanatlari(uzun, kisa, kat)
    return [kanat(dikdortgen(uzun, kisa), kat)]


def yerel_to_lonlat(yerel_noktalar, lat0, lon0, derece):
    """yerel_noktalar: [(yan, ileri), ...] — ileri ekseni derece=0 iken kuzeyi gösterir."""
    t = math.radians(derece)
    ileri_vek, yan_vek = (math.sin(t), math.cos(t)), (math.cos(t), -math.sin(t))
    mlon, mlat = m_per_deg_lon(lat0), M_PER_DEG_LAT
    sonuc = []
    for yan, ileri in yerel_noktalar:
        dE = ileri * ileri_vek[0] + yan * yan_vek[0]
        dN = ileri * ileri_vek[1] + yan * yan_vek[1]
        sonuc.append([lon0 + dE / mlon, lat0 + dN / mlat])
    return sonuc


def kapali(halka):
    return halka if halka[0] == halka[-1] else halka + [halka[0]]


def main():
    osm = {s["kod"]: s for s in json.loads(OSM_ESLESME.read_text(encoding="utf-8"))}
    with open(TOPOLOJI_CSV, encoding="utf-8") as f:
        binalar = {r["kod"]: r for r in csv.DictReader(f)}

    features = []
    ozet = []
    for kod, b in binalar.items():
        lat0, lon0, kat = float(b["enlem"]), float(b["boylam"]), int(b["kat"])

        if kod in KABUL_OSM and kod in osm:
            poli = osm[kod]["poligon"]  # [(lat, lon), ...]
            dis = kapali([[p[1], p[0]] for p in poli])
            parcalar = [{"d_poligon": dis, "delik": None, "yukseklik_m": round(kat * 3.5, 1), "cam": False}]
            kaynak, sablon = "OpenStreetMap", "OSM"
        else:
            sablon = SABLON[kod]
            uzun, kisa = boyutlar(kat, int(b["kullanici"]), sablon)
            derece = sabit_aci(kod) if sablon in ("L", "U") else 0
            ham = sablon_parcalari(sablon, uzun, kisa, kat)
            parcalar = []
            for p in ham:
                parcalar.append({
                    "d_poligon": kapali(yerel_to_lonlat(p["dis"], lat0, lon0, derece)),
                    "delik": kapali(yerel_to_lonlat(p["delik"], lat0, lon0, derece)) if p["delik"] else None,
                    "yukseklik_m": p["yukseklik_m"], "cam": p["cam"],
                })
            kaynak = "temsilî (tür şablonu)"

        if len(parcalar) == 1:
            geometry = {"type": "Polygon", "coordinates": [parcalar[0]["d_poligon"]] + ([parcalar[0]["delik"]] if parcalar[0]["delik"] else [])}
        else:
            geometry = {"type": "MultiPolygon", "coordinates": [[p["d_poligon"]] for p in parcalar]}

        features.append({
            "type": "Feature",
            "properties": {
                "kod": kod, "ad": b["ad"], "kaynak": kaynak, "sablon": sablon,
                "kat": kat, "yukseklik_m": max(p["yukseklik_m"] for p in parcalar),
                "parcalar": parcalar,
            },
            "geometry": geometry,
        })
        ozet.append((kod, sablon, kaynak))

    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{'Kod':6}{'Şablon':12}Kaynak")
    print("-" * 50)
    for kod, sablon, kaynak in ozet:
        print(f"{kod:6}{sablon:12}{kaynak}")
    print(f"\nToplam {len(ozet)} bina. Yazıldı: {OUT}")


if __name__ == "__main__":
    main()
