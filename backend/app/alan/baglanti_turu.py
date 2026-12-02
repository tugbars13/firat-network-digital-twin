"""Bağlantı türü, yönü ve hızı uç cihazların türünden çıkarılır (H2-K4); birincil/yedek rolü (H2 4a).

Neden kullanıcı seçmiyor? (H2-K4) Mantıksal ekranda iki cihaz arasına kablo çekilir; türü ağın
hiyerarşisi belirler (AP → erişim switch'i = AP_ACCESS ...). Kullanıcı seçseydi "çekirdekten AP'ye
DIST_CORE" gibi tutarsız kayıtlar mümkün olurdu.

Tablo (Fırat A ve Senaryo B'deki 763 hattın hepsinden çıkarıldı, 2 Aralık; ACCESS → CORE eklendi):
    kaynak (alt katman) → hedef (üst katman)   tür                 hız (Gbps)            bina
    AP → ACCESS | SERVER_SWITCH               AP_ACCESS            1                     yalnız içi (bakır)
    ACCESS ↔ ACCESS                           ACCESS_RING          10                    yalnız içi
    ACCESS → DISTRIBUTION                     BUILDING_UPLINK      bina_hatti_gbps (K8)  içi/arası
    ACCESS → CORE                             BUILDING_UPLINK      bina_hatti_gbps (K8)  içi/arası  (collapsed core; 2 Aralık)
    DISTRIBUTION → CORE                       DIST_CORE            dagitim_cekirdek (K8) içi/arası
    SERVER_SWITCH → CORE                      SERVER_UPLINK        10                    içi/arası
    CORE ↔ CORE                               CORE_INTERCONNECT    40                    içi/arası
Tabloda olmayan her eşleşme "tanımsız bağlantı türü"dür → 422 (HATA = fiziken imkânsız ya da tutarsız).
Farklı binalardaki iki erişim switch'i (erişim katmanı transit) danışmana soruldu; onaylanırsa 422 yerine
UYARI olacak (uplinks() ve capacity_ext uyarlanarak; plan bölüm 12, H2-K4).

Üst hat grubu: birincil/yedek rolü bir GRUP içinde anlamlıdır; grupta en fazla bir PRIMARY ve bir BACKUP:
    BUILDING_UPLINK          → kaynağın BİNASI   (alan/graf.py: uplinks ile aynı tanım)
    DIST_CORE, SERVER_UPLINK → kaynak CİHAZ      (dağıtım/sunucu switch'inin iki çekirdek hattı)
"""
from dataclasses import dataclass

from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.kampus_ayarlari import KampusAyarlari

UST_HAT_TURLERI = ("BUILDING_UPLINK", "DIST_CORE", "SERVER_UPLINK")


@dataclass(frozen=True)
class BaglantiTuru:
    tur: str
    kaynak: str          # cihaz kodu (alt katman)
    hedef: str           # cihaz kodu (üst katman)
    hiz_gbps: str        # links.csv biçiminde metin

    @property
    def ust_hat_mi(self) -> bool:
        return self.tur in UST_HAT_TURLERI


# (kaynak türü, hedef türü) → (bağlantı türü, hız ya da ayar alanı adı, yalnız bina içi mi)
_TABLO: dict[tuple[str, str], tuple[str, int | str, bool]] = {
    ("AP", "ACCESS"): ("AP_ACCESS", 1, True),
    ("AP", "SERVER_SWITCH"): ("AP_ACCESS", 1, True),
    ("ACCESS", "ACCESS"): ("ACCESS_RING", 10, True),
    ("ACCESS", "DISTRIBUTION"): ("BUILDING_UPLINK", "bina_hatti_gbps", False),
    ("ACCESS", "CORE"): ("BUILDING_UPLINK", "bina_hatti_gbps", False),
    ("DISTRIBUTION", "CORE"): ("DIST_CORE", "dagitim_cekirdek_gbps", False),
    ("SERVER_SWITCH", "CORE"): ("SERVER_UPLINK", 10, False),
    ("CORE", "CORE"): ("CORE_INTERCONNECT", 40, False),
}


def baglanti_turu_bul(a: Satir, b: Satir, ayar: KampusAyarlari) -> BaglantiTuru:
    """İki cihaz satırından bağlantı türü, yönü (kaynak = alt katman) ve hızı.
    Aynı türdeki iki cihazda (halka, çekirdek arası) verilen sıra korunur.

    Örnek: baglanti_turu_bul(MUH-AP001, MUH-AS01) → BaglantiTuru("AP_ACCESS", "MUH-AP001", "MUH-AS01", "1")
    Tanımsız eşleşmede ValueError (servis 422'ye çevirir); mesaj nedenini söyler.
    """
    for kaynak, hedef in ((a, b), (b, a)):
        kayit = _TABLO.get((kaynak["device_type"], hedef["device_type"]))
        if kayit is None:
            continue
        tur, hiz, yalniz_ici = kayit
        if yalniz_ici and kaynak["building_id"] != hedef["building_id"]:
            if tur == "ACCESS_RING":
                raise ValueError(f"tanımsız bağlantı türü: farklı binalardaki iki erişim switch'i ({a['device_id']}, "
                                 f"{b['device_id']}) bağlanamaz (erişim katmanı transit; danışman kararı bekleniyor, H2-K4)")
            raise ValueError(f"tanımsız bağlantı türü: {tur} yalnız bina içinde olur (bakır kablo); "
                             f"{a['device_id']} ve {b['device_id']} farklı binalarda")
        hiz_degeri = getattr(ayar, hiz) if isinstance(hiz, str) else hiz
        return BaglantiTuru(tur, kaynak["device_id"], hedef["device_id"], str(hiz_degeri))
    raise ValueError(f"tanımsız bağlantı türü: {a['device_type']} ({a['device_id']}) ile {b['device_type']} "
                     f"({b['device_id']}) arasında kablo tanımlı değil")


def ust_hat_grubu(l: Satir, cihaz_binasi: dict[str, str]) -> tuple[str, str] | None:
    """Hattın üst hat grubu (tür, anahtar); üst hat değilse None.
    BUILDING_UPLINK → (tür, kaynağın binası); DIST_CORE / SERVER_UPLINK → (tür, kaynak cihaz)."""
    if l["link_type"] == "BUILDING_UPLINK":
        return l["link_type"], cihaz_binasi.get(l["source_device"], "")
    if l["link_type"] in ("DIST_CORE", "SERVER_UPLINK"):
        return l["link_type"], l["source_device"]
    return None


def gruptaki_roller(baglantilar: list[Satir], cihaz_binasi: dict[str, str], grup: tuple[str, str],
                    haric: str | None = None) -> dict[str, list[str]]:
    """Gruptaki hatlar role göre: {"PRIMARY": [kodlar], "BACKUP": [kodlar]} ('haric' kodu sayılmaz)."""
    roller: dict[str, list[str]] = {"PRIMARY": [], "BACKUP": []}
    for l in baglantilar:
        if l["link_id"] != haric and ust_hat_grubu(l, cihaz_binasi) == grup:
            roller.setdefault(l["primary_or_backup"], []).append(l["link_id"])
    return roller


def eksik_rol(roller: dict[str, list[str]]) -> str | None:
    """Yeni üst hattın rolü: EKSİK olana göre (2 Aralık kararı). Hiç yoksa ya da yalnız BACKUP varsa
    (ör. birincil silinmiş) PRIMARY; yalnız PRIMARY varsa BACKUP; ikisi de varsa None (servis 409)."""
    if not roller["PRIMARY"]:
        return "PRIMARY"
    if not roller["BACKUP"]:
        return "BACKUP"
    return None
