"""Güzergâh servisi: binalar arası hatlara zemindeki yol ağından güzergâh ve uzunluk verir (ADR-040).

  python -m backend.app.servisler.guzergah_servisi --kampus firat-osm [--disa <boş klasör>]   (yalnız tablo; yazmaz)
  python -m backend.app.servisler.guzergah_servisi --kampus firat-osm --yaz                   (tek işlemde yazar)
Ağ ya da bina konumu değişince yeniden çalıştırılır; tekrarı zararsızdır. Hesap alan/guzergah.py'dedir; yazma
TopolojiServisi'nden geçer (koruma, kurallar, TEK işlem).
"""
import argparse
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.guzergah import GUZERGAH_SUTUNU, guzergah_degisiklikleri, guzergah_disi_m, noktalar
from backend.app.alan.harita_kaynakli_kampus import Parca
from backend.app.alan.hatalar import AlanHatasi, GecersizIstek
from backend.app.alan.kurallar import OrtakGuzergah
from backend.app.alan.overture_kampus import geojson_parcalari
from backend.app.servisler.ag_kurulum_servisi import csv_yaz
from backend.app.servisler.topoloji_servisi import TopolojiServisi, YazmaSonucu


def _harita(servis: TopolojiServisi, kampus_kod: str) -> tuple[dict[str, Any], list[Parca]]:
    """(zemin, kampüs sınırının parçaları). Sınır yoksa boş liste: ceza uygulanmaz."""
    depo = servis.onbellek.getir(kampus_kod).depo
    zemin, sinir = depo.zemin(), depo.sinir()
    if not zemin:
        raise GecersizIstek(f"'{kampus_kod}' kampüsünde zemin (yol) verisi yok; önce zemin_aktarim_servisi")
    return zemin, geojson_parcalari(sinir["geometry"]) if sinir else []


def planla(servis: TopolojiServisi, kampus_kod: str) -> tuple[AgModeli, AgModeli]:
    """Yazmadan (önce, sonra) modelleri."""
    ag = servis.onbellek.getir(kampus_kod).ag
    once = replace(ag, baglantilar=[{**l, GUZERGAH_SUTUNU: l.get(GUZERGAH_SUTUNU, "")} for l in ag.baglantilar])
    zemin, sinir = _harita(servis, kampus_kod)
    return once, once.uygula(guzergah_degisiklikleri(once, zemin, once.kural_ayari.guzergah_katsayisi, sinir))


def yaz(servis: TopolojiServisi, kampus_kod: str) -> YazmaSonucu:
    """Önce "route" sütunu kampüsün başlıklarına eklenir (yoksa saklanan değer geri okunmazdı), sonra tek işlem."""
    servis.koruma.denetle(kampus_kod)
    zemin, sinir = _harita(servis, kampus_kod)
    servis.not_yaz(kampus_kod, lambda depo: depo.baglanti_sutunu_ekle(GUZERGAH_SUTUNU))
    servis.onbellek.temizle(kampus_kod)
    return servis.uretileni_isle(
        kampus_kod, lambda ag: guzergah_degisiklikleri(ag, zemin, ag.kural_ayari.guzergah_katsayisi, sinir))


def tablo(once: AgModeli, sonra: AgModeli, sinir: list[Parca]) -> list[str]:
    """Hat başına eski → yeni uzunluk; sonra toplam ve yolu ortak olan birincil/yedek çiftleri."""
    bina = {d["device_id"]: d["building_id"] for d in sonra.cihazlar}
    satirlar, eski_t, yeni_t, yok, dis_t, dis_hat = [], 0, 0, 0, 0, 0
    for e, y in zip(once.baglantilar, sonra.baglantilar):
        a, b = bina[y["source_device"]], bina[y["target_device"]]
        if a == b:
            continue
        eski, yeni = int(e["fiber_length_m"] or 0), int(y["fiber_length_m"])
        eski_t, yeni_t, yok = eski_t + eski, yeni_t + yeni, yok + (not y[GUZERGAH_SUTUNU])
        dis = guzergah_disi_m(noktalar(y[GUZERGAH_SUTUNU]), sinir)
        dis_t, dis_hat = dis_t + dis, dis_hat + (dis > 0)
        satirlar.append(f"{y['link_id']} {a:>5} → {b:<5} {y['link_type']:<15} {y['primary_or_backup']:<7} "
                        f"{eski:>5} → {yeni:>5} m  {'güzergâh' if y[GUZERGAH_SUTUNU] else 'GÜZERGÂH YOK (düz çizgi)'}"
                        + (f"  ! {dis} m kampüs dışında" if dis else ""))
    satirlar.append(f"{len(satirlar)} hat, {yok} güzergâhsız; toplam {eski_t} → {yeni_t} m; "
                    f"kampüs dışından geçen {dis_hat} hat, {dis_t} m")
    return satirlar + [b.mesaj for b in OrtakGuzergah().denetle(sonra, sonra, [])]


def _komut_satiri(argv: list[str] | None = None, servis: TopolojiServisi | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.guzergah_servisi")
    p.add_argument("--kampus", required=True)
    p.add_argument("--disa", type=Path, help="sonucu CSV olarak boş klasöre yaz (veritabanına değil)")
    p.add_argument("--yaz", action="store_true", help="tabloyu göstermekle kalma, veritabanına yaz")
    a = p.parse_args(argv)
    try:
        if servis is None:
            from backend.app.servisler.bina_adlari_servisi import _servis
            servis = _servis()
        once, sonra = planla(servis, a.kampus)
        print(*tablo(once, sonra, _harita(servis, a.kampus)[1]), sep="\n")
        if a.disa:
            csv_yaz(sonra, a.disa)
        if not a.yaz:
            print("Yalnız tablo; veritabanına hiçbir şey yazılmadı.")
            return 0
        yaz(servis, a.kampus)
    except (AlanHatasi, OSError) as h:
        print(f"HATA: {h}\nGüzergâh yazılmadı.", file=sys.stderr)
        return 1
    print("Güzergâhlar yazıldı (tek işlem). API çalışıyorsa uvicorn'u yeniden başlatın.")
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
