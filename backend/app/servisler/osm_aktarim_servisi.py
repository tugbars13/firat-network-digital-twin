"""OSM aktarım servisi: bir üniversitenin kampüsünü OpenStreetMap'ten YENİ bir kampüs olarak kaydeder (ADR-034, 13 Aralık).

İş akışı (servis katmanının işi: al → dönüştür → doğrula → yaz):
  1. Al        : Overpass'tan (altyapi/overpass_istemcisi.py) ya da daha önce kaydedilmiş yanıt dosyasından
  2. Dönüştür  : alan/osm_kampus.py → kampüs sınırı, bina kayıtları (B01 …), bina şekilleri
  3. Doğrula   : kampüs kodu biçimi; bina türleri sabit listede (alan/bina_turu.py); kod benzersizliği
  4. Yaz       : kampüs (+ sınır) → binalar (+ şekil). TEK İŞLEM: hata olursa hiçbir şey yazılmaz.

Yalnız binalar yazılır; cihaz ve kablo YOK (ağı ağ yöneticisi kurar). Kampüs sentetik işaretlidir: konum ve şekiller
OSM'den (gerçek, kamuya açık, ODbL), ağ ve kullanıcı sayıları sentetik/boş.

Neden mevcut aktarim_servisi (CSV içe aktarma) kullanılmadı? O, tam bir veri merkezi binası ve cihazlara göre
tutarlılık ister; OSM'den gelen kampüste ikisi de yoktur. Neden API'den tek tek bina eklenmedi? 55 bina = 55 ayrı
yazma ve 55 sürüm; yarıda kalırsa yarım kampüs. Ayrıntı: docs/mimari_kararlar.md ADR-034.

Tekrar çalıştırma: kampüs zaten varsa reddedilir (KampusZatenVar); yeniden=True ise eski kampüs aynı işlemde silinip
baştan yazılır (aktarim_servisi ile aynı kural). Neden asıl 'firat' burada korunmuyor? Bu bir komut satırı aracıdır;
--yeniden açıkça verilmeden hiçbir kampüsün üstüne yazmaz. Yine de ADR-031'deki korunan kampüse karşı ek bir
güvenlik olarak 'firat' kodu reddedilir (Fırat'ın yerine geçmesi ayrı, onaylı bir adımdır).

Komut satırı (depo kökünden; önce: docker compose up -d && alembic upgrade head):
  python -m backend.app.servisler.osm_aktarim_servisi --kampus firat-osm \\
      --ad "Fırat Üniversitesi (OSM'den içe aktarıldı, sentetik ağ)" --osm-sinir way/438269427 \\
      [--dosya yanit.json | --kaydet yanit.json] [--varsayilan-kat 2] [--yeniden]
"""
import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.exc import DataError, IntegrityError
from sqlmodel import Session

from backend.app.alan.bina_turu import bina_turu_bul
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.osm_kampus import (OSM_KAYNAGI, VARSAYILAN_KAT, OsmKampusHatasi, OsmKimligi, OsmKampusu,
                                         osm_kampusu_donustur, osm_kimligi_coz, overpass_sorgusu)
from backend.app.depo.aktarim_eslemesi import VARSAYILAN_BASLIKLAR, AktarimHatasi
from backend.app.depo.sql_deposu import tohum_ekle
from backend.app.depo.sql_modelleri import Bina, Kampus

KAMPUS_KODU = re.compile(r"^[a-z0-9-]{2,30}$")      # api/semalar.py: KampusEkle.kod ile aynı kural
BINA_KODU = re.compile(r"^[A-Z0-9]{2,10}$")         # api/semalar.py: BINA_KODU ile aynı kural
REDDEDILEN_KODLAR = {"firat"}                       # asıl örnek kampüs bu araçla değiştirilmez (ADR-031, ADR-034)


class KampusZatenVar(AktarimHatasi):
    """Aynı kodla kampüs zaten var ve yeniden=False."""


@dataclass
class OsmAktarimOzeti:
    """Ne yazıldığının özeti (komut satırında ve testlerde)."""
    kampus: str
    sinir: str
    osm_tarihi: str
    bina: int = 0
    varsayilan_katli: int = 0
    atlanan_uye: int = 0
    turler: dict[str, int] = field(default_factory=dict)


def osm_yaniti_al(sinir: OsmKimligi, dosya: Path | None = None, kaydet: Path | None = None) -> dict[str, Any]:
    """Overpass yanıtı: dosya verilirse oradan (ağa çıkmadan, tekrarlanabilir), yoksa Overpass'tan.
    kaydet verilirse indirilen yanıt o dosyaya yazılır (sonraki içe aktarmalar --dosya ile yapılabilsin)."""
    if dosya is not None:
        return json.loads(Path(dosya).read_text(encoding="utf-8"))
    from backend.app.altyapi.overpass_istemcisi import overpass_iste   # yalnız ağa çıkılacaksa gerekir
    yanit = overpass_iste(overpass_sorgusu(sinir))
    if kaydet is not None:
        Path(kaydet).write_text(json.dumps(yanit, ensure_ascii=False), encoding="utf-8")
    return yanit


def _dogrula(kod: str, kampus: OsmKampusu) -> None:
    """Yazmadan önce: kod biçimleri ve türler. Veritabanı kısıtları son savunma hattıdır."""
    if not KAMPUS_KODU.match(kod):
        raise AktarimHatasi(f"kampüs kodu '{kod}' geçersiz: küçük harf, rakam ve tire, 2–30 karakter (ör. firat-osm)")
    if kod in REDDEDILEN_KODLAR:
        raise AktarimHatasi(f"'{kod}' asıl örnek kampüstür; OSM aktarımı yeni bir kodla yapılır (ör. {kod}-osm)")
    kodlar = [b["kod"] for b in kampus.binalar]
    if len(set(kodlar)) != len(kodlar):
        raise AktarimHatasi("bina kodları benzersiz değil")
    for b in kampus.binalar:
        if not BINA_KODU.match(b["kod"]):
            raise AktarimHatasi(f"bina kodu '{b['kod']}' geçersiz (büyük harf ve rakam, 2–10 karakter)")
        if bina_turu_bul(b["tur"]) is None:
            raise AktarimHatasi(f"{b['kod']}: bilinmeyen bina türü '{b['tur']}'")


def osm_kampus_aktar(oturum: Session, kod: str, ad: str, yanit: dict[str, Any], sinir: OsmKimligi, *,
                     varsayilan_kat: int = VARSAYILAN_KAT, yeniden: bool = False) -> OsmAktarimOzeti:
    """Overpass yanıtını 'kod' kampüsü olarak yazar; tek işlem, sonda commit.

    Örnek: osm_kampus_aktar(oturum, "firat-osm", "Fırat Üniversitesi (OSM …)", yanit, OsmKimligi("way", 438269427))
           → OsmAktarimOzeti(bina=55, ...)
    Hata: AktarimHatasi (geçersiz kod, OSM yanıtı kampüse çevrilemiyor), KampusZatenVar. İkisinde de hiçbir şey
    yazılmaz."""
    try:
        try:
            kampus = osm_kampusu_donustur(yanit, sinir, varsayilan_kat=varsayilan_kat)
        except OsmKampusHatasi as h:
            raise AktarimHatasi(str(h)) from None
        _dogrula(kod, kampus)
        ozet = _yaz(oturum, kod, ad, kampus, yeniden)
        oturum.commit()
        return ozet
    except (IntegrityError, DataError) as h:
        oturum.rollback()
        raise AktarimHatasi(f"Veritabanı kuralı reddetti: {str(h.orig).splitlines()[0]}") from None
    except BaseException:
        oturum.rollback()
        raise


def _yaz(oturum: Session, kod: str, ad: str, k: OsmKampusu, yeniden: bool) -> OsmAktarimOzeti:
    if oturum.scalar(select(Kampus.id).where(Kampus.kod == kod)) is not None:
        if not yeniden:
            raise KampusZatenVar(f"'{kod}' kampüsü zaten var; değiştirmek için --yeniden kullanın")
        oturum.execute(delete(Kampus).where(Kampus.kod == kod))    # CASCADE: binalar (ve sonradan eklenen ağ)
        oturum.flush()
    tohum_ekle(oturum)      # genel katalog ve kablo türleri: kampüse sonradan cihaz eklenebilsin

    kampus = Kampus(
        kod=kod, ad=ad, sentetik=True, ayarlar=KampusAyarlari().model_dump(),
        aciklama=(f"Binalar ve kampüs sınırı OpenStreetMap'ten içe aktarıldı ({k.kaynak_metni}). Konumlar ve şekiller "
                  f"OSM'dendir; ağ (cihaz, kablo) ve kullanıcı sayıları sentetiktir. OSM'de kat etiketi olmayan "
                  f"binalarda kat tasarım varsayımıdır."),
        sinir=k.sinir, sinir_kaynagi=k.kaynak_metni,
        ek={"csv_basliklari": {a: list(v) for a, v in VARSAYILAN_BASLIKLAR.items()},
            "osm": {"sinir": str(k.sinir_kimligi), "veri_tarihi": k.osm_tarihi, "bina": len(k.binalar)}},
    )
    oturum.add(kampus)
    oturum.flush()
    oturum.add_all([Bina(kampus_id=kampus.id, veri_merkezi_mi=False, sekil=k.sekiller[b["kod"]],
                         sekil_kaynagi=OSM_KAYNAGI, **b) for b in k.binalar])
    oturum.flush()

    ozet = OsmAktarimOzeti(kampus=kod, sinir=str(k.sinir_kimligi), osm_tarihi=k.osm_tarihi, bina=len(k.binalar),
                           varsayilan_katli=k.varsayilan_katli, atlanan_uye=k.atlanan_uye)
    for b in k.binalar:
        ozet.turler[b["tur"]] = ozet.turler.get(b["tur"], 0) + 1
    return ozet


# --- komut satırı --------------------------------------------------------------------------------

def _komut_satiri(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.osm_aktarim_servisi",
                                description="Bir kampüsü OpenStreetMap'ten yeni kampüs olarak içe aktarır "
                                            "(yalnız binalar ve sınır; © OpenStreetMap katkıcıları, ODbL).")
    p.add_argument("--kampus", required=True, help="yeni kampüsün kodu (URL'de), ör. firat-osm")
    p.add_argument("--ad", required=True, help="kampüsün adı")
    p.add_argument("--osm-sinir", required=True, help="OSM'deki kampüs sınırı: way/438269427 ya da relation/…")
    kaynak = p.add_mutually_exclusive_group()
    kaynak.add_argument("--dosya", type=Path, help="Overpass yerine bu kayıtlı yanıtı kullan (ağa çıkmaz)")
    kaynak.add_argument("--kaydet", type=Path, help="Overpass yanıtını bu dosyaya da yaz")
    p.add_argument("--varsayilan-kat", type=int, default=VARSAYILAN_KAT,
                   help=f"OSM'de building:levels yoksa kat (tasarım varsayımı; varsayılan {VARSAYILAN_KAT})")
    p.add_argument("--yeniden", action="store_true", help="kampüs varsa silip baştan yaz (tek işlemde)")
    a = p.parse_args(argv)
    if a.varsayilan_kat < 1:
        p.error("--varsayilan-kat en az 1 olmalı")

    from backend.app.altyapi.overpass_istemcisi import OverpassHatasi
    from backend.app.altyapi.veritabani import motor   # yalnız komut satırında gerekir
    try:
        sinir = osm_kimligi_coz(a.osm_sinir)
        yanit = osm_yaniti_al(sinir, a.dosya, a.kaydet)
    except (OsmKampusHatasi, OverpassHatasi, OSError, ValueError) as h:
        print(f"HATA: {h}\nVeritabanında hiçbir şey değişmedi.", file=sys.stderr)
        return 1
    with Session(motor()) as oturum:
        try:
            o = osm_kampus_aktar(oturum, a.kampus, a.ad, yanit, sinir, varsayilan_kat=a.varsayilan_kat,
                                 yeniden=a.yeniden)
        except AktarimHatasi as h:
            print(f"HATA: {h}\nVeritabanında hiçbir şey değişmedi.", file=sys.stderr)
            return 1
        toplam = oturum.scalar(select(func.count()).select_from(Kampus))
    print(f"'{o.kampus}' içe aktarıldı: OSM {o.sinir} (veri tarihi {o.osm_tarihi}), {o.bina} bina, cihaz/kablo yok.")
    print(f"Türler: {o.turler}. Katı tasarım varsayımı olan bina: {o.varsayilan_katli}. "
          f"Atlanan çok parçalı üye: {o.atlanan_uye}. Veritabanındaki kampüs sayısı: {toplam}.")
    print("Kaynak: © OpenStreetMap katkıcıları (ODbL). API çalışıyorsa uvicorn'u yeniden başlatın (önbellek).")
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
