"""Bina eşleşmesi: örnek kampüsün ağ binalarını (Fırat'ın 20 binası) haritadan kurulan kampüsün binalarıyla eşler (ADR-038).

Neden var? Overture'dan gelen 327 binanın çoğu adsızdır; bizim 20 ağ binamızın adı, kodu, katı ve kullanıcı sayısı ise
örnek kampüste (firat) duruyor. Hangi çizimin hangi fakülte olduğunu yazılım KESİN bilemez: burada yalnız bir ADAY önerilir,
kararı haritaya bakan insan verir. Onaylanan binaya örnek kampüsteki bilgi yazılır; ad kaynağı "onaylı eşleşme" olur.

Aday önerisi iki adımdır (eşikler tasarım varsayımı; yanlış öneri veri bozmaz, "Hayır" denir):
  1. Ad: binanın adında (ya da türünde: "Kütüphane") ağ binasının ayırt edici sözcüklerinin hepsi geçiyorsa. Türkçe ve
     ASCII yazım farkı ve ekler sayılmaz ("Iktisadi" = "İktisadi", "Rektörlüğü" = "Rektörlük"). Adı "havuz", "ATM" gibi
     bina olmayan bir şeyi söyleyen aday olmaz ("Mühendislik Fakültesi Havuzu" fakülte değildir).
  2. Konum: ad bulamadıysa, eski noktaya en yakın bina (şekline en çok 120 m, en az 300 m²). Adı olan bina yalnız eski
     nokta tam içindeyse önerilir (fakültenin adı değişmiş olabilir: "İnsan ve Toplum" = "İnsani ve Sosyal Bilimler").
Bir bina en çok bir ağ binasına önerilir.

Saf Python: veritabanı, FastAPI yok. İş akışı servisler/eslesme_servisi.py'dedir.
"""
import json
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from backend.app.alan.bina_turu import BinaTuru, _anahtar
from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.fark import Degisiklik
from backend.app.alan.harita_kaynakli_kampus import AD_VARSAYILAN, M_DERECE_ENLEM, Parca, alan_m2, parcalarda_mi

AD_ONAYLI = "onaylı eşleşme"           # bina.ad_kaynagi değeri
KONUM_SINIRI_M = 120                   # konumdan öneride eski noktanın binanın şekline en çok uzaklığı
EN_KUCUK_ADAY_M2 = 300                 # konumdan öneride en küçük taban alanı (trafo, kulübe önerilmesin)
KOK_UZUNLUGU = 6                       # sözcüklerin karşılaştırılan ilk harfleri (Türkçe ekler sonda)
# Örnek kampüsten eşleşen binaya yazılan alanlar. Veri merkezi ayrı sütun değil, türdür ("Veri merkezi").
YAZILAN_ALANLAR = ("ad", "tur", "kat", "kullanici", "kritik")
ONCEKI_DEGER = "eslesme_oncesi"        # bina.ek anahtarı: eşleşmeden önceki değerler (JSON; "Geri al" için)

_GENEL = {"firat", "universitesi", "universite", "fakultesi", "fakulte", "merkez", "merkezi", "binasi", "bina", "ve"}
_BINA_DEGIL = ("havuz", "atm", "kantin", "kafe", "cafe", "otopark", "kultur park", "acil")
_TUR_AD_VERIR = {BinaTuru.KUTUPHANE, BinaTuru.REKTORLUK, BinaTuru.YEMEKHANE}


class Karar(StrEnum):
    """Bir ağ binası için verilen karar. EVET binaya yazılır; YOK ve EMIN_DEGIL yalnız not edilir."""
    EVET = "evet"
    YOK = "haritada_yok"
    EMIN_DEGIL = "emin_degil"
    GERI_AL = "geri_al"


@dataclass(frozen=True)
class Aday:
    """Önerilen bina. neden: 'ad' | 'konum'; mesafe_m: eski noktanın binanın şekline uzaklığı (içindeyse 0)."""
    kod: str
    ad: str
    neden: str
    mesafe_m: int
    alan_m2: int


# --- ad karşılaştırma ------------------------------------------------------------------------------

def _kokler(metin: str) -> set[str]:
    """Ayırt edici sözcük kökleri. Parantez içi ve genel sözcükler atılır.
    Örnek: _kokler("Fırat Üniversitesi Veteriner Fakültesi") → {"veteri"}"""
    sade = _anahtar(re.sub(r"\(.*?\)", " ", metin))
    return {s[:KOK_UZUNLUGU] for s in re.findall(r"[a-z0-9]+", sade) if s not in _GENEL}


def ad_uyuyor_mu(referans: Satir, bina: Satir) -> bool:
    """Binanın adı (ya da ad veren türü) ağ binasının adını söylüyor mu?
    Örnek: ad_uyuyor_mu({"kod": "AKM", "ad": "Atatürk Kültür Merkezi"}, {"ad": "Fırat Üniversitesi AKM", ...}) → True"""
    ad = "" if adsiz_mi(bina) else bina["ad"]
    if _bina_degil(ad):
        return False
    bulunan = _kokler(ad) | (_kokler(bina["tur"]) if bina.get("tur") in _TUR_AD_VERIR else set())
    aranan = _kokler(referans["ad"])
    return bool(aranan and aranan <= bulunan) or referans["kod"].lower() in bulunan


def _bina_degil(ad: str) -> bool:
    return any(re.search(rf"\b{x}", _anahtar(ad)) for x in _BINA_DEGIL)


def adsiz_mi(bina: Satir) -> bool:
    """Adı açık veriden gelmeyen, elle de girilmemiş bina."""
    return bina.get("ad_kaynagi") == AD_VARSAYILAN


# --- konum -----------------------------------------------------------------------------------------

def sekle_mesafe_m(enlem: float, boylam: float, parcalar: list[Parca]) -> float:
    """Noktanın binanın şekline uzaklığı (m); içindeyse 0. Küçük alanda düzlem yaklaşımı (alan_m2 ile aynı)."""
    if parcalarda_mi((boylam, enlem), parcalar):
        return 0.0
    kx = M_DERECE_ENLEM * math.cos(math.radians(enlem))
    en_az = math.inf
    for dis, _ in parcalar:
        yerel = [((x - boylam) * kx, (y - enlem) * M_DERECE_ENLEM) for x, y in dis]
        for (x1, y1), (x2, y2) in zip(yerel, yerel[1:] + yerel[:1]):
            dx, dy = x2 - x1, y2 - y1
            uz2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, -(x1 * dx + y1 * dy) / uz2)) if uz2 else 0.0
            en_az = min(en_az, math.hypot(x1 + t * dx, y1 + t * dy))
    return en_az


def adaylari_oner(referanslar: Iterable[Satir], binalar: Iterable[Satir],
                  sekiller: dict[str, list[Parca]]) -> dict[str, Aday]:
    """Ağ binası kodu → önerilen bina (öneri yoksa listede yok). binalar: henüz eşleşmemiş binalar; sekiller: bina
    kodu → parçalar (şekilsiz bina önerilmez). Kurallar modülün başında.
    Örnek: adaylari_oner([VET], [B177 "… Veteriner Fakültesi"], {...}) → {"VET": Aday("B177", …, "ad", 2, 2849)}"""
    referanslar = list(referanslar)
    binalar = [b for b in binalar if sekiller.get(b["kod"])]
    alanlar = {b["kod"]: alan_m2(sekiller[b["kod"]]) for b in binalar}
    adla: list[tuple] = []
    konumla: list[tuple] = []
    for i, r in enumerate(referanslar):
        for b in binalar:
            m = sekle_mesafe_m(float(r["enlem"]), float(r["boylam"]), sekiller[b["kod"]])
            if ad_uyuyor_mu(r, b):
                fazla = len(_kokler(b["ad"]) - _kokler(r["ad"]))    # "Tıp Fakültesi", "Tıp Fakültesi Dekanlığı"ndan iyidir
                adla.append((fazla, m, i, b["kod"], b["ad"]))
            elif (adsiz_mi(b) or (m == 0 and not _bina_degil(b["ad"]))) and m <= KONUM_SINIRI_M and alanlar[b["kod"]] >= EN_KUCUK_ADAY_M2:
                konumla.append((m, -alanlar[b["kod"]], i, b["kod"], b["ad"]))
    sonuc: dict[str, Aday] = {}
    verilen: set[str] = set()
    for neden, sirali in (("ad", sorted(adla)), ("konum", sorted(konumla))):
        for a, b, i, kod, ad in sirali:
            r = referanslar[i]["kod"]
            if r in sonuc or kod in verilen:
                continue
            verilen.add(kod)
            sonuc[r] = Aday(kod, ad, neden, round(b if neden == "ad" else a), round(alanlar[kod]))
    return sonuc


def kampus_uygun_mu(referanslar: Iterable[Satir], sinir: list[Parca]) -> bool:
    """Bu ağ binaları bu kampüse mi ait? En az yarısının noktası kampüs sınırının içindeyse evet.
    Neden? Başka bir üniversite Overture'dan kurulunca Fırat'ın 20 binası orada sorulmasın."""
    referanslar = list(referanslar)
    icerde = sum(parcalarda_mi((float(r["boylam"]), float(r["enlem"])), sinir) for r in referanslar)
    return bool(referanslar) and icerde * 2 >= len(referanslar)


# --- karar → değişiklik (Command) --------------------------------------------------------------------

def eslesme_degisikligi(referans: Satir, bina: Satir) -> Degisiklik:
    """Onaylanan eşleşme: binaya ağ binasının kodu ve bilgileri yazılır. Konum ve şekil DEĞİŞMEZ (doğru olan haritadaki),
    ağ kapsamı da değişmez. Eski değerler aynı değişiklikte saklanır (geri_alma_degisikligi).
    Örnek: eslesme_degisikligi(VET, B177) → Degisiklik("guncelle", "B177", {"kod": "VET", "ad": "Veteriner Fakültesi",
           …, "ad_kaynagi": "onaylı eşleşme", "eslesme_oncesi": '{"kod": "B177", …}'})"""
    oncesi = {a: bina.get(a, "") for a in ("kod", *YAZILAN_ALANLAR, "ad_kaynagi")}
    return Degisiklik("guncelle", bina["kod"], {
        "kod": referans["kod"], **{a: referans[a] for a in YAZILAN_ALANLAR}, "ad_kaynagi": AD_ONAYLI,
        ONCEKI_DEGER: json.dumps(oncesi, ensure_ascii=False)})


def geri_alma_degisikligi(kod: str, oncesi: str) -> Degisiklik:
    """eslesme_degisikligi'nin tersi; oncesi: saklanan JSON. Saklanan kayıt da silinir (None = sütunu kaldır)."""
    return Degisiklik("guncelle", kod, {**json.loads(oncesi), ONCEKI_DEGER: None})
