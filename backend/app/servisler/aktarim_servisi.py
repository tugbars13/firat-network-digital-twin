"""Aktarım servisi: bir kampüsün CSV/GeoJSON verisini veritabanına içe aktarır ve geri dışa aktarır.

İş akışı (servis katmanının işi budur: oku → dönüştür → doğrula → yaz):
  1. Oku      : CsvDeposu (topoloji.csv, devices.csv, links.csv, bina_sekilleri.geojson)
  2. Dönüştür : aktarim_eslemesi.satirdan_kayda (her sütun tablo alanına ya da "ek"e)
  3. Doğrula  : veri merkezi tek ve kurala uygun mu, cihazın binası / bağlantının uçları var mı,
                katalog ve kablo türü eşleşiyor mu
  4. Yaz      : kampüs → binalar → cihazlar → bağlantılar → (varsa) salt okunur taslak

TEK İŞLEM (transaction): hepsi tek commit ile yazılır. Herhangi bir adımda hata olursa
rollback yapılır ve veritabanında HİÇBİR şey değişmez (yarım kampüs kalmaz). Bu,
veritabanının "atomiklik" garantisidir (ACID'in A'sı).

TEKRAR ÇALIŞTIRMA (idempotent): kampüs zaten varsa reddedilir (KampusZatenVar) ve hiçbir şey
yazılmaz. yeniden=True ise eski kampüs CASCADE ile silinir ve AYNI işlemde baştan yazılır;
yeni veri hatalıysa silme de geri alınır, eski veri olduğu gibi kalır. Tohum (katalog ve
kablo türleri) yalnız eksikse eklenir.

Neden kodda "BIDB" ya da "firat" yok? Servis her kampüs için çalışır (ADR-001). Fırat'a özel
beklentiler (20/733/763, Senaryo B'nin tam 7 değişikliği) testlerde durur: tests/firat/.

DIŞA AKTARMA (disa_aktar, 3 Aralık): veritabanındaki kampüsü içe aktarmayla AYNI biçimde
klasöre yazar (topoloji.csv, devices.csv, links.csv, bina_sekilleri.geojson). Okuma SqlDeposu
ile yapılır, yani API ile aynı yoldan. Amaç kayıpsızlığın kanıtıdır: dışa aktarılan dosyalar
asıllarıyla bayt bayt aynı olmalı ve doğrulayıcı onlarla aynı sonucu vermelidir
(tests/firat/test_firat_kanitlar.py). Taslak adı verilirse taslağın değişiklikleri
(alan/fark.py: farki_uygula) ana verinin üstüne uygulanır ve alt klasöre yazılır
(Fırat: Senaryo B → senaryo_b/).

Komut satırı (depo kökünden; önce: docker compose up -d && alembic upgrade head):
  python -m backend.app.servisler.aktarim_servisi ice --kampus firat \\
      --ad "Fırat Üniversitesi (örnek kampüs, sentetik veri)" --klasor data \\
      --taslak-klasoru data/senaryo_b --taslak-ad "Senaryo B: CS02 Kütüphane'de (karşılaştırma)" [--yeniden]
  python -m backend.app.servisler.aktarim_servisi disa --kampus firat --klasor /tmp/firat_disa/data \\
      --taslak "Senaryo B: CS02 Kütüphane'de (karşılaştırma)"
"""
import argparse
import csv
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, delete, func, select
from sqlalchemy.exc import DataError, IntegrityError
from sqlmodel import Session

from backend.app.alan.bina_hesabi import (HESAPLANAN_SUTUNLAR, VERI_MERKEZI_TURU, elle_degerleri_ayikla,
                                          hesaplanan_sutunlar)
from backend.app.alan.bina_turu import bina_turu_bul, gecerli_turler_metni
from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.fark import farki_uygula, satir_farki
from backend.app.alan.graf import veri_merkezi_bul
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, tohum_ekle
from backend.app.depo.sql_modelleri import (Baglanti, Bina, Cihaz, CihazKatalogu, KabloTuru, Kampus,
                                            Taslak, TaslakDegisiklik)
from backend.app.depo.aktarim_eslemesi import (BAGLANTI_ESLEMI, BINA_ESLEMI, CIHAZ_ESLEMI,
                                               AktarimHatasi, kablo_turu_adi, katalog_modeli,
                                               satirdan_kayda)

# VERI_MERKEZI_TURU 2 Aralık'ta alan/bina_hesabi.py'ye taşındı (yazma yolu da kullanıyor); buradan da verilir.


class KampusZatenVar(AktarimHatasi):
    """Aynı kodla kampüs zaten var ve yeniden=False."""


@dataclass
class AktarimOzeti:
    """Ne yazıldığının özeti (komut satırında ve testlerde kullanılır)."""
    kampus: str
    bina: int = 0
    cihaz: int = 0
    baglanti: int = 0
    bina_sekli: int = 0
    katalog_eklenen: int = 0
    kablo_turu_eklenen: int = 0
    taslak_degisiklik: int = 0
    cihaz_turleri: dict[str, int] = field(default_factory=dict)


# tohum_ekle 1 Aralık'ta depo/sql_deposu.py'ye taşındı: API'den kampüs eklerken de gerekiyor ve
# depo servisi import edemez (katman kuralı). Buradan da çağrılabilsin diye yukarıda import edildi.


# --- yardımcılar -------------------------------------------------------------------------------

def _bina_turlerini_duzelt(bina_kayitlari: list[dict[str, Any]]) -> None:
    """Bina türü sabit listeden olmalı (alan/bina_turu.py; API'deki kuralın aynısı, 3 Aralık). Yazım farkı
    ("Veri Merkezi") listedeki yazıma çevrilir; tanınmayan tür aktarımı durdurur (satır ve geçerli türler söylenir).
    Neden durur? Veri merkezi tür'den tanınır; tanınmayan tür sessizce kabul edilse veri merkezi kaybolabilirdi.
    Kayıtları yerinde değiştirir."""
    for i, b in enumerate(bina_kayitlari, 2):
        tur = bina_turu_bul(b["tur"] or "")
        if tur is None:
            raise AktarimHatasi(f"topoloji.csv satır {i} ({b['kod']}): bilinmeyen bina türü '{b['tur']}'; "
                                f"geçerli türler: {gecerli_turler_metni()}")
        b["tur"] = tur.value


def _veri_merkezi_dogrula(bina_kayitlari: list[dict[str, Any]], cihaz_satirlari: list[dict[str, str]]) -> str:
    """Veri merkezi işareti 'tur' sütunundan türetilir: tam bir bina 'Veri merkezi' olmalı ve
    alan/graf.py: veri_merkezi_bul (en çok çekirdek + sunucu switch'i) ile aynı binayı göstermeli.
    Neden iki kontrol? İşaret ile analizin kullandığı kural ayrışırsa arayüz bir binayı,
    etki analizi başka bir binayı veri merkezi sanar; bunu daha aktarımda yakalamak isteriz."""
    adaylar = [b["kod"] for b in bina_kayitlari if b["tur"] == VERI_MERKEZI_TURU]
    if len(adaylar) != 1:
        raise AktarimHatasi(f"topoloji.csv: tur='{VERI_MERKEZI_TURU}' olan tam bir bina olmalı, "
                            f"{len(adaylar)} bulundu: {adaylar}")
    kural = veri_merkezi_bul(cihaz_satirlari)
    if kural is not None and kural != adaylar[0]:
        raise AktarimHatasi(f"Veri merkezi tutarsız: topoloji.csv '{adaylar[0]}' diyor, "
                            f"cihazlara göre (veri_merkezi_bul) '{kural}'")
    return adaylar[0]


def _hesaplanan_sutunlari_ayikla(bina_satirlari: list[Satir], bina_kayitlari: list[dict[str, Any]],
                                 cihaz_satirlari: list[Satir], baglanti_satirlari: list[Satir], vm: str) -> None:
    """Hesaplanan bina sütunları SAKLANMAZ ama DENETLENİR (H2-K3, ADR-019; 1 Aralık).

    1. deger_turu "manuel: ap, kablolu, sw" ise o değerler elle_degerler'e yazılır (BIDB).
    2. 12 hesaplanan sütun alan/bina_hesabi.py ile yeniden hesaplanır; CSV'deki her değer hesapla
       aynı olmalı, değilse aktarım durur (satır ve sütun söylenir). Neden durur? Saklanmayan bir
       değer okumada yeniden hesaplanacak; farklıysa veri sessizce değişmiş olurdu (kayıpsızlık).
    3. Bu sütunlar kayıttan (ek ve deger_turu) çıkarılır. Kayıtları yerinde değiştirir.
    CSV'de olmayan hesaplanan sütun denetlenmez (yeni kampüsün CSV'si yalnız zorunlu sütunları içerebilir).
    """
    try:
        elle = {s["kod"]: elle_degerleri_ayikla(s) for s in bina_satirlari}
    except (ValueError, KeyError) as h:
        raise AktarimHatasi(f"topoloji.csv deger_turu: {h}") from None
    hesap = hesaplanan_sutunlar(bina_satirlari, elle, cihaz_satirlari, baglanti_satirlari, vm, KampusAyarlari())
    for i, (satir, kayit) in enumerate(zip(bina_satirlari, bina_kayitlari), 2):
        h = hesap[satir["kod"]]
        for sutun in HESAPLANAN_SUTUNLAR:
            if sutun in satir and satir[sutun] != h[sutun]:
                raise AktarimHatasi(f"topoloji.csv satır {i} ({satir['kod']}), sütun '{sutun}': CSV '{satir[sutun]}', "
                                    f"hesaplanan '{h[sutun]}' (bu sütun saklanmaz, okumada hesaplanır)")
        ek = {k: v for k, v in (kayit["ek"] or {}).items() if k not in HESAPLANAN_SUTUNLAR}
        kayit.update(ek=ek or None, deger_turu=None, elle_degerler=elle[satir["kod"]])


def _sekiller(geojson: dict[str, Any] | None, bina_kodlari: set[str]) -> dict[str, dict[str, Any]]:
    """GeoJSON'daki her şekli bina koduna göre eşler. Bilinmeyen binaya ait şekil hata:
    sessizce atlansaydı veri kaybolurdu (kayıpsızlık)."""
    if not geojson:
        return {}
    harita: dict[str, dict[str, Any]] = {}
    for f in geojson.get("features", []):
        kod = (f.get("properties") or {}).get("kod")
        if kod not in bina_kodlari:
            raise AktarimHatasi(f"bina_sekilleri.geojson: '{kod}' kodlu bina topoloji.csv'de yok")
        harita[kod] = f
    return harita


def _kampusu_sil(oturum: Session, kod: str) -> None:
    """Kampüsü ve (CASCADE ile) bütün binalarını, cihazlarını, bağlantılarını, taslaklarını siler."""
    oturum.execute(delete(Kampus).where(Kampus.kod == kod))
    oturum.flush()


# --- ana iş akışı ------------------------------------------------------------------------------

def ice_aktar(oturum: Session, klasor: Path, kampus_kod: str, kampus_ad: str | None = None,
              taslak_klasoru: Path | None = None, taslak_ad: str | None = None,
              yeniden: bool = False) -> AktarimOzeti:
    """klasor'deki CSV/GeoJSON'u 'kampus_kod' kampüsü olarak yazar; tek işlem, sonda commit.

    taslak_klasoru verilirse (ör. data/senaryo_b) oradaki devices/links ile ana veri
    arasındaki fark, bu kampüse bağlı salt okunur bir taslak olarak yazılır.

    Örnek: ice_aktar(oturum, Path("data"), "firat", taslak_klasoru=Path("data/senaryo_b"))
    Hata: AktarimHatasi (veri), KampusZatenVar (tekrar). İkisinde de hiçbir şey yazılmaz.
    """
    try:
        ozet = _yaz(oturum, Path(klasor), kampus_kod, kampus_ad or kampus_kod,
                    Path(taslak_klasoru) if taslak_klasoru else None, taslak_ad, yeniden)
        oturum.commit()
        return ozet
    except (IntegrityError, DataError) as h:
        # Veritabanı kuralı reddetti (ör. aynı IP iki kez, geçersiz IP). İlk satır yeterince açık.
        oturum.rollback()
        raise AktarimHatasi(f"Veritabanı kuralı reddetti: {str(h.orig).splitlines()[0]}") from None
    except BaseException:
        oturum.rollback()
        raise


def _yaz(oturum: Session, klasor: Path, kod: str, ad: str, taslak_klasoru: Path | None,
         taslak_ad: str | None, yeniden: bool) -> AktarimOzeti:
    # 1) Oku ----------------------------------------------------------------------------
    depo = CsvDeposu(klasor)
    bina_satirlari, cihaz_satirlari, baglanti_satirlari = depo.binalar(), depo.cihazlar(), depo.baglantilar()

    # 2) Dönüştür (henüz veritabanına dokunmadan; hata varsa burada durur) -----------------
    binalar = [satirdan_kayda(s, BINA_ESLEMI, "topoloji.csv", i) for i, s in enumerate(bina_satirlari, 2)]
    cihazlar = [satirdan_kayda(s, CIHAZ_ESLEMI, "devices.csv", i) for i, s in enumerate(cihaz_satirlari, 2)]
    baglantilar = [satirdan_kayda(s, BAGLANTI_ESLEMI, "links.csv", i) for i, s in enumerate(baglanti_satirlari, 2)]

    # 3) Doğrula ---------------------------------------------------------------------------
    _bina_turlerini_duzelt(binalar)
    vm = _veri_merkezi_dogrula(binalar, cihaz_satirlari)
    sekiller = _sekiller(depo.bina_sekilleri(), {b["kod"] for b in binalar})
    bina_kodlari = {b["kod"] for b in binalar}
    for i, c in enumerate(cihazlar, 2):
        if c["bina_kod"] not in bina_kodlari:
            raise AktarimHatasi(f"devices.csv satır {i} ({c['kod']}): '{c['bina_kod']}' binası yok")
    cihaz_binasi = {c["kod"]: c["bina_kod"] for c in cihazlar}
    for i, l in enumerate(baglantilar, 2):
        for uc in ("kaynak_kod", "hedef_kod"):
            if l[uc] not in cihaz_binasi:
                raise AktarimHatasi(f"links.csv satır {i} ({l['kod']}): '{l[uc]}' cihazı yok")
    _hesaplanan_sutunlari_ayikla(bina_satirlari, binalar, cihaz_satirlari, baglanti_satirlari, vm)

    # 4) Yaz ------------------------------------------------------------------------------
    eski = oturum.scalar(select(Kampus.id).where(Kampus.kod == kod))
    if eski is not None:
        if not yeniden:
            raise KampusZatenVar(f"'{kod}' kampüsü zaten var; değiştirmek için --yeniden kullanın")
        _kampusu_sil(oturum, kod)

    katalog_eklenen, kablo_eklenen = tohum_ekle(oturum)
    katalog_id = dict(oturum.execute(select(CihazKatalogu.model, CihazKatalogu.id)
                                     .where(CihazKatalogu.kampus_id.is_(None))).all())
    kablo_id = dict(oturum.execute(select(KabloTuru.ad, KabloTuru.id).where(KabloTuru.kampus_id.is_(None))).all())

    kampus = Kampus(kod=kod, ad=ad, sentetik=True, ayarlar=KampusAyarlari().model_dump(),
                    ek={"csv_basliklari": {"topoloji": list(bina_satirlari[0]) if bina_satirlari else [],
                                           "devices": list(cihaz_satirlari[0]) if cihaz_satirlari else [],
                                           "links": list(baglanti_satirlari[0]) if baglanti_satirlari else []}})
    oturum.add(kampus)
    oturum.flush()

    # Satırlar CSV sırasıyla eklenir; id sırası = veri sırası (veri_merkezi_bul eşitlikte buna bakar).
    bina_nesneleri = [Bina(kampus_id=kampus.id, veri_merkezi_mi=(b["kod"] == vm),
                           sekil=sekiller.get(b["kod"]),
                           sekil_kaynagi=(sekiller[b["kod"]]["properties"].get("kaynak") if b["kod"] in sekiller else None),
                           **b) for b in binalar]
    oturum.add_all(bina_nesneleri)
    oturum.flush()
    bina_id = {b.kod: b.id for b in bina_nesneleri}

    cihaz_nesneleri = []
    for c in cihazlar:
        alanlar = {k: v for k, v in c.items() if k != "bina_kod"}
        cihaz_nesneleri.append(Cihaz(kampus_id=kampus.id, bina_id=bina_id[c["bina_kod"]],
                                     katalog_id=katalog_id[katalog_modeli(c["tur"])], **alanlar))
    oturum.add_all(cihaz_nesneleri)
    oturum.flush()
    cihaz_id = {c.kod: c.id for c in cihaz_nesneleri}

    baglanti_nesneleri = []
    for l in baglantilar:
        alanlar = {k: v for k, v in l.items() if k not in ("kaynak_kod", "hedef_kod")}
        ayni_bina = cihaz_binasi[l["kaynak_kod"]] == cihaz_binasi[l["hedef_kod"]]
        baglanti_nesneleri.append(Baglanti(
            kampus_id=kampus.id, kaynak_cihaz_id=cihaz_id[l["kaynak_kod"]], hedef_cihaz_id=cihaz_id[l["hedef_kod"]],
            kablo_turu_id=kablo_id[kablo_turu_adi(l["tur"], l["hiz_gbps"], ayni_bina, l["uzunluk_m"])], **alanlar))
    oturum.add_all(baglanti_nesneleri)
    oturum.flush()

    ozet = AktarimOzeti(kampus=kod, bina=len(bina_nesneleri), cihaz=len(cihaz_nesneleri),
                        baglanti=len(baglanti_nesneleri), bina_sekli=len(sekiller),
                        katalog_eklenen=katalog_eklenen, kablo_turu_eklenen=kablo_eklenen)
    for c in cihazlar:
        ozet.cihaz_turleri[c["tur"]] = ozet.cihaz_turleri.get(c["tur"], 0) + 1

    if taslak_klasoru is not None:
        ozet.taslak_degisiklik = _taslak_yaz(oturum, kampus, depo, taslak_klasoru, klasor, taslak_ad)
    return ozet


def _taslak_yaz(oturum: Session, kampus: Kampus, ana: CsvDeposu, taslak_klasoru: Path, klasor: Path,
                taslak_ad: str | None) -> int:
    """Taslak klasörü ile ana veri arasındaki farkı salt okunur bir taslak olarak yazar.

    Taslak klasöründe topoloji.csv yoksa binalar ana klasörden alınır (Senaryo B böyledir).
    Değişiklik verisi CSV sütun adlarıyla tutulur (alan katmanının dili); AgModeli.uygula
    (4 Aralık) bu listeyi ana modelin üstüne sırayla uygulayacak (ADR-009, Command).
    """
    bina_kaynagi = taslak_klasoru if (taslak_klasoru / "topoloji.csv").exists() else klasor
    diger = CsvDeposu(taslak_klasoru, bina_klasoru=bina_kaynagi)
    degisiklikler = (
        [("bina", d) for d in satir_farki(ana.binalar(), diger.binalar(), "kod")]
        + [("cihaz", d) for d in satir_farki(ana.cihazlar(), diger.cihazlar(), "device_id")]
        + [("baglanti", d) for d in satir_farki(ana.baglantilar(), diger.baglantilar(), "link_id")]
    )
    if not degisiklikler:
        raise AktarimHatasi(f"{taslak_klasoru}: ana veriyle arasında fark yok; boş taslak yazılmaz")
    taslak = Taslak(kampus_id=kampus.id, ad=taslak_ad or f"{taslak_klasoru.name} (karşılaştırma)",
                    aciklama=f"{taslak_klasoru} klasöründen içe aktarıldı; salt okunur karşılaştırma taslağı.",
                    salt_okunur=True, temel_surum=kampus.surum)
    oturum.add(taslak)
    oturum.flush()
    oturum.add_all([TaslakDegisiklik(taslak_id=taslak.id, sira=i, islem=d.islem, varlik=varlik, kod=d.kod, veri=d.veri)
                    for i, (varlik, d) in enumerate(degisiklikler, 1)])
    oturum.flush()
    return len(degisiklikler)


# --- dışa aktarma ---------------------------------------------------------------------------------

# varlık → (dosya adı, kampus.ek.csv_basliklari anahtarı, satır anahtarı)
DOSYALAR = {"bina": ("topoloji.csv", "topoloji", "kod"),
            "cihaz": ("devices.csv", "devices", "device_id"),
            "baglanti": ("links.csv", "links", "link_id")}


@dataclass
class DisaAktarimOzeti:
    """Ne yazıldığının özeti."""
    kampus: str
    klasor: Path
    dosyalar: list[str] = field(default_factory=list)
    taslak_degisiklik: int = 0


def _csv_yaz(yol: Path, basliklar: list[str], satirlar: list[Satir]) -> None:
    """Asıl CSV'lerle aynı biçim: UTF-8 (BOM'suz), csv modülünün varsayılanı (satır sonu \\r\\n,
    gerektiğinde tırnak). Üretici betikler de böyle yazdığı için dosyalar bayt bayt aynı çıkar."""
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=basliklar)
        w.writeheader()
        w.writerows(satirlar)


def disa_aktar(motor: Engine, kampus_kod: str, klasor: Path, taslak_ad: str | None = None,
               taslak_alt_klasor: str = "senaryo_b") -> DisaAktarimOzeti:
    """Veritabanındaki kampüsü klasöre CSV/GeoJSON olarak yazar (içe aktarmanın tersi).

    Örnek: disa_aktar(motor(), "firat", Path("/tmp/x/data"), taslak_ad="Senaryo B: ...")
           → /tmp/x/data/{topoloji,devices,links}.csv, bina_sekilleri.geojson, senaryo_b/{devices,links}.csv

    Güvenlik: klasör varsa BOŞ olmalı; yoksa reddedilir (FileExistsError). Böylece yanlışlıkla
    data/ klasörünün üstüne yazılıp asıl veri bozulamaz.
    Hata: kampüs yoksa KampusBulunamadi, taslak yoksa LookupError (hiçbir dosya yazılmadan önce).
    """
    klasor = Path(klasor)
    if klasor.exists() and any(klasor.iterdir()):
        raise FileExistsError(f"{klasor} boş değil; dışa aktarma yalnız boş ya da olmayan klasöre yazar")
    depo = SqlDeposu(motor, kampus_kod)
    basliklar = depo.basliklar()
    veri = {"bina": depo.binalar(), "cihaz": depo.cihazlar(), "baglanti": depo.baglantilar()}
    degisiklikler = depo.taslak_degisiklikleri(taslak_ad) if taslak_ad else []   # yazmadan önce: yoksa hata

    klasor.mkdir(parents=True, exist_ok=True)
    ozet = DisaAktarimOzeti(kampus=kampus_kod, klasor=klasor)
    for varlik, (dosya, baslik_anahtari, _) in DOSYALAR.items():
        _csv_yaz(klasor / dosya, basliklar.get(baslik_anahtari, []), veri[varlik])
        ozet.dosyalar.append(dosya)
    sekiller = depo.bina_sekilleri()
    if sekiller is not None:
        # scripts/bina_sekilleri_birlestir.py ile aynı biçim (girinti 2, Türkçe harfler kaçışsız, sonda satır sonu yok)
        (klasor / "bina_sekilleri.geojson").write_text(json.dumps(sekiller, ensure_ascii=False, indent=2),
                                                       encoding="utf-8")
        ozet.dosyalar.append("bina_sekilleri.geojson")

    if degisiklikler:
        alt = klasor / taslak_alt_klasor
        alt.mkdir()
        # Yalnız değişen varlıkların dosyası yazılır (Senaryo B: devices, links; binalar ana klasörden
        # okunur — CsvDeposu(alt, bina_klasoru=ana) ve doğrulayıcı da böyle bekler).
        for varlik, (dosya, baslik_anahtari, anahtar) in DOSYALAR.items():
            bunlar = [d for v, d in degisiklikler if v == varlik]
            if bunlar:
                _csv_yaz(alt / dosya, basliklar.get(baslik_anahtari, []), farki_uygula(veri[varlik], bunlar, anahtar))
                ozet.dosyalar.append(f"{taslak_alt_klasor}/{dosya}")
        ozet.taslak_degisiklik = len(degisiklikler)
    return ozet


# --- komut satırı --------------------------------------------------------------------------------

def _komut_satiri(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.aktarim_servisi",
                                description="Kampüs CSV/GeoJSON verisini veritabanına içe aktarır (sentetik veri).")
    alt = p.add_subparsers(dest="komut", required=True)
    ice = alt.add_parser("ice", help="içe aktar")
    ice.add_argument("--kampus", required=True, help="kampüs kodu (URL'de kullanılır), ör. firat")
    ice.add_argument("--ad", help="kampüs adı (verilmezse kod)")
    ice.add_argument("--klasor", required=True, type=Path, help="topoloji.csv, devices.csv, links.csv klasörü")
    ice.add_argument("--taslak-klasoru", type=Path, help="farkı salt okunur taslak olarak yazılacak klasör")
    ice.add_argument("--taslak-ad", help="taslağın adı")
    ice.add_argument("--yeniden", action="store_true", help="kampüs varsa silip baştan yaz (tek işlemde)")
    disa = alt.add_parser("disa", help="dışa aktar (veritabanı → CSV/GeoJSON klasörü)")
    disa.add_argument("--kampus", required=True, help="kampüs kodu, ör. firat")
    disa.add_argument("--klasor", required=True, type=Path, help="yazılacak klasör (boş ya da olmayan)")
    disa.add_argument("--taslak", help="bu adlı taslak uygulanıp alt klasöre yazılır")
    disa.add_argument("--taslak-alt-klasor", default="senaryo_b", help="taslağın alt klasörü (varsayılan senaryo_b)")
    a = p.parse_args(argv)

    from backend.app.altyapi.veritabani import motor   # yalnız komut satırında gerekir
    if a.komut == "disa":
        from backend.app.alan.depo_arayuzu import KampusBulunamadi
        try:
            o = disa_aktar(motor(), a.kampus, a.klasor, a.taslak, a.taslak_alt_klasor)
        except (KampusBulunamadi, LookupError, FileExistsError) as h:
            print(f"HATA: {h}", file=sys.stderr)
            return 1
        print(f"'{o.kampus}' dışa aktarıldı → {o.klasor}: {', '.join(o.dosyalar)}; "
              f"uygulanan taslak değişikliği: {o.taslak_degisiklik}")
        return 0

    with Session(motor()) as oturum:
        try:
            o = ice_aktar(oturum, a.klasor, a.kampus, a.ad, a.taslak_klasoru, a.taslak_ad, a.yeniden)
        except AktarimHatasi as h:
            print(f"HATA: {h}\nVeritabanında hiçbir şey değişmedi.", file=sys.stderr)
            return 1
        toplam = oturum.scalar(select(func.count()).select_from(Kampus))
    print(f"'{o.kampus}' içe aktarıldı: {o.bina} bina, {o.cihaz} cihaz, {o.baglanti} bağlantı, "
          f"{o.bina_sekli} bina şekli; cihaz türleri {o.cihaz_turleri}")
    print(f"Tohum: {o.katalog_eklenen} katalog modeli, {o.kablo_turu_eklenen} kablo türü eklendi "
          f"(var olanlar atlandı). Taslak değişikliği: {o.taslak_degisiklik}. Veritabanındaki kampüs sayısı: {toplam}")
    return 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
