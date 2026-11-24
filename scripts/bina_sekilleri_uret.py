"""Bina şekilleri — OSM eşleştirme (1. aşama).

OpenStreetMap'in ana API'sinden (Overpass değil; o bu ağda engelli)
kampüs bölgesindeki bina poligonlarını bir kerelik indirir, önbelleğe
alır ve data/topoloji.csv'deki 20 binamızla en yakın OSM binasını
eşleştirir. Sonucu bir tablo olarak yazdırır ve ileride kullanılmak
üzere data/_osm_eslesme.json dosyasına kaydeder.

Bu script'in çıktısı kesin değildir: büyük mesafeli eşleşmeler
muhtemelen hatalıdır ve 2. aşamada elle ölçüme (data/bina_olculeri.csv)
devredilir. Sahadaki binaları değiştirmez, hiçbir CSV'yi güncellemez.

Çalıştırma:
    python3 scripts/bina_sekilleri_uret.py
"""
import csv
import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "_osm_ham_cache.xml"
OUT = ROOT / "data" / "_osm_eslesme.json"

# Her iki yerleşkeyi de kapsayan, biraz paylı kutu (data/topoloji.csv sınırları + ~130 m pay)
BBOX = (39.1870, 38.6715, 39.2065, 38.6865)  # minlon, minlat, maxlon, maxlat


def indir():
    if CACHE.exists():
        print(f"Önbellek kullanılıyor: {CACHE}")
        return CACHE.read_text(encoding="utf-8")
    url = f"https://www.openstreetmap.org/api/0.6/map?bbox={','.join(map(str, BBOX))}"
    print(f"OSM'den indiriliyor: {url}")
    # urllib yerine curl: bu ortamda Python'un SSL sertifika zinciri eksik, curl sistem zincirini kullanıyor
    r = subprocess.run(["curl", "-s", "-m", "30", "-A", "firat-kampus-dijital-ikizi/0.1 (egitim projesi)", url],
                        capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0 or not r.stdout.strip().startswith("<?xml"):
        raise RuntimeError(f"OSM indirme başarısız (curl çıkış kodu {r.returncode}): {r.stdout[:200]}")
    xml_metin = r.stdout
    CACHE.write_text(xml_metin, encoding="utf-8")
    print(f"İndirilen veri önbelleğe kaydedildi: {CACHE}")
    return xml_metin


def mesafe_m(la1, lo1, la2, lo2):
    """Kuş uçuşu mesafe (m). K9'daki %30 güzergah payı burada YOK; bu salt eşleştirme mesafesi."""
    R = 6371000
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def osm_binalarini_cikar(xml_metin):
    root = ET.fromstring(xml_metin)
    node_konum = {}
    for n in root.iter("node"):
        node_konum[n.get("id")] = (float(n.get("lat")), float(n.get("lon")))

    binalar = []
    for w in root.iter("way"):
        etiketler = {t.get("k"): t.get("v") for t in w.findall("tag")}
        if "building" not in etiketler:
            continue
        refs = [nd.get("ref") for nd in w.findall("nd")]
        pts = [node_konum[r] for r in refs if r in node_konum]
        if len(pts) < 3:
            continue
        # Kapalı poligon: son nokta ilkiyle aynıysa tekrarı at
        if pts[0] == pts[-1]:
            pts = pts[:-1]
        lat_c = sum(p[0] for p in pts) / len(pts)
        lon_c = sum(p[1] for p in pts) / len(pts)
        binalar.append({
            "osm_id": w.get("id"),
            "ad": etiketler.get("name") or etiketler.get("name:tr") or "(adsız)",
            "building_tag": etiketler.get("building"),
            "centroid": (lat_c, lon_c),
            "poligon": pts,  # [(lat, lon), ...]
        })
    return binalar


def eslestir(bizim_binalar, osm_binalar):
    sonuc = []
    for b in bizim_binalar:
        la, lo = float(b["enlem"]), float(b["boylam"])
        en_yakin, en_kisa = None, math.inf
        for ob in osm_binalar:
            d = mesafe_m(la, lo, *ob["centroid"])
            if d < en_kisa:
                en_kisa, en_yakin = d, ob
        sonuc.append({"kod": b["kod"], "ad": b["ad"], "osm": en_yakin, "mesafe_m": round(en_kisa, 1)})
    return sonuc


def main():
    xml_metin = indir()
    osm_binalar = osm_binalarini_cikar(xml_metin)
    print(f"OSM'de building=* etiketli {len(osm_binalar)} poligon bulundu (kampüs kutusu içinde).\n")

    with open(ROOT / "data" / "topoloji.csv", encoding="utf-8") as f:
        bizim_binalar = list(csv.DictReader(f))

    sonuc = eslestir(bizim_binalar, osm_binalar)

    print(f"{'Kod':6} {'OSM adı':30} {'OSM id':12} {'Mesafe (m)':10} Durum")
    print("-" * 80)
    for s in sonuc:
        ob = s["osm"]
        durum = "OK (yakın)" if s["mesafe_m"] <= 25 else ("ŞÜPHELİ" if s["mesafe_m"] <= 60 else "EŞLEŞME YOK — elle ölçülmeli")
        print(f"{s['kod']:6} {ob['ad']:30} {ob['osm_id']:12} {s['mesafe_m']:<10} {durum}")

    kaydedilecek = [
        {"kod": s["kod"], "osm_id": s["osm"]["osm_id"], "osm_ad": s["osm"]["ad"],
         "mesafe_m": s["mesafe_m"], "poligon": s["osm"]["poligon"]}
        for s in sonuc
    ]
    OUT.write_text(json.dumps(kaydedilecek, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nEşleşmeler kaydedildi: {OUT} (onaydan sonra data/bina_sekilleri.geojson üretiminde kullanılacak)")


if __name__ == "__main__":
    main()
