"""Ad eşleşmesi servisi: örnek kampüsün ağ binası kodlarını, haritadan kurulan kampüsteki adlara bakarak atar
(ADR-038 ek 2). Kurallar alan/ad_eslesmesi.py'dedir. Yazma TopolojiServisi'nden geçer: koruma, kurallar, TEK işlem.

  python -m backend.app.servisler.ad_eslesmesi_servisi --kampus firat-osm [--duzeltmeler adlar.csv]          (yalnız tablo)
  python -m backend.app.servisler.ad_eslesmesi_servisi --kampus firat-osm [--duzeltmeler adlar.csv] --yaz    (uygular)
--duzeltmeler: "kod,ad" sütunlu CSV; yazım düzeltmeleri aynı işlemde yazılır.
"""
import argparse
import csv
import sys
from pathlib import Path

from backend.app.alan.ad_eslesmesi import AdPlani, ad_degisiklikleri, ad_plani
from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.hatalar import AlanHatasi
from backend.app.servisler.topoloji_servisi import TopolojiServisi, YazmaSonucu

ORNEK_KAMPUS = "firat"


def _duzeltilmis(binalar: list[Satir], duzeltmeler: dict[str, str]) -> list[Satir]:
    return [{**b, "ad": duzeltmeler.get(b["kod"], b["ad"])} for b in binalar]


def planla(servis: TopolojiServisi, kampus_kod: str, duzeltmeler: dict[str, str]) -> AdPlani:
    """Yazmadan plan; eşleştirme düzeltilmiş adlarla yapılır. Örnek: planla(s, "firat-osm", {}).sorulacak → {"ECZ": []}"""
    return ad_plani(servis.onbellek.getir(ORNEK_KAMPUS).binalar,
                    _duzeltilmis(servis.onbellek.getir(kampus_kod).binalar, duzeltmeler))


def yaz(servis: TopolojiServisi, kampus_kod: str, duzeltmeler: dict[str, str]) -> YazmaSonucu:
    """Planı ve düzeltmeleri tek işlemde yazar; plan, yazma kilidinin içinde o anki veriden yeniden kurulur."""
    referanslar = servis.onbellek.getir(ORNEK_KAMPUS).binalar

    def uret(ag):
        plan = ad_plani(referanslar, _duzeltilmis(ag.binalar, duzeltmeler))
        return [("bina", d) for d in ad_degisiklikleri(referanslar, ag.binalar, plan.eslesen, duzeltmeler)]
    return servis.uretileni_isle(kampus_kod, uret)


def _komut_satiri(argv: list[str] | None = None, servis: TopolojiServisi | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.ad_eslesmesi_servisi")
    p.add_argument("--kampus", required=True)
    p.add_argument("--duzeltmeler", type=Path)
    p.add_argument("--yaz", action="store_true", help="tabloyu göstermekle kalma, veritabanına yaz")
    a = p.parse_args(argv)
    try:
        if servis is None:
            from backend.app.servisler.bina_adlari_servisi import _servis
            servis = _servis()
        duzeltmeler = {}
        if a.duzeltmeler:
            with a.duzeltmeler.open(encoding="utf-8", newline="") as f:
                duzeltmeler = {s["kod"]: s["ad"] for s in csv.DictReader(f)}
        plan = planla(servis, a.kampus, duzeltmeler)
        ad = {b["kod"]: b["ad"] for b in servis.onbellek.getir(a.kampus).binalar}
        for e in plan.eslesen:
            print(f"{e.kod:5} ← {e.bina} | {ad[e.bina]} | {e.guven} | {e.gerekce}")
        for kod, adaylar in plan.sorulacak.items():
            print(f"{kod:5} SORULACAK | yakın adlar: {', '.join(f'{k} {ad[k]}' for k in adaylar) or 'yok'}")
        if not a.yaz:
            print("Yalnız tablo; hiçbir şey yazılmadı.")
            return 0
        s = yaz(servis, a.kampus, duzeltmeler)
    except (AlanHatasi, OSError, KeyError, ValueError) as h:
        print(f"HATA: {h}\nHiçbir şey değişmedi.", file=sys.stderr)
        return 1
    print(f"Yazıldı: {len(plan.eslesen)} kod, {len(duzeltmeler)} ad düzeltmesi; yeni uyarı: {len(s.uyarilar)}. "
          "API çalışıyorsa uvicorn'u yeniden başlatın.")
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
