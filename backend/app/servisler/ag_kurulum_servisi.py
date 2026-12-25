"""Ağ kurulum servisi: haritadan kurulan kampüsün kapsamdaki binalarına K1–K9 ile sentetik ağ kurar (ADR-039).

  python -m backend.app.servisler.ag_kurulum_servisi --kampus firat-osm [--disa <boş klasör>]   (yalnız özet; yazmaz)
  python -m backend.app.servisler.ag_kurulum_servisi --kampus firat-osm --yaz                   (tek işlemde yazar)
--disa: bellekteki sonucu CSV olarak yazar; doğrulayıcı (scripts/topoloji_dogrula.py --genel) onunla çalıştırılır.
Üretim alan/ag_kurulumu.py'dedir. Yazma TopolojiServisi'nden geçer: koruma, kurallar, TEK işlem.
"""
import argparse
import csv
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Any

from backend.app.alan.ag_kapsami import kapsamda_mi
from backend.app.alan.ag_kurulumu import kurulum_degisiklikleri
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.graf import uplinks
from backend.app.alan.hatalar import AlanHatasi
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, denetle
from backend.app.depo.aktarim_eslemesi import CAT6A_POE, KUCUK_SWITCH, kablo_kaydi, katalog_kaydi
from backend.app.servisler.topoloji_servisi import TopolojiServisi, YazmaSonucu

ORNEK_KAMPUS = "firat"      # veri merkezinin elle değerleri (6 AP, 60 kablolu uç, 2 sunucu switch'i) buradan alınır


def _degisiklikler(servis: TopolojiServisi, ag: AgModeli):
    return kurulum_degisiklikleri(ag, servis.onbellek.getir(ORNEK_KAMPUS).ag.elle_degerler)


def planla(servis: TopolojiServisi, kampus_kod: str) -> AgModeli:
    """Yazmadan "sonra" modeli: kampüs + kurulacak ağ + kampüse özel Cat6A kablo türü ve küçük switch modeli."""
    ag = servis.onbellek.getir(kampus_kod).ag
    if all(k["ad"] != CAT6A_POE["ad"] for k in ag.kablolar):
        ag = replace(ag, kablolar=(*ag.kablolar, kablo_kaydi(CAT6A_POE) | {"genel": False}))
    if all(k["model"] != KUCUK_SWITCH["model"] for k in ag.katalog):
        ag = replace(ag, katalog=(*ag.katalog, katalog_kaydi(KUCUK_SWITCH) | {"genel": False}))
    return ag.uygula(_degisiklikler(servis, ag))


def yaz(servis: TopolojiServisi, kampus_kod: str) -> YazmaSonucu:
    """Kablo türünü ve küçük switch modelini (yoksa) ekler, ağı tek işlemde yazar. Önce bellekte plan: hatalı plan hiçbir şey yazmadan durur."""
    servis.koruma.denetle(kampus_kod)
    planla(servis, kampus_kod)
    servis.not_yaz(kampus_kod, lambda depo: depo.kablo_turu_ekle(CAT6A_POE))
    servis.not_yaz(kampus_kod, lambda depo: None if any(k["model"] == KUCUK_SWITCH["model"] for k in depo.katalog())
                   else depo.katalog_ekle(KUCUK_SWITCH))
    servis.onbellek.temizle(kampus_kod)
    return servis.uretileni_isle(kampus_kod, lambda ag: _degisiklikler(servis, ag))


def ozetle(ag: AgModeli) -> dict[str, Any]:
    """Kurulan ağın özeti: tür sayıları, fiber, yedekli binalar, SPOF, 20:1, en uzun 5 bina hattı, uyarı sayıları."""
    bina = {d["device_id"]: d["building_id"] for d in ag.cihazlar}
    _, yedek = uplinks(ag.ctx)
    hatlar = sorted((l for l in ag.baglantilar if l["link_type"] == "BUILDING_UPLINK" and l["fiber_length_m"]),
                    key=lambda l: -int(l["fiber_length_m"]))
    fiber = Counter()
    for l in ag.baglantilar:
        fiber[l["link_type"]] += int(l["fiber_length_m"] or 0)
    return {
        "cihaz": dict(Counter(d["device_type"] for d in ag.cihazlar)), "cihaz_toplam": len(ag.cihazlar),
        "baglanti": dict(Counter(l["link_type"] for l in ag.baglantilar)), "baglanti_toplam": len(ag.baglantilar),
        "kablo": dict(Counter(k["ad"] if (k := ag.kablo_turu(l)) else "yok" for l in ag.baglantilar)),
        "fiber_m": {k: v for k, v in fiber.items() if v}, "fiber_toplam_m": sum(fiber.values()),
        "switch_modeli": dict(Counter(ag.cihaz_modelleri.get(d["device_id"]) or ag.varsayilan_model(d["device_type"])
                                      for d in ag.cihazlar if d["device_type"] == "ACCESS")),
        "dagitim_port": {k: f"{v.kullanilan}/{v.kapasite}" for k, v in ag.port_durumu.items() if k in ag.ctx.dagitimlar},
        "yedekli": sorted(yedek), "ozet": ag.ozet, "asiri_abonelik": ag.asiri_abonelik,
        "en_uzun": [(bina[l["source_device"]], bina[l["target_device"]], l["primary_or_backup"], int(l["fiber_length_m"]))
                    for l in hatlar[:5]],
        "bulgular": dict(Counter(f"{b.seviye.value} {b.kural}" for b in denetle(VARSAYILAN_KURALLAR, ag, ag, []))),
    }


def csv_yaz(ag: AgModeli, klasor: Path) -> None:
    """Modeli data/ biçiminde (yalnız kapsamdaki binalar) boş klasöre yazar."""
    if klasor.exists() and any(klasor.iterdir()):
        raise FileExistsError(f"{klasor} boş değil")
    klasor.mkdir(parents=True, exist_ok=True)
    for ad, satirlar in (("topoloji.csv", [b for b in ag.binalar if kapsamda_mi(b)]), ("devices.csv", ag.cihazlar),
                         ("links.csv", ag.baglantilar)):
        with open(klasor / ad, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
            w.writeheader()
            w.writerows(satirlar)


def _komut_satiri(argv: list[str] | None = None, servis: TopolojiServisi | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.ag_kurulum_servisi")
    p.add_argument("--kampus", required=True)
    p.add_argument("--disa", type=Path, help="sonucu CSV olarak boş klasöre yaz (veritabanına değil)")
    p.add_argument("--yaz", action="store_true", help="özeti göstermekle kalma, veritabanına yaz")
    a = p.parse_args(argv)
    try:
        if servis is None:
            from backend.app.servisler.bina_adlari_servisi import _servis
            servis = _servis()
        plan = planla(servis, a.kampus)
        for ad, deger in ozetle(plan).items():
            print(f"{ad:16} {deger}")
        for b in plan.binalar:
            if kapsamda_mi(b):
                print(f"  {b['kod']:5} {b['bolge']:9} AP {b['ap']:>3}  sw {b['sw']:>2}  birincil {b['birincil']} "
                      f"{b['birincil_m']} m  yedek {b['yedek']} {b['yedek_m']} m")
        if a.disa:
            csv_yaz(plan, a.disa)
        if not a.yaz:
            print("Yalnız özet; veritabanına hiçbir şey yazılmadı.")
            return 0
        yaz(servis, a.kampus)
    except (AlanHatasi, OSError) as h:
        print(f"HATA: {h}\nAğ kurulmadı.", file=sys.stderr)
        return 1
    print("Ağ yazıldı (tek işlem). API çalışıyorsa uvicorn'u yeniden başlatın.")
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
