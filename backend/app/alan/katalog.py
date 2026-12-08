"""Cihaz kataloğu: yeni model kaydı, katalog kuralları ve kullanım sayısı (H3 P7a, ADR-033).

Katalog modüler cihaz listesidir: switch/AP modelleri (port sayısı, hız, fiyat) koda dokunmadan eklenir.
Bu modül yalnız EKLEMEYİ bilir; düzenleme ve silme yoktur (ADR-033: genel bir modeli değiştirmek onu kullanan
bütün kampüsleri, korunan örnek kampüs dahil, dolaylı olarak değiştirirdi; gelecek çalışma).

Kurallar topoloji kurallarıyla aynı sözleşmededir (alan/kurallar.py: Kural, Strategy deseni): kod, kural_adi,
seviye, denetle(), ipucu(). Ayrı bir listede (KATALOG_KURALLARI) durur, çünkü yalnız katalog yazmasında çalışır;
topoloji yazmalarını ve /uyarilar'ı etkilemez. Her bulgu, formda altında gösterileceği alanı da taşır (Bulgu.alan).

Fiyatlar her zaman "Kasım 2026 tasarım varsayımı"dır (değişmez kural 2): istemci fiyat kaynağı gönderemez.
"""
import re
from collections import Counter
from collections.abc import Iterable
from typing import Any

from backend.app.alan.cihaz_onerisi import CIHAZ_TURLERI, KATMAN
from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.kurallar import Bulgu, Seviye

FIYAT_KAYNAGI = "Kasım 2026 tasarım varsayımı"
SWITCH_TURLERI = tuple(t for t in CIHAZ_TURLERI if t != "AP")


def model_anahtari(ad: str) -> str:
    """Aynı model mi? Büyük/küçük harf ve fazla boşluk farkı sayılmaz ('ERİŞİM  switch' = 'erişim switch').
    Neden? Veritabanındaki benzersizlik birebir metne bakar; kullanıcı için ikisi aynı modeldir.
    Türkçe i: Python'un casefold'u 'İ'yi 'i̇' (i + birleşik nokta) yapar ve Türkçe 'I → ı' kuralını bilmez; model
    adlarında Türkçe ve İngilizce sözcükler karışık olduğu için ('ERİŞİM SWITCH') dört i harfi (I, İ, ı, i) aynı
    sayılır. Bedeli: yalnız i/ı farkıyla ayrılan iki ad aynı sayılır; model adlarında bu ayrım beklenmez."""
    tek_i = (ad or "").translate(str.maketrans({"İ": "i", "I": "i", "ı": "i"}))
    return re.sub(r"\s+", " ", tek_i.strip()).casefold()


def yeni_katalog_kaydi(veri: dict[str, Any]) -> dict[str, Any]:
    """İstek gövdesi → katalog kaydı (alan biçimi, katalog_kaydi ile aynı anahtarlar). Değerler DENETLENMEZ,
    yalnız biçimlenir (adın boşlukları kırpılır, uplink yoksa hızı boş); denetim kuralların işidir.
    Fiyat kaynağı ve para birimi istemciden alınmaz."""
    uplink = int(veri.get("uplink_sayisi") or 0)
    return {
        "model": re.sub(r"\s+", " ", str(veri.get("model") or "").strip()),
        "tur": str(veri.get("tur") or "").strip().upper(),
        "port_sayisi": veri.get("port_sayisi"),
        "port_hizi_gbps": veri.get("port_hizi_gbps"),
        "uplink_sayisi": uplink,
        "uplink_hizi_gbps": veri.get("uplink_hizi_gbps") if uplink else None,
        "birim_fiyat": veri.get("birim_fiyat"),
        "para_birimi": "TRY",
        "fiyat_kaynagi": FIYAT_KAYNAGI,
        "genel": False,
    }


def kullanim_sayilari(katalog: Iterable[dict[str, Any]], cihazlar: Iterable[Satir],
                      cihaz_modelleri: dict[str, str]) -> dict[str, int]:
    """Model adı → bu kampüste o modeldeki cihaz sayısı. Cihazın modeli: kayıtlı model, yoksa türünün varsayılanı
    (katalogda o türün ilk kaydı; AgModeli.cihaz_modeli ile aynı tanım). Neden varsayılan da sayılır? CSV deposunda
    model sütunu yok; içe aktarma da modelsiz cihaza türün varsayılanını yazar. Böylece CSV ve SQL aynı sayıyı verir.
    Örnek (Fırat): Erişim switch 109, AP 617; hiç kullanılmayan model 0 (listede yine yer alır)."""
    katalog = list(katalog)
    varsayilan: dict[str, str] = {}
    for k in katalog:
        varsayilan.setdefault(k["tur"], k["model"])
    sayac = Counter(cihaz_modelleri.get(c["device_id"]) or varsayilan.get(c["device_type"]) for c in cihazlar)
    return {k["model"]: sayac.get(k["model"], 0) for k in katalog}


# --- katalog kuralları (Strategy; alan/kurallar.py ile aynı sözleşme) ------------------------------------------

def _sayi(x: Any) -> float | None:
    try:
        return None if x is None or isinstance(x, bool) else float(x)
    except (TypeError, ValueError):
        return None


class _KatalogKurali:
    """Ortak gövde: 'sonra' kataloğun her satırına satir_denetle uygulanır. Var olan (tohum) modeller kuralları
    zaten sağlar; yeni_bulgular önce/sonra farkını aldığı için yalnız yeni modelin bulguları döner."""
    kod: str
    kural_adi: str
    seviye = Seviye.GECERSIZ

    def satir_denetle(self, k: dict[str, Any]) -> list[tuple[str, str]]:   # [(alan, mesaj)]
        raise NotImplementedError

    def denetle(self, once, sonra, degisiklikler):
        return [Bulgu(self.kod, self.seviye, f"{k['model'] or '(adsız)'}: {mesaj}", k["model"], alan=alan)
                for k in sonra.katalog for alan, mesaj in self.satir_denetle(k)]


class KatalogModelAdi(_KatalogKurali):
    """Model adı boş olamaz: katalogda model adla seçilir (cihaz formu, içe aktarma)."""
    kod, kural_adi = "katalog-model-adi", "Model adı boş"

    def satir_denetle(self, k):
        return [] if k["model"] else [("model", "model adı boş olamaz")]

    def ipucu(self, model):
        return ("Modele ayırt edici, genel bir ad verin: tür, port sayısı ve uplink hızı yeterli "
                "(ör. \"48 port erişim switch'i, 10G uplink\"). Marka ve gerçek ürün adı kullanmayın.")


class KatalogTuru(_KatalogKurali):
    """Tür, analizin tanıdığı cihaz türlerinden biri olmalı (alan/cihaz_onerisi.py: CIHAZ_TURLERI). Başka bir tür
    analizde (katman, etki, port doluluğu) karşılıksız kalırdı."""
    kod, kural_adi = "katalog-tur", "Bilinmeyen cihaz türü"

    def satir_denetle(self, k):
        if k["tur"] in CIHAZ_TURLERI:
            return []
        return [("tur", f"tür '{k['tur']}' tanınmıyor (geçerli: {', '.join(CIHAZ_TURLERI)})")]

    def ipucu(self, model):
        return "Türü listeden seçin: " + ", ".join(f"{t} ({KATMAN[t].lower()})" for t in CIHAZ_TURLERI) + "."


class KatalogPortSayisi(_KatalogKurali):
    """Port sayıları tam sayı ve negatif olamaz; switch'in en az bir erişim portu olur. AP'nin erişim portu yoktur
    (tohumdaki AP: 0 port + 1 uplink), ama her modelin en az bir portu (erişim + uplink) olmalı: portsuz cihaz
    ağa bağlanamaz."""
    kod, kural_adi = "katalog-port", "Port sayısı geçersiz"

    def satir_denetle(self, k):
        port, uplink = _sayi(k["port_sayisi"]), _sayi(k["uplink_sayisi"])
        if port is None or port != int(port) or port < 0:
            return [("port_sayisi", "port sayısı 0 ya da pozitif bir tam sayı olmalı")]
        if uplink is None or uplink != int(uplink) or uplink < 0:
            return [("uplink_sayisi", "uplink sayısı 0 ya da pozitif bir tam sayı olmalı")]
        if k["tur"] in SWITCH_TURLERI and port < 1:
            return [("port_sayisi", "switch'in en az bir erişim portu olmalı")]
        if port + uplink < 1:
            return [("uplink_sayisi", "modelin hiç portu yok (erişim + uplink en az 1 olmalı)")]
        return []

    def ipucu(self, model):
        return ("Switch için erişim portu sayısını pozitif girin; AP'de erişim portu 0 olabilir ama en az bir "
                "uplink gerekir. Sayılar tam sayıdır.")


class KatalogHiz(_KatalogKurali):
    """Port hızı pozitif olmalı; uplink varsa uplink hızı da verilmeli ve pozitif olmalı. Hız kapasite hesabına
    (20:1) ve kablo türü seçimine girer; 0 ya da eksik hız bu hesapları anlamsız kılar."""
    kod, kural_adi = "katalog-hiz", "Hız geçersiz"

    def satir_denetle(self, k):
        hiz = _sayi(k["port_hizi_gbps"])
        if hiz is None or hiz <= 0:
            return [("port_hizi_gbps", "port hızı pozitif olmalı (Gbps)")]
        if (_sayi(k["uplink_sayisi"]) or 0) > 0:
            uhiz = _sayi(k["uplink_hizi_gbps"])
            if uhiz is None or uhiz <= 0:
                return [("uplink_hizi_gbps", "uplink varsa uplink hızı pozitif olmalı (Gbps)")]
        return []

    def ipucu(self, model):
        return ("Hızları Gbps cinsinden pozitif girin (ör. erişim portu 1, uplink 10). Uplink sayısı 0 ise "
                "uplink hızını boş bırakın.")


class KatalogFiyat(_KatalogKurali):
    """Birim fiyat verilmeli ve negatif olamaz (0 olabilir: ör. elde bulunan cihaz). Fiyat maliyet tahmininde
    kullanılır (H4) ve her zaman tasarım varsayımıdır."""
    kod, kural_adi = "katalog-fiyat", "Fiyat geçersiz"

    def satir_denetle(self, k):
        fiyat = _sayi(k["birim_fiyat"])
        return [] if fiyat is not None and fiyat >= 0 else [("birim_fiyat", "birim fiyat 0 ya da pozitif olmalı (TL)")]

    def ipucu(self, model):
        return (f"Birim fiyatı TL olarak girin (0 ya da pozitif). Fiyat ölçüm değil, {FIYAT_KAYNAGI.lower()} "
                "olarak kaydedilir.")


class KatalogModelTekrari(_KatalogKurali):
    """Aynı adda ikinci model olamaz (genel ya da bu kampüse özel; büyük/küçük harf ve boşluk farkı sayılmaz) →
    CAKISMA (409): istek kendi başına doğru, ama katalogda zaten var. Model adla seçildiği için iki aynı ad
    hangisinin kastedildiğini belirsiz bırakırdı."""
    kod, kural_adi = "katalog-model-tekrari", "Aynı adda model var"
    seviye = Seviye.CAKISMA

    def denetle(self, once, sonra, degisiklikler):
        # Yalnız SONRA gelen kopya işaretlenir (yeni model katalogun sonuna eklenir): tek istek, tek hata.
        ilk: dict[str, str] = {}
        bulgular = []
        for k in sonra.katalog:
            anahtar = model_anahtari(k["model"])
            if not anahtar:
                continue
            if anahtar in ilk:
                bulgular.append(Bulgu(self.kod, self.seviye, f"{k['model']}: katalogda bu adda bir model zaten var "
                                      f"('{ilk[anahtar]}')", k["model"], alan="model"))
            else:
                ilk[anahtar] = k["model"]
        return bulgular

    def ipucu(self, model):
        return ("Var olan modeli kullanın ya da yeni modele ayırt edici bir ad verin (ör. port sayısını ve uplink "
                "hızını ada ekleyin).")


KATALOG_KURALLARI = (KatalogModelAdi(), KatalogTuru(), KatalogPortSayisi(), KatalogHiz(), KatalogFiyat(),
                     KatalogModelTekrari())
