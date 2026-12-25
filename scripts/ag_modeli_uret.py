"""Sentetik kampüs ağı cihaz ve bağlantı modelini üretir.

Girdi : data/topoloji.csv  (scripts/topoloji_uret.py çıktısı)
Çıktı : data/devices.csv, data/links.csv

Bu dosyadaki bütün cihazlar, adresler ve bağlantılar SENTETİKTİR.
Fırat Üniversitesi'nin gerçek ağ altyapısını temsil etmez.
Üretim kuralları ve tasarım parametreleri backend/app/alan/ag_uretici.py'dedir; bu betik yalnız dosya okur ve yazar.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Araç betiği: depo kökünü yola ekler ki üretici backend'deki tek kaynaktan alınsın
sys.path.insert(0, str(ROOT))
from backend.app.alan.ag_uretici import ag_uret  # noqa: E402  (üretim kuralları; tek kaynak)

# Çekirdek yerleşimi. "A": mevcut durum, iki çekirdek BIDB'de. "B": alternatif, CS02 başka binada (sentetik varsayım).
CORE2_SITE = {"A": "BIDB", "B": "KUT"}


def read_buildings():
    with open(ROOT / "data" / "topoloji.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("kat", "kullanici", "ap", "sw", "birincil_m", "yedek_m"):
            r[k] = int(r[k])
    return rows


def build(variant="A"):
    """variant: "A" mevcut tasarım, "B" CS02 farklı binada (fiziksel yedeklilik alternatifi)."""
    return ag_uret(read_buildings(), cs2_site=CORE2_SITE[variant])


def write(devices, links, folder=ROOT / "data"):
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in (("devices.csv", devices), ("links.csv", links)):
        with open(folder / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)


if __name__ == "__main__":
    d, l = build("A")
    write(d, l)
    print(f"Senaryo A (mevcut): devices.csv {len(d)} cihaz, links.csv {len(l)} bağlantı")
    d, l = build("B")
    write(d, l, ROOT / "data" / "senaryo_b")
    print(f"Senaryo B (CS02 {CORE2_SITE['B']} binasında, sentetik): {len(d)} cihaz, {len(l)} bağlantı -> data/senaryo_b/")
