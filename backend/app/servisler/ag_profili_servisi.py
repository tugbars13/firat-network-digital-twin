"""Ağ kapsamı servisi: adlı binaların kapsamını ve sentetik kullanıcı sayısını adlar DOSYASINA yazar (ADR-044).

  python -m backend.app.servisler.ag_profili_servisi --kampus firat-osm --dosya data/firat_bina_adlari.csv \\
      --hesapla MUH --kritik MUH,B106 [--yaz]
Veritabanına hiç yazmaz: kampüsten yalnız bina şekillerini (taban alanı) okur. Dosyayı kampüse bina_adlari_servisi uygular.
Neden dosya? Kampüs --yeniden kurulunca veritabanındaki kararlar silinir; dosya depodadır ve kurulum sırasının girdisidir.
Kurallar alan/ag_profili.py'dedir. --hesapla: kodu olan (B… olmayan) binada da kullanıcı sayısını yeniden hesapla.
"""
import argparse
import sys
from pathlib import Path

from backend.app.alan.ag_profili import kullanici_tahmini, profil_bul
from backend.app.alan.bina_adlari import SISTEM_KODU, BinaAdlariHatasi, dosya_satiri, satirlari_dogrula
from backend.app.alan.depo_arayuzu import KampusBulunamadi, Satir
from backend.app.alan.harita_kaynakli_kampus import AD_VARSAYILAN, alan_m2
from backend.app.alan.overture_kampus import geojson_parcalari
from backend.app.servisler.bina_adlari_servisi import _servis, dosyadan_oku, satirlari_yaz


def kapsami_doldur(satirlar: list[Satir], binalar: list[Satir], sekiller: dict, hesapla: set[str] = frozenset(),
                   kritik: set[str] = frozenset()) -> tuple[list[Satir], list[Satir]]:
    """(yeni dosya satırları, profili bulunamayan "?" satırlar).

    Sistem kodlu (B174) binada kapsam ve kullanıcı profilden gelir. Kodu olan ağ binası (VET) örnek kampüsün değerini
    korur; yalnız `hesapla`dakinin kullanıcısı alandan bulunur. Adı açık veriden gelen (Acil Servis) ve bağlanması gereken
    bina dosyada yoksa eklenir, yoksa kapsamı kaybolurdu."""
    ozellik = {f["properties"]["kod"]: f for f in sekiller["features"]}
    kimlikten = {f["properties"].get("overture"): f for f in sekiller["features"]}
    yeni, belirsiz = [dict(s) for s in satirlar], []
    var = {s["overture_kimlik"] for s in satirlar}
    for b in binalar:
        o = ozellik.get(b["kod"], {}).get("properties", {})
        if o.get("overture") in var or b.get("ad_kaynagi") in (None, "", AD_VARSAYILAN) or b["ad_kaynagi"].startswith("elle"):
            continue
        if (p := profil_bul(b["ad"])) and p.bagli:
            yeni.append(dosya_satiri(b, o))
    if bilinmeyen := (set(hesapla) | set(kritik)) - {s["kod"] for s in yeni}:
        raise BinaAdlariHatasi(f"dosyada olmayan kod: {', '.join(sorted(bilinmeyen))}")
    for s in yeni:
        if s["kod"] in kritik:
            s["kritik"] = "True"
        sistem = bool(SISTEM_KODU.match(s["kod"]))
        if not sistem and s["kod"] not in hesapla:
            continue
        profil = profil_bul(s["ad"])
        if profil is None:
            belirsiz.append(s)
            continue
        if sistem:
            s["ag_kapsaminda"] = str(profil.bagli)
        if (sekil := kimlikten.get(s["overture_kimlik"])) is None:
            raise BinaAdlariHatasi(f"{s['kod']} – {s['ad']}: şekli bulunamadı, alanı hesaplanamıyor")
        s["kullanici"] = str(kullanici_tahmini(profil, alan_m2(geojson_parcalari(sekil["geometry"])), int(s["kat"])))
    yeni.sort(key=lambda s: s["kod"])
    satirlari_dogrula(yeni)
    return yeni, belirsiz


def _komut_satiri(argv: list[str] | None = None, servis=None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.ag_profili_servisi")
    p.add_argument("--kampus", required=True)
    p.add_argument("--dosya", required=True, type=Path)
    for ad in ("--hesapla", "--kritik"):
        p.add_argument(ad, default="", help="virgülle bina kodları")
    p.add_argument("--yaz", action="store_true", help="tabloyu göstermekle kalma, DOSYAYI güncelle (veritabanını değil)")
    a = p.parse_args(argv)
    try:
        m = (servis or _servis()).onbellek.getir(a.kampus)
        eski = dosyadan_oku(a.dosya)
        yeni, belirsiz = kapsami_doldur(eski, m.binalar, m.bina_sekilleri or {"features": []},
                                        *({k for k in x.split(",") if k} for x in (a.hesapla, a.kritik)))
        for s in yeni:
            profil = profil_bul(s["ad"])
            print(f"{s['kod']:5} {s['ad'][:44]:44} {profil.ad if profil else '?':26} kapsam {s['ag_kapsaminda']:5} "
                  f"kullanıcı {s['kullanici']:>5}{'  kritik' if s['kritik'] == 'True' else ''}")
        for s in belirsiz:
            print(f"BELİRSİZ, karar verilmeli: {s['kod']} – {s['ad']}", file=sys.stderr)
        if a.yaz:
            satirlari_yaz(yeni, a.dosya, m.bina_sekilleri)
        print(f"{sum(s != e for s, e in zip(yeni, eski)) if len(yeni) == len(eski) else 'yeni satırla'} değişiklik; "
              + ("dosya yazıldı." if a.yaz else "yalnız tablo, hiçbir şey yazılmadı."))
    except (BinaAdlariHatasi, KampusBulunamadi, OSError) as h:
        print(f"HATA: {h}\nHiçbir şey değişmedi.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
