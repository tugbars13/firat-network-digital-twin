"""Ad eşleşmesi: ağ binalarının kodunu, haritadaki binaya verilmiş ADA bakarak atar (ADR-038 ek 2, 24 Aralık).

bina_eslesme.py'den farkı: orada program konuma da bakıp TEK aday önerir, insan haritada onaylar. Burada bina adlarını zaten
ağ yöneticisi vermiştir; konum karara girmez, kural yalnız adı okur ve kararsız kaldığı yerde atama YAPMAZ, sorar.

Karşılaştırma sözcük kökleriyledir: Türkçe karakter, büyük/küçük harf, sözcük sırası ve ekler sayılmaz.
  yüksek : ayırt edici sözcükler birebir aynı ("Idari ve Iktisadi …" = "İktisadi ve İdari …") ya da ad, kodun kendisi ("AKM")
  orta   : ağ binasının bütün sözcükleri var, en çok BİR fazlası var ("Fen-edebiyat" ⊃ "Fen") ya da biri eş anlamlı
           ("Sosyal" = "Toplum")
  sorulur: aynı düzeyde birden çok aday, ya da yalnız bir kısmı ortak ("Mühendislik Kampüsü Yemekhanesi" ~ "Merkez Yemekhane")
Fakülte aranıyorsa adda "fakülte" geçmelidir: "Makine Mühendisliği" Mühendislik Fakültesi değildir.
Düzeyler ve sınırlar tasarım varsayımıdır; yazmadan önce tabloyu insan onaylar. Saf Python.
"""
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from backend.app.alan.bina_eslesme import KOK_UZUNLUGU, ONCEKI_DEGER, YAZILAN_ALANLAR, adsiz_mi
from backend.app.alan.bina_turu import _anahtar
from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.fark import Degisiklik
from backend.app.alan.harita_kaynakli_kampus import AD_ELLE

AD_ESLESMESI_EKI = " + ad eşleşmesi"        # ad_kaynagi sonuna eklenir: "elle + ad eşleşmesi"

# Binayı ayırt etmeyen sözcükler (kökleriyle): "Dekanlık" fakültenin kendisidir, "B Blok" onun parçası
_GENEL = {"firat", "univer", "elazig", "fakult", "merkez", "bina", "binasi", "ve", "dekanl", "blok"}
_ES_ANLAMLI = {"sosyal": "toplum"}
_ZAYIF = {"biliml"}                         # tek başına yakınlık göstermez: beş fakültenin adında "Bilimleri" var


@dataclass(frozen=True)
class AdEslesmesi:
    """Bir ağ binası için bulunan bina. guven: 'yüksek' | 'orta'."""
    kod: str
    bina: str
    guven: str
    gerekce: str


@dataclass
class AdPlani:
    eslesen: list[AdEslesmesi] = field(default_factory=list)
    sorulacak: dict[str, list[str]] = field(default_factory=dict)   # ağ binası kodu → yakın adaylar (boş: hiç yok)


def _sozcukler(ad: str) -> list[str]:
    """Örnek: _sozcukler("Kültür Merkezi (AKM)") → ["kultur", "merkezi", "akm"]"""
    return re.findall(r"[a-z0-9]+", _anahtar(ad))


def _kokler(ad: str) -> set[str]:
    """Örnek: _kokler("Eğitim Fakültesi, B Blok") → {"egitim"}; tek harfler ve genel sözcükler atılır."""
    return {s[:KOK_UZUNLUGU] for s in _sozcukler(re.sub(r"\(.*?\)", " ", ad)) if len(s) > 1} - _GENEL


def _ayni(a: str, b: str) -> bool:
    """İki kök aynı sözcük mü? Ek farkı: "insan" / "insani" (kısa olan en az 5 harf)."""
    return a == b or (min(len(a), len(b)) >= 5 and (a.startswith(b) or b.startswith(a)))


def _karsilastir(referans: Satir, ad: str) -> tuple[int, str] | None:
    """(düzey, gerekçe); düzey 0 = yüksek, 1 = orta; None = eşleşmiyor."""
    aranan, bulunan = _kokler(referans["ad"]), _kokler(ad)
    # Kısaltma sayılması için kod, ağ binasının adında geçen sıradan bir sözcük olmamalı: "Fen" hem FEN hem bir sözcüktür;
    # yoksa "Fen Bilimleri Enstitüsü" Fen Fakültesi sanılırdı
    kisaltma = referans["kod"].lower()
    if kisaltma in _sozcukler(ad) and kisaltma not in _sozcukler(referans["ad"]):
        return 0, f"adında kısaltması geçiyor ({referans['kod']})"
    if ("fakult" in _anahtar(referans["ad"])) != ("fakult" in _anahtar(ad)):
        return None
    es = {k: _ES_ANLAMLI[k] for k in bulunan if k in _ES_ANLAMLI and _ES_ANLAMLI[k] in aranan}
    bulunan = {es.get(k, k) for k in bulunan}
    if not aranan or not all(any(_ayni(a, b) for b in bulunan) for a in aranan):
        return None
    fazla = [b for b in bulunan if not any(_ayni(a, b) for a in aranan)]
    if len(fazla) > 1:
        return None
    if es:
        return 1, "eş anlamlı sözcük: " + ", ".join(f"{k} = {v}" for k, v in es.items())
    return (1, f"adda fazladan sözcük var: {fazla[0]}…") if fazla else (0, "ayırt edici sözcükler aynı")


def ad_plani(referanslar: Iterable[Satir], binalar: Iterable[Satir]) -> AdPlani:
    """Ağ binalarını adlı binalarla eşler. Kampüste kodu zaten olan ağ binası atlanır; adsız bina hiç aday olmaz.
    Örnek: ad_plani([KUT "Merkez Kütüphane"], [B151 "Merkez Kütüphanesi"]).eslesen
           → [AdEslesmesi("KUT", "B151", "yüksek", "ayırt edici sözcükler aynı")]"""
    binalar = list(binalar)
    var = {b["kod"] for b in binalar}
    referanslar = [r for r in referanslar if r["kod"] not in var]
    adli = [b for b in binalar if not adsiz_mi(b)]
    plan = AdPlani()
    for r in referanslar:
        uyan = [(*s, b) for b in adli if (s := _karsilastir(r, b["ad"]))]
        duzey = min((u[0] for u in uyan), default=None)
        en_iyi = [u for u in uyan if u[0] == duzey]
        if len(en_iyi) == 1:
            _, gerekce, b = en_iyi[0]
            plan.eslesen.append(AdEslesmesi(r["kod"], b["kod"], ("yüksek", "orta")[duzey], gerekce))
        elif en_iyi:
            plan.sorulacak[r["kod"]] = [b["kod"] for *_, b in en_iyi]
        else:
            kok = _kokler(r["ad"]) - _ZAYIF
            plan.sorulacak[r["kod"]] = [b["kod"] for b in adli if kok & _kokler(b["ad"])]
    # Aynı bina iki ağ binasına uyarsa hangisi olduğuna program karar vermez
    for b in {e.bina for e in plan.eslesen}:
        cakisan = [e for e in plan.eslesen if e.bina == b]
        if len(cakisan) > 1:
            plan.eslesen = [e for e in plan.eslesen if e.bina != b]
            plan.sorulacak |= {e.kod: [b] for e in cakisan}
    return plan


def ad_degisiklikleri(referanslar: Iterable[Satir], binalar: Iterable[Satir], eslesen: Iterable[AdEslesmesi],
                      duzeltmeler: dict[str, str]) -> list[Degisiklik]:
    """Eşleşmeler + ad düzeltmeleri → bina başına TEK değişiklik. Eşleşen binaya kod, tür, kat, kullanıcı ve kritiklik ağ
    binasından gelir, ağ kapsamı açılır; AD haritadakidir (düzeltilmişse düzeltilmiş hâli). Eski değerler saklanır
    ("Geri al"). duzeltmeler: bina kodu → yeni ad.
    Örnek: ad_degisiklikleri([KUT], [B151], [AdEslesmesi("KUT", "B151", …)], {})[0].veri
           → {"kod": "KUT", "kat": "4", …, "ag_kapsaminda": "True", "ad_kaynagi": "elle + ad eşleşmesi", …}"""
    ref = {r["kod"]: r for r in referanslar}
    kodu = {e.bina: e.kod for e in eslesen}
    var = {b["kod"]: b for b in binalar}
    if yok := sorted((set(duzeltmeler) | set(kodu)) - set(var)):
        raise ValueError(f"kampüste olmayan bina: {', '.join(yok)}")
    sonuc = []
    for kod, b in var.items():
        veri = {}
        ad = duzeltmeler.get(kod, b["ad"])
        kaynak = b.get("ad_kaynagi", "")
        if ad != b["ad"]:
            veri["ad"] = ad
            kaynak = AD_ELLE
        if kod in kodu:
            r = ref[kodu[kod]]
            oncesi = {a: b.get(a, "") for a in ("kod", *YAZILAN_ALANLAR, "ad_kaynagi", "ag_kapsaminda")}
            veri |= {"kod": r["kod"], **{a: r[a] for a in YAZILAN_ALANLAR if a != "ad"}, "ag_kapsaminda": "True",
                     ONCEKI_DEGER: json.dumps(oncesi, ensure_ascii=False)}
            kaynak += AD_ESLESMESI_EKI
        if veri:
            sonuc.append(Degisiklik("guncelle", kod, {**veri, "ad_kaynagi": kaynak}))
    return sonuc
