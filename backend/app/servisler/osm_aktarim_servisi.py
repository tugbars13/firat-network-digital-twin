"""Harita aktarım servisi: bir üniversitenin kampüsünü açık harita verisinden YENİ bir kampüs olarak kaydeder.

İki kaynak (--kaynak):
  osm      : OpenStreetMap, Overpass yanıtı (ADR-034). Binalar ve sınır OSM'den.
  overture : Overture Maps bina + yer GeoJSON'u (ADR-035). Binalar Overture'dan (OSM + Microsoft ML Buildings …), adlar
             binanın kendi adından ya da içine düşen Overture yerinden, sınır OSM'den (Overture'da üniversite sınırı yok).

İş akışı (servis katmanının işi: al → dönüştür → doğrula → yaz):
  1. Al        : kayıtlı dosyalardan (--dosya) ya da ağdan (Overpass: altyapi/overpass_istemcisi.py; Overture:
                 altyapi/overture_istemcisi.py, --indir)
  2. Dönüştür  : alan/osm_kampus.py ya da alan/overture_kampus.py → sınır, bina kayıtları (B01 …), bina şekilleri
  3. Doğrula   : kampüs kodu biçimi; bina türleri sabit listede (alan/bina_turu.py); kod benzersizliği
  4. Yaz       : kampüs (+ sınır) → binalar (+ şekil, şekil kaynağı, ad kaynağı, ağ kapsamı). TEK İŞLEM.

Yalnız binalar yazılır; cihaz ve kablo YOK. Bütün binalar AĞ KAPSAMI DIŞINDA başlar (ADR-035: analiz uyarılarına
girmez; ağ yöneticisi kapsamı Harita'da açar). Kampüs sentetik işaretlidir: konum ve şekiller açık harita verisi
(ODbL), ağ ve kullanıcı sayıları sentetik/boş.

Neden mevcut aktarim_servisi (CSV içe aktarma) kullanılmadı? O, tam bir veri merkezi binası ve cihazlara göre
tutarlılık ister; haritadan gelen kampüste ikisi de yoktur. Ayrıntı: docs/mimari_kararlar.md ADR-034, ADR-035.

Tekrar çalıştırma: kampüs zaten varsa reddedilir (KampusZatenVar); yeniden=True ise eski kampüs aynı işlemde silinip
baştan yazılır. 'firat' kodu reddedilir (ADR-031: asıl örnek kampüs bu araçla değiştirilmez; Fırat'ın Overture'a
geçişi eşleşme tablosu onaylandıktan sonra ayrı, onaylı bir adımdır).

Komut satırı (depo kökünden; önce: docker compose up -d && alembic upgrade head):
  python -m backend.app.servisler.osm_aktarim_servisi --kampus firat-osm --ad "…" --osm-sinir way/438269427 \\
      [--kaynak osm] [--dosya yanit.json | --kaydet yanit.json] [--varsayilan-kat 2] [--yeniden]
  python -m backend.app.servisler.osm_aktarim_servisi --kampus firat-osm --ad "…" --osm-sinir way/438269427 \\
      --kaynak overture --dosya <klasör: binalar.geojson, yerler.geojson> --sinir-dosyasi <Overpass yanıtı> \\
      [--overture-surum 2026-11-18.0] [--en-kucuk-alan 0] [--yeniden]
"""
import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import delete, func, select
from sqlalchemy.exc import DataError, IntegrityError
from sqlmodel import Session

from backend.app.alan.bina_turu import bina_turu_bul
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.osm_kampus import (VARSAYILAN_KAT, OsmKampusHatasi, OsmKimligi, osm_kampusu_donustur,
                                         osm_kimligi_coz, overpass_sorgusu, sinir_cikar, sinir_sorgusu)
from backend.app.alan.overture_kampus import (EN_KUCUK_ALAN_M2, KUCUK_YAPI_SINIRI_M2, OvertureKampusHatasi,
                                              overture_kampusu_donustur)
from backend.app.depo.aktarim_eslemesi import VARSAYILAN_BASLIKLAR, AktarimHatasi
from backend.app.depo.sql_deposu import tohum_ekle
from backend.app.depo.sql_modelleri import Bina, Kampus

KAMPUS_KODU = re.compile(r"^[a-z0-9-]{2,30}$")      # api/semalar.py: KampusEkle.kod ile aynı kural
BINA_KODU = re.compile(r"^[A-Z0-9]{2,10}$")         # api/semalar.py: BINA_KODU ile aynı kural
REDDEDILEN_KODLAR = {"firat"}                       # asıl örnek kampüs bu araçla değiştirilmez (ADR-031, ADR-034)
# Haritadan kurulan kampüsün topoloji başlıkları: varsayılan + ağ kapsamı ve ad kaynağı (ADR-035). Böylece iki alan
# GET /binalar'da, dışa aktarılan CSV'de ve geri içe aktarmada korunur.
HARITA_BASLIKLARI = {**{a: list(v) for a, v in VARSAYILAN_BASLIKLAR.items()},
                     "topoloji": [*VARSAYILAN_BASLIKLAR["topoloji"], "ag_kapsaminda", "ad_kaynagi"]}
OVERTURE_DOSYALARI = ("binalar.geojson", "yerler.geojson")


class KampusZatenVar(AktarimHatasi):
    """Aynı kodla kampüs zaten var ve yeniden=False."""


class HaritaKampusu(Protocol):
    """OsmKampusu ve OvertureKampusu'nun ortak yüzü (servis ikisini aynı yoldan yazar)."""
    sinir_kimligi: OsmKimligi
    sinir: dict[str, Any]
    osm_tarihi: str
    binalar: list[dict[str, Any]]
    sekiller: dict[str, dict[str, Any]]
    atlanan_uye: int
    varsayilan_katli: int

    @property
    def kaynak_metni(self) -> str: ...
    @property
    def aciklama(self) -> str: ...
    @property
    def ek(self) -> dict[str, Any]: ...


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
    kaynaklar: dict[str, int] = field(default_factory=dict)       # şekil kaynağı → bina sayısı
    ad_kaynaklari: dict[str, int] = field(default_factory=dict)
    kucuk_yapi: int | None = None                                 # Overture: 100 m² altındaki alınan bina
    elenen_kucuk: int | None = None


def osm_yaniti_al(sinir: OsmKimligi, dosya: Path | None = None, kaydet: Path | None = None,
                  yalniz_sinir: bool = False) -> dict[str, Any]:
    """Overpass yanıtı: dosya verilirse oradan (ağa çıkmadan, tekrarlanabilir), yoksa Overpass'tan.
    kaydet verilirse indirilen yanıt o dosyaya yazılır. yalniz_sinir: binaları istemez (Overture kaynağı)."""
    if dosya is not None:
        return json.loads(Path(dosya).read_text(encoding="utf-8"))
    from backend.app.altyapi.overpass_istemcisi import overpass_iste   # yalnız ağa çıkılacaksa gerekir
    yanit = overpass_iste(sinir_sorgusu(sinir) if yalniz_sinir else overpass_sorgusu(sinir))
    if kaydet is not None:
        Path(kaydet).write_text(json.dumps(yanit, ensure_ascii=False), encoding="utf-8")
    return yanit


def overture_surumu(klasor: Path) -> str | None:
    """Klasördeki dosyaların Overture sürümü: kaynak.json (overture_istemcisi) ya da overturemaps CLI'nin
    binalar.geojson.state dosyası ('last_release'). İkisi de yoksa None (--overture-surum verilmeli)."""
    for ad, anahtar in (("kaynak.json", "surum"), ("binalar.geojson.state", "last_release")):
        yol = Path(klasor) / ad
        if yol.exists():
            try:
                return json.loads(yol.read_text(encoding="utf-8")).get(anahtar)
            except ValueError:
                continue
    return None


def overture_dosyalari_oku(klasor: Path) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """(binalar, yerler) FeatureCollection'ları. yerler.geojson yoksa adlar yalnız binanın kendisinden gelir."""
    klasor = Path(klasor)
    if not (klasor / OVERTURE_DOSYALARI[0]).exists():
        raise AktarimHatasi(f"{klasor} içinde {OVERTURE_DOSYALARI[0]} yok")
    binalar = json.loads((klasor / OVERTURE_DOSYALARI[0]).read_text(encoding="utf-8"))
    yer_yolu = klasor / OVERTURE_DOSYALARI[1]
    yerler = json.loads(yer_yolu.read_text(encoding="utf-8")) if yer_yolu.exists() else None
    return binalar, yerler


def _dogrula(kod: str, kampus: HaritaKampusu) -> None:
    """Yazmadan önce: kod biçimleri ve türler. Veritabanı kısıtları son savunma hattıdır."""
    if not KAMPUS_KODU.match(kod):
        raise AktarimHatasi(f"kampüs kodu '{kod}' geçersiz: küçük harf, rakam ve tire, 2–30 karakter (ör. firat-osm)")
    if kod in REDDEDILEN_KODLAR:
        raise AktarimHatasi(f"'{kod}' asıl örnek kampüstür; harita aktarımı yeni bir kodla yapılır (ör. {kod}-osm)")
    kodlar = [b["kod"] for b in kampus.binalar]
    if len(set(kodlar)) != len(kodlar):
        raise AktarimHatasi("bina kodları benzersiz değil")
    for b in kampus.binalar:
        if not BINA_KODU.match(b["kod"]):
            raise AktarimHatasi(f"bina kodu '{b['kod']}' geçersiz (büyük harf ve rakam, 2–10 karakter)")
        if bina_turu_bul(b["tur"]) is None:
            raise AktarimHatasi(f"{b['kod']}: bilinmeyen bina türü '{b['tur']}'")


def harita_kampusu_yaz(oturum: Session, kod: str, ad: str, kampus: HaritaKampusu, *,
                       yeniden: bool = False) -> OsmAktarimOzeti:
    """Dönüştürülmüş kampüsü (OSM ya da Overture) 'kod' kampüsü olarak yazar; tek işlem, sonda commit.
    Hata: AktarimHatasi, KampusZatenVar. İkisinde de hiçbir şey yazılmaz."""
    try:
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


def osm_kampus_aktar(oturum: Session, kod: str, ad: str, yanit: dict[str, Any], sinir: OsmKimligi, *,
                     varsayilan_kat: int = VARSAYILAN_KAT, yeniden: bool = False) -> OsmAktarimOzeti:
    """Overpass yanıtını 'kod' kampüsü olarak yazar (ADR-034).

    Örnek: osm_kampus_aktar(oturum, "firat-osm", "Fırat Üniversitesi (OSM …)", yanit, OsmKimligi("way", 438269427))
           → OsmAktarimOzeti(bina=55, ...)"""
    try:
        kampus = osm_kampusu_donustur(yanit, sinir, varsayilan_kat=varsayilan_kat)
    except OsmKampusHatasi as h:
        raise AktarimHatasi(str(h)) from None
    return harita_kampusu_yaz(oturum, kod, ad, kampus, yeniden=yeniden)


def overture_kampus_aktar(oturum: Session, kod: str, ad: str, binalar: dict[str, Any], yerler: dict[str, Any] | None,
                          sinir_yaniti: dict[str, Any], sinir: OsmKimligi, surum: str, *,
                          en_kucuk_alan_m2: float = EN_KUCUK_ALAN_M2, varsayilan_kat: int = VARSAYILAN_KAT,
                          yeniden: bool = False) -> OsmAktarimOzeti:
    """Overture bina/yer verisini ve OSM sınırını 'kod' kampüsü olarak yazar (ADR-035).

    Örnek: overture_kampus_aktar(oturum, "firat-osm", "…", binalar, yerler, osm_yaniti, OsmKimligi("way", 438269427),
           "2026-11-18.0") → OsmAktarimOzeti(bina=327, kucuk_yapi=124, ...)"""
    try:
        geometri, tarih = sinir_cikar(sinir_yaniti, sinir)
        kampus = overture_kampusu_donustur(binalar, yerler, geometri, sinir, tarih, surum,
                                           en_kucuk_alan_m2=en_kucuk_alan_m2, varsayilan_kat=varsayilan_kat)
    except (OsmKampusHatasi, OvertureKampusHatasi) as h:
        raise AktarimHatasi(str(h)) from None
    ozet = harita_kampusu_yaz(oturum, kod, ad, kampus, yeniden=yeniden)
    ozet.kucuk_yapi, ozet.elenen_kucuk = kampus.kucuk_yapi, kampus.elenen_kucuk
    return ozet


def _yaz(oturum: Session, kod: str, ad: str, k: HaritaKampusu, yeniden: bool) -> OsmAktarimOzeti:
    if oturum.scalar(select(Kampus.id).where(Kampus.kod == kod)) is not None:
        if not yeniden:
            raise KampusZatenVar(f"'{kod}' kampüsü zaten var; değiştirmek için --yeniden kullanın")
        oturum.execute(delete(Kampus).where(Kampus.kod == kod))    # CASCADE: binalar (ve sonradan eklenen ağ)
        oturum.flush()
    tohum_ekle(oturum)      # genel katalog ve kablo türleri: kampüse sonradan cihaz eklenebilsin

    kampus = Kampus(
        kod=kod, ad=ad, sentetik=True, ayarlar=KampusAyarlari().model_dump(), aciklama=k.aciklama,
        sinir=k.sinir, sinir_kaynagi=k.kaynak_metni,
        ek={"csv_basliklari": HARITA_BASLIKLARI, **k.ek},
    )
    oturum.add(kampus)
    oturum.flush()
    oturum.add_all([Bina(kampus_id=kampus.id, veri_merkezi_mi=False, sekil=k.sekiller[b["kod"]],
                         sekil_kaynagi=k.sekiller[b["kod"]]["properties"]["kaynak"], **b) for b in k.binalar])
    oturum.flush()

    ozet = OsmAktarimOzeti(kampus=kod, sinir=str(k.sinir_kimligi), osm_tarihi=k.osm_tarihi, bina=len(k.binalar),
                           varsayilan_katli=k.varsayilan_katli, atlanan_uye=k.atlanan_uye)
    for b in k.binalar:
        ozet.turler[b["tur"]] = ozet.turler.get(b["tur"], 0) + 1
        kaynak = k.sekiller[b["kod"]]["properties"]["kaynak"]
        ozet.kaynaklar[kaynak] = ozet.kaynaklar.get(kaynak, 0) + 1
        ozet.ad_kaynaklari[b["ad_kaynagi"]] = ozet.ad_kaynaklari.get(b["ad_kaynagi"], 0) + 1
    return ozet


# --- komut satırı --------------------------------------------------------------------------------

def _komut_satiri(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.osm_aktarim_servisi",
                                description="Bir kampüsü açık harita verisinden (OpenStreetMap ya da Overture Maps) yeni "
                                            "kampüs olarak içe aktarır (yalnız binalar ve sınır; ODbL).")
    p.add_argument("--kampus", required=True, help="yeni kampüsün kodu (URL'de), ör. firat-osm")
    p.add_argument("--ad", required=True, help="kampüsün adı")
    p.add_argument("--osm-sinir", required=True, help="OSM'deki kampüs sınırı: way/438269427 ya da relation/…")
    p.add_argument("--kaynak", choices=("osm", "overture"), default="osm", help="bina kaynağı (varsayılan osm)")
    p.add_argument("--dosya", type=Path, help="osm: kayıtlı Overpass yanıtı; overture: binalar.geojson ve "
                                              "yerler.geojson'un olduğu klasör (ağa çıkmaz)")
    p.add_argument("--kaydet", type=Path, help="osm: Overpass yanıtını bu dosyaya da yaz")
    p.add_argument("--indir", type=Path, help="overture: Overture'dan bu (boş) klasöre indir ve oradan aktar")
    p.add_argument("--sinir-dosyasi", type=Path, help="overture: sınırı içeren kayıtlı Overpass yanıtı (yoksa "
                                                      "yalnız sınır Overpass'tan istenir)")
    p.add_argument("--overture-surum", help="overture: sürüm (klasörde kaynak.json/.state yoksa zorunlu)")
    p.add_argument("--en-kucuk-alan", type=float, default=EN_KUCUK_ALAN_M2,
                   help=f"overture: bu alandan (m²) küçük adsız yapıları alma (varsayılan {EN_KUCUK_ALAN_M2}: hepsi)")
    p.add_argument("--varsayilan-kat", type=int, default=VARSAYILAN_KAT,
                   help=f"kat bilgisi yoksa kat (tasarım varsayımı; varsayılan {VARSAYILAN_KAT})")
    p.add_argument("--yeniden", action="store_true", help="kampüs varsa silip baştan yaz (tek işlemde)")
    a = p.parse_args(argv)
    if a.varsayilan_kat < 1:
        p.error("--varsayilan-kat en az 1 olmalı")
    if a.en_kucuk_alan < 0:
        p.error("--en-kucuk-alan negatif olamaz")
    if a.kaynak == "osm" and (a.indir or a.sinir_dosyasi or a.overture_surum):
        p.error("--indir, --sinir-dosyasi ve --overture-surum yalnız --kaynak overture ile")
    if a.kaynak == "overture" and a.kaydet:
        p.error("--kaydet yalnız --kaynak osm ile (Overture için --indir)")
    if a.dosya and (a.kaydet or a.indir):
        p.error("--dosya ile --kaydet/--indir birlikte verilmez")
    if a.kaynak == "overture" and not (a.dosya or a.indir):
        p.error("--kaynak overture için --dosya <klasör> ya da --indir <klasör> gerekir")

    from backend.app.altyapi.overpass_istemcisi import OverpassHatasi
    from backend.app.altyapi.veritabani import motor   # yalnız komut satırında gerekir
    try:
        sinir = osm_kimligi_coz(a.osm_sinir)
        if a.kaynak == "osm":
            yanit = osm_yaniti_al(sinir, a.dosya, a.kaydet)
        else:
            sinir_yaniti = osm_yaniti_al(sinir, a.sinir_dosyasi, yalniz_sinir=True)
            klasor = a.dosya
            if a.indir:
                from backend.app.altyapi.overture_istemcisi import overture_indir
                from backend.app.alan.overture_kampus import geojson_parcalari
                geometri, _ = sinir_cikar(sinir_yaniti, sinir)
                noktalar = [n for d, _ in geojson_parcalari(geometri) for n in d]
                kutu = (min(x for x, _ in noktalar), min(y for _, y in noktalar),
                        max(x for x, _ in noktalar), max(y for _, y in noktalar))
                overture_indir(kutu, a.indir, a.overture_surum, sinir=str(sinir))
                klasor = a.indir
            surum = a.overture_surum or overture_surumu(klasor)
            if not surum:
                raise AktarimHatasi(f"{klasor} içinde sürüm bilgisi yok; --overture-surum verin")
            binalar, yerler = overture_dosyalari_oku(klasor)
    except (OsmKampusHatasi, OverpassHatasi, AktarimHatasi, OSError, ValueError, RuntimeError) as h:
        print(f"HATA: {h}\nVeritabanında hiçbir şey değişmedi.", file=sys.stderr)
        return 1
    with Session(motor()) as oturum:
        try:
            if a.kaynak == "osm":
                o = osm_kampus_aktar(oturum, a.kampus, a.ad, yanit, sinir, varsayilan_kat=a.varsayilan_kat,
                                     yeniden=a.yeniden)
            else:
                o = overture_kampus_aktar(oturum, a.kampus, a.ad, binalar, yerler, sinir_yaniti, sinir, surum,
                                          en_kucuk_alan_m2=a.en_kucuk_alan, varsayilan_kat=a.varsayilan_kat,
                                          yeniden=a.yeniden)
        except AktarimHatasi as h:
            print(f"HATA: {h}\nVeritabanında hiçbir şey değişmedi.", file=sys.stderr)
            return 1
        toplam = oturum.scalar(select(func.count()).select_from(Kampus))
    kaynak = f"Overture {surum}" if a.kaynak == "overture" else "OpenStreetMap"
    print(f"'{o.kampus}' içe aktarıldı ({kaynak}; sınır OSM {o.sinir}, veri tarihi {o.osm_tarihi}): {o.bina} bina, "
          f"hepsi ağ kapsamı dışında; cihaz/kablo yok.")
    if o.kucuk_yapi is not None:
        print(f"{KUCUK_YAPI_SINIRI_M2} m² altında: {o.kucuk_yapi} bina (alındı). Eşik ({a.en_kucuk_alan:g} m²) "
              f"nedeniyle alınmayan: {o.elenen_kucuk}.")
    print(f"Şekil kaynakları: {o.kaynaklar}. Ad kaynakları: {o.ad_kaynaklari}.")
    print(f"Türler: {o.turler}. Katı tasarım varsayımı olan bina: {o.varsayilan_katli}. "
          f"Atlanan çok parçalı üye: {o.atlanan_uye}. Veritabanındaki kampüs sayısı: {toplam}.")
    print("Kaynak: © OpenStreetMap katkıcıları" + (", Overture Maps Foundation" if a.kaynak == "overture" else "")
          + " (ODbL). API çalışıyorsa uvicorn'u yeniden başlatın (önbellek).")
    print(f"Elle verilen adlar içe aktarmada gelmez; dosyası varsa şimdi uygulayın: python -m "
          f"backend.app.servisler.bina_adlari_servisi uygula --kampus {o.kampus} --dosya data/firat_bina_adlari.csv")
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
