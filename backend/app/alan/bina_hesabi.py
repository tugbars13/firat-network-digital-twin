"""Binanın hesaplanan sütunları: K1–K5 (+ K7 nedeni) ve cihaz/bağlantılardan sayılan değerler.

Neden var? (karar H2-K3, ADR-019) topoloji.csv'nin 23 sütunundan 12'si kullanıcının girdiği değil,
başka değerlerden TÜRETİLEN sütunlardır. Bunlar veritabanında saklanırsa bayatlar: bir AP eklenince
'ap', bir yedek hat çekilince 'yedek' sütunu kendiliğinden değişmez. Bu yüzden saklanmaz; her okumada
(SqlDeposu, dışa aktarma) buradan hesaplanır. Tek doğruluk kaynağı: kullanıcı girdisi + cihazlar + bağlantılar.

Üç grup:
  K1–K4 (kullanıcı sayısından):  eszamanli, cihaz, kablolu, port      → kural_degerleri
  Sayılan (cihaz/bağlantıdan):    ap, sw, birincil(_m), yedek(_m)      → hesaplanan_sutunlar
  Kuraldan metin:                 kural_yedek (K7), deger_turu
Ek olarak (yalnız API'de, CSV'de yok): ap_onerilen, sw_onerilen = K2/K5 hedefi.

Formüller scripts/topoloji_uret.py (Fırat üreticisi) ve doğrulayıcının T11/T12 testleriyle BİREBİR
aynıdır; içe aktarma her Fırat binası için "CSV'deki değer = burada hesaplanan" olduğunu denetler.
Elle değer (deger_turu "manuel: ..."; Fırat'ta yalnız BIDB: ap 6, kablolu 60, sw 2) kuralın yerine geçer.

Saf Python; değerler CSV'deki gibi METİN döner (dışa aktarılan dosya bayt bayt aynı olsun diye).
"""
import math
from typing import Any

from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.graf import Ctx, uplinks
from backend.app.alan.bina_turu import VERI_MERKEZI_TURU  # noqa: F401  (tek kaynak bina_turu.py; eski importlar için)
from backend.app.alan.kampus_ayarlari import KampusAyarlari

# Saklanmayan, okumada hesaplanan topoloji.csv sütunları
HESAPLANAN_SUTUNLAR = ("eszamanli", "cihaz", "ap", "kablolu", "port", "sw", "birincil", "birincil_m",
                       "yedek", "yedek_m", "kural_yedek", "deger_turu")
# Elle girilebilen (kuralın yerine geçen) değerler ve deger_turu metnindeki sıra
ELLE_GIRILEBILIR = ("ap", "kablolu", "sw")
_KURAL_SIRASI = ("eszamanli", "cihaz", "ap", "kablolu", "port", "sw")
VERI_MERKEZI_METNI = "—"            # veri merkezinin bina hattı yok (çekirdeğe doğrudan bağlı)
KENDI_BINASI = "Kendi binası (dağıtım burada)"
SW_TURLERI = ("ACCESS", "SERVER_SWITCH")   # T11: binanın switch sayısı = erişim + sunucu switch'i


def binlik(n: int) -> str:
    """1500 → '1.500' (Türkçe binlik ayıracı; kural_yedek metni ve kural ipuçları, alan/kurallar.py)."""
    return f"{n:,}".replace(",", ".")


def kural_degerleri(kullanici: int, kat: int, elle: dict[str, int] | None, ayar: KampusAyarlari) -> dict[str, int]:
    """K1–K5: kullanıcı ve kat sayısından tasarım değerleri (elle değer varsa o kullanılır).

    K1  eszamanli   = ⌈kullanıcı × eşzamanlı oran⌉
    K1b cihaz       = ⌈eşzamanlı × cihaz çarpanı⌉          (eşzamanlı kablosuz cihaz)
    K2  ap_onerilen = max(⌈cihaz / AP başına cihaz⌉, kat)   (her katta en az bir AP)
    K3  kablolu     = ⌈kullanıcı × kablolu oran⌉
    K4  port        = ⌈(ap_onerilen + kablolu) × büyüme payı⌉
    K5  sw_onerilen = max(kat, ⌈port / switch portu⌉)       (her katta en az bir switch)

    Örnek (MUH, Fırat ayarları): kural_degerleri(2200, 5, None, KampusAyarlari())
          → eszamanli 1320, cihaz 1584, ap_onerilen 64, kablolu 330, port 473, sw_onerilen 10
    """
    elle = elle or {}
    esz = math.ceil(kullanici * ayar.eszamanli_oran)
    cihaz = math.ceil(esz * ayar.cihaz_carpani)
    ap = elle.get("ap", max(math.ceil(cihaz / ayar.ap_basina_cihaz), kat))
    kablolu = elle.get("kablolu", math.ceil(kullanici * ayar.kablolu_oran))
    port = math.ceil((ap + kablolu) * ayar.buyume_payi)
    sw = elle.get("sw", max(kat, math.ceil(port / ayar.switch_port)))
    return dict(eszamanli=esz, cihaz=cihaz, ap_onerilen=ap, kablolu=kablolu, port=port, sw_onerilen=sw)


def kural_yedek_metni(kullanici: int, kritik: bool, veri_merkezi_mi: bool, ayar: KampusAyarlari) -> str:
    """K7 nedeni: yedek hat neden gerekli / gereksiz (topoloji_uret.py ile aynı metinler)."""
    if veri_merkezi_mi:
        return "Çekirdek katmanı"
    esik = binlik(ayar.yedek_hat_esigi)
    if kullanici >= ayar.yedek_hat_esigi:
        return f"kullanıcı ≥ {esik}"
    if kritik:
        return "kritik hizmet"
    return f"kullanıcı < {esik}, kritik değil"


def yedek_gerekli_mi(kullanici: int, kritik: bool, ayar: KampusAyarlari) -> bool:
    """K7: tepe kullanıcı ≥ eşik ya da kritik hizmet → ikinci (yedek) bina hattı gerekir."""
    return kullanici >= ayar.yedek_hat_esigi or kritik


def deger_turu_metni(elle: dict[str, int] | None) -> str:
    """'hesaplanan' ya da 'manuel: ap, kablolu, sw | hesaplanan: eszamanli, cihaz, port' (BIDB)."""
    if not elle:
        return "hesaplanan"
    manuel = [k for k in _KURAL_SIRASI if k in elle]
    return f"manuel: {', '.join(manuel)} | hesaplanan: {', '.join(k for k in _KURAL_SIRASI if k not in elle)}"


def elle_degerleri_ayikla(satir: Satir) -> dict[str, int] | None:
    """İçe aktarma: deger_turu 'manuel: ap, kablolu, sw | ...' ise o sütunların CSV değerlerini döndürür."""
    metin = satir.get("deger_turu", "")
    if not metin.startswith("manuel:"):
        return None
    adlar = [a.strip() for a in metin.split("|")[0].removeprefix("manuel:").split(",") if a.strip()]
    bilinmeyen = [a for a in adlar if a not in ELLE_GIRILEBILIR]
    if bilinmeyen:
        raise ValueError(f"elle girilemeyen alan: {bilinmeyen} (yalnız {list(ELLE_GIRILEBILIR)})")
    return {a: int(satir[a]) for a in adlar}


def hesaplanan_sutunlar(binalar: list[Satir], elle_degerler: dict[str, dict[str, int] | None],
                        cihazlar: list[Satir], baglantilar: list[Satir], veri_merkezi: str | None,
                        ayar: KampusAyarlari) -> dict[str, dict[str, Any]]:
    """Her bina için hesaplanan sütunlar (metin) + ap_onerilen/sw_onerilen (sayı).

    binalar: en az kod, kat, kullanici, kritik, bolge alanları olan satırlar (saklanan değerler).
    elle_degerler: bina kodu → elle değerler (yoksa None). veri_merkezi: veri merkezi binasının kodu.

    Sayılanlar:
      ap / sw   : binadaki AP / (erişim + sunucu) switch sayısı (T11 ile aynı tanım)
      birincil  : birincil BUILDING_UPLINK'in hedefi "{cihaz} ({hedefin binasının bölgesi})";
                  hedef aynı binadaysa "Kendi binası (dağıtım burada)"; hat yoksa "Yok"
      *_m       : o hattın fiber uzunluğu (bina içi hatta boş → 0)
      yedek     : BACKUP hattı aynı biçimde; yoksa "Yok". Veri merkezinde ikisi de "—", 0.
    """
    bolge = {b["kod"]: b.get("bolge", "") for b in binalar}
    cihaz_binasi = {d["device_id"]: d["building_id"] for d in cihazlar}
    ap_say = {b["kod"]: 0 for b in binalar}
    sw_say = dict(ap_say)
    for d in cihazlar:
        if d["building_id"] in ap_say:
            if d["device_type"] == "AP":
                ap_say[d["building_id"]] += 1
            elif d["device_type"] in SW_TURLERI:
                sw_say[d["building_id"]] += 1
    birincil, yedek = uplinks(Ctx(binalar, cihazlar, baglantilar))

    def hat(kod: str, l: Satir | None) -> tuple[str, int]:
        if l is None:
            return "Yok", 0
        hedef_bina = cihaz_binasi.get(l["target_device"])
        metin = KENDI_BINASI if hedef_bina == kod else f"{l['target_device']} ({bolge.get(hedef_bina, '')})"
        return metin, int(l["fiber_length_m"] or 0)

    sonuc = {}
    for b in binalar:
        kod, kul, kat = b["kod"], int(b["kullanici"]), int(b["kat"])
        kritik = str(b.get("kritik")) == "True"
        elle = elle_degerler.get(kod)
        k = kural_degerleri(kul, kat, elle, ayar)
        vm = kod == veri_merkezi
        (bm_metin, bm), (ym_metin, ym) = (((VERI_MERKEZI_METNI, 0), (VERI_MERKEZI_METNI, 0)) if vm
                                          else (hat(kod, birincil.get(kod)), hat(kod, yedek.get(kod))))
        sonuc[kod] = {
            "eszamanli": str(k["eszamanli"]), "cihaz": str(k["cihaz"]), "ap": str(ap_say[kod]),
            "kablolu": str(k["kablolu"]), "port": str(k["port"]), "sw": str(sw_say[kod]),
            "birincil": bm_metin, "birincil_m": str(bm), "yedek": ym_metin, "yedek_m": str(ym),
            "kural_yedek": kural_yedek_metni(kul, kritik, vm, ayar), "deger_turu": deger_turu_metni(elle),
            "ap_onerilen": k["ap_onerilen"], "sw_onerilen": k["sw_onerilen"],
        }
    return sonuc


def binalari_yenile(binalar: list[Satir], hesap: dict[str, dict[str, Any]]) -> list[Satir]:
    """Bina satırlarının 12 hesaplanan sütununu 'hesap'taki (hesaplanan_sutunlar çıktısı) değerlerle
    YENİ satırlara yazar; hesabı olmayan satır olduğu gibi kalır. ap_onerilen/sw_onerilen satıra
    yazılmaz (CSV'de yok).

    Neden? (H2 2b) Bir yazmada "sonra" modeli bellekte kurulur; satırlardaki eszamanli/cihaz/kablolu
    önceki durumdan kalırsa, kullanıcı sayısı değişen binanın 20:1 hesabı (alan/kapasite.py bu
    sütunları okur) eski değerle yapılır ve yanıttaki özet yanlış olur. SqlDeposu okumada aynı
    hesabı yaptığı için yenilenmiş satır = kaydettikten sonra veritabanından okunacak satır.
    """
    return [{**b, **{s: hesap[b["kod"]][s] for s in HESAPLANAN_SUTUNLAR}} if b["kod"] in hesap else b
            for b in binalar]
