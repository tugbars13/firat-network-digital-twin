"""Zemin aktarım servisi: VAR OLAN bir kampüse OpenStreetMap zeminini (yol, yeşil alan, orman, saha, otopark, su)
ekler (3B Seviye 2, 14 Aralık).

İş akışı: kutu (kampüs sınırından, yoksa bina konumlarından; + pay) → Overpass yanıtı (kayıtlı dosyadan ya da ağdan)
→ alan/osm_zemin.py ile dönüştür → kampus.ek["zemin"]'e yaz (TEK İŞLEM).

Neden kampus.ek (JSONB) ve yeni bir tablo/sütun değil? Zemin yalnız görüntüdür: hiçbir sorgu ya da kural onu okumaz,
yalnız bütünüyle 3B sahneye gider. Göç gerektirmez (Tuğba'nın kararı, 14 Aralık). Boyut ölçüldü: Fırat sınırı + 200 m
için ~207 KB (1 MB'ın altında kalması koşuldu). Bedeli: kampus satırı büyür; kampüs listesi bu satırı okur ama
SqlDeposu yalnız ihtiyaç duyulan sütunları işler, 3B dışında zemin hiçbir yanıta girmez.

Kampüsün binalarına, ağına, sürümüne DOKUNMAZ (zemin ağ değişikliği değildir; surum artmaz). 'firat' reddedilir:
asıl örnek kampüsün verisi değişmez (ADR-031 ruhu; 3B kuralı 14 Aralık). Kaldırmak için --kaldir.

Komut satırı (depo kökünden):
  python -m backend.app.servisler.zemin_aktarim_servisi --kampus firat-osm (--dosya zemin.json | --kaydet zemin.json)
      [--pay 200]
  python -m backend.app.servisler.zemin_aktarim_servisi --kampus firat-osm --kaldir
"""
import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.alan.osm_zemin import (VARSAYILAN_PAY_M, Kutu, OsmZeminHatasi, kutu_genislet, zemin_donustur,
                                        zemin_sorgusu)
from backend.app.depo.sql_modelleri import Bina, Kampus

KORUNAN = frozenset({"firat"})


class ZeminHatasi(RuntimeError):
    """Kampüs yok, korunuyor ya da zemin kutusu çıkarılamıyor. Veritabanında hiçbir şey değişmez."""


@dataclass
class ZeminOzeti:
    kampus: str
    kutu: Kutu
    sayilar: dict[str, int]
    boyut_kb: float
    osm_tarihi: str


def _kampus(oturum: Session, kod: str) -> Kampus:
    if kod in KORUNAN:
        raise ZeminHatasi(f"'{kod}' korunan örnek kampüs; verisi değişmez (zemini eklenmez)")
    k = oturum.scalar(select(Kampus).where(Kampus.kod == kod))
    if k is None:
        raise ZeminHatasi(f"'{kod}' kampüsü yok")
    return k


def kampus_kutusu(oturum: Session, kod: str, pay_m: float = VARSAYILAN_PAY_M) -> Kutu:
    """Kampüsün zemin kutusu: sınırı varsa sınırın noktaları, yoksa binaların konumları; her yönde pay_m."""
    k = _kampus(oturum, kod)
    noktalar: list[tuple[float, float]] = []
    if k.sinir:
        g = k.sinir
        poligonlar = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        noktalar = [(p[0], p[1]) for poli in poligonlar for p in poli[0]]
    if not noktalar:
        noktalar = [(b.boylam, b.enlem) for b in oturum.scalars(select(Bina).where(Bina.kampus_id == k.id))]
    try:
        return kutu_genislet(noktalar, pay_m)
    except OsmZeminHatasi as h:
        raise ZeminHatasi(str(h)) from None


def zemin_yaz(oturum: Session, kod: str, yanit: dict[str, Any], kutu: Kutu) -> ZeminOzeti:
    """Overpass yanıtını dönüştürüp kampus.ek["zemin"]'e yazar (commit ile). Örnek: zemin_yaz(o, "firat-osm", yanit,
    kutu).sayilar → {"yol": 643, ...}"""
    k = _kampus(oturum, kod)
    try:
        z = zemin_donustur(yanit, kutu)
    except OsmZeminHatasi as h:
        raise ZeminHatasi(str(h)) from None
    geo = z.geojson()
    ek = dict(k.ek or {})                  # yeni sözlük: JSONB değişikliği SQLAlchemy'ye görünsün
    ek["zemin"] = geo
    k.ek = ek
    oturum.commit()
    boyut = len(json.dumps(geo, ensure_ascii=False, separators=(",", ":")).encode()) / 1024
    return ZeminOzeti(kod, kutu, z.sayilar, round(boyut, 1), z.osm_tarihi)


def zemin_kaldir(oturum: Session, kod: str) -> bool:
    """kampus.ek["zemin"]'i siler (commit ile). Zemin yoksa False."""
    k = _kampus(oturum, kod)
    ek = dict(k.ek or {})
    if ek.pop("zemin", None) is None:
        return False
    k.ek = ek or None
    oturum.commit()
    return True


def _komut_satiri(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.zemin_aktarim_servisi",
                                description="Var olan bir kampüse OpenStreetMap zeminini ekler (yalnız 3B görüntü; ODbL).")
    p.add_argument("--kampus", required=True, help="kampüs kodu, ör. firat-osm ('firat' reddedilir)")
    p.add_argument("--dosya", type=Path, help="kayıtlı Overpass yanıtı (ağa çıkmaz)")
    p.add_argument("--kaydet", type=Path, help="Overpass'tan çek ve yanıtı bu dosyaya da yaz")
    p.add_argument("--pay", type=float, default=VARSAYILAN_PAY_M, help=f"sınırın ötesinde pay, m (varsayılan "
                                                                       f"{VARSAYILAN_PAY_M:g})")
    p.add_argument("--kaldir", action="store_true", help="kampüsün zeminini sil")
    a = p.parse_args(argv)
    if a.kaldir and (a.dosya or a.kaydet):
        p.error("--kaldir ile --dosya/--kaydet birlikte verilmez")
    if not a.kaldir and a.dosya and a.kaydet:
        p.error("--dosya ile --kaydet birlikte verilmez")
    if a.pay < 0:
        p.error("--pay negatif olamaz")

    from backend.app.altyapi.overpass_istemcisi import OverpassHatasi, overpass_iste
    from backend.app.altyapi.veritabani import motor
    with Session(motor()) as oturum:
        try:
            if a.kaldir:
                print("Zemin silindi." if zemin_kaldir(oturum, a.kampus) else "Bu kampüsün zemini yoktu.")
                return 0
            kutu = kampus_kutusu(oturum, a.kampus, a.pay)
            if a.dosya:
                yanit = json.loads(a.dosya.read_text(encoding="utf-8"))
            else:
                yanit = overpass_iste(zemin_sorgusu(kutu))
                if a.kaydet:
                    a.kaydet.write_text(json.dumps(yanit, ensure_ascii=False), encoding="utf-8")
            o = zemin_yaz(oturum, a.kampus, yanit, kutu)
        except (ZeminHatasi, OverpassHatasi, OSError, ValueError) as h:
            print(f"HATA: {h}\nVeritabanında hiçbir şey değişmedi.", file=sys.stderr)
            return 1
    print(f"'{o.kampus}' zemini yazıldı (OSM veri tarihi {o.osm_tarihi}): {o.sayilar}; {o.boyut_kb} KB. "
          "© OpenStreetMap katkıcıları (ODbL). API çalışıyorsa uvicorn'u yeniden başlatın (önbellek).")
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
