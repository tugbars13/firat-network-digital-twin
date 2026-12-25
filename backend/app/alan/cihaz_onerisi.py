"""Yeni cihaz için kod, ad ve yönetim IP'si önerisi (H2 3a; plan bölüm 5: "kod ve yönetim IP otomatik önerilir").

Neden var? Mantıksal ekranda katalogdan bir model binaya bırakılınca (H3) kullanıcıdan kod ve IP
istenmez; sistem Fırat verisindeki adlandırma ve adres planına uyan bir öneri üretir. Böylece yeni
cihazlar mevcut düzenle tutarlı kalır ve T8 (IP benzersiz) baştan sağlanır.

Fırat'taki düzen (scripts/ag_modeli_uret.py ile aynı):
    kod   : {BİNA}-{ÖNEK}{sıra}     MUH-AS01, MUH-AP001 (AP üç hane), BIDB-CS01, MUH-DS01, BIDB-SS01
    IP    : çekirdek + dağıtım       → yonetim_altyapi_agi       (10.0.0.0/24)
            erişim + sunucu switch'i → yonetim_erisim_sablonu    (10.1.{b}.0/24)
            AP                       → yonetim_ap_sablonu        (10.2.{b}.0/24)
            konut binası             → kendi blokları            (10.3.{b}.0/24, 10.4.{b}.0/24; alan/ag_profili.py)
            b = binanın IP numarası: binada zaten cihaz varsa onların ağından okunur; yoksa hiçbir
            binanın kullanmadığı en küçük numara (Fırat'ta binalar 1–20, yeni bina 21 alır).
Sıra numarası: aynı binada aynı önekteki en büyük numara + 1 (boşluk doldurulmaz; silinen bir
cihazın kodu yeniden kullanılmaz, geçmiş kayıtlarla karışmasın diye).

Saf Python; veritabanı bilmez. Ağ dolarsa (254 adres) Cakisma (409) verir.
"""
import re
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network, ip_address, ip_network

from backend.app.alan.ag_profili import KONUT_AGI, ag_bolumu
from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.hatalar import Cakisma
from backend.app.alan.kampus_ayarlari import KampusAyarlari

# Cihaz türü → kod öneki, katman (devices.csv 'layer') ve varsayılan rol (devices.csv 'role')
ONEK = {"CORE": "CS", "DISTRIBUTION": "DS", "ACCESS": "AS", "SERVER_SWITCH": "SS", "AP": "AP"}
KATMAN = {"CORE": "Çekirdek", "DISTRIBUTION": "Dağıtım", "ACCESS": "Erişim", "SERVER_SWITCH": "Veri merkezi",
          "AP": "Kablosuz"}
ROL = {"CORE": "core", "DISTRIBUTION": "distribution", "ACCESS": "access", "SERVER_SWITCH": "server", "AP": "wireless"}
CIHAZ_TURLERI = tuple(ONEK)
_HANE = {"AP": 3}             # AP üç hane (MUH-AP001), diğerleri iki
_ALTYAPI = ("CORE", "DISTRIBUTION")


@dataclass(frozen=True)
class CihazOnerisi:
    kod: str
    ad: str
    yonetim_ip: str
    katman: str
    rol: str


def sonraki_kod(cihazlar: list[Satir], bina: str, tur: str) -> tuple[str, int]:
    """('MUH-AS05', 5): binadaki aynı önekli en büyük numara + 1."""
    onek = f"{bina}-{ONEK[tur]}"
    desen = re.compile(re.escape(onek) + r"(\d+)")
    numaralar = [int(m.group(1)) for d in cihazlar if (m := desen.fullmatch(d["device_id"]))]
    n = max(numaralar, default=0) + 1
    return f"{onek}{n:0{_HANE.get(tur, 2)}d}", n


def oneri_adi(bina: Satir, tur: str, n: int) -> str:
    """Fırat'taki ad kalıpları: "Mühendislik Fakültesi erişim switch'i 3", "Batı bölgesi dağıtım switch'i"."""
    ad = bina["ad"]
    if tur == "CORE":
        return f"Çekirdek switch'i {n}"
    if tur == "DISTRIBUTION":
        return f"{bina['bolge']} bölgesi dağıtım switch'i" if bina.get("bolge") else f"{ad} dağıtım switch'i {n}"
    return {"ACCESS": f"{ad} erişim switch'i {n}", "SERVER_SWITCH": f"{ad} sunucu switch'i {n}",
            "AP": f"{ad} erişim noktası {n}"}[tur]


def _ipv4(metin: str) -> IPv4Address | None:
    try:
        ip = ip_address(metin)
    except ValueError:
        return None
    return ip if isinstance(ip, IPv4Address) else None


def _sablon_numaralari(sablon: str) -> tuple[int, dict[int, int]]:
    """Şablonun b = 0..255 ağları: (önek uzunluğu, ağın ilk adresinin üst bitleri → b).
    Neden sözlük? Her cihaz IP'si için 256 ağı tek tek denemek yerine tek bakışta b bulunur."""
    aglar = {b: ip_network(sablon.format(b=b)) for b in range(256)}
    uzunluk = aglar[0].prefixlen
    return uzunluk, {int(a.network_address) >> (32 - uzunluk): b for b, a in aglar.items()}


def bina_ip_numarasi(cihazlar: list[Satir], bina: str, ayar: KampusAyarlari) -> int:
    """Binanın IP numarası (b). Binadaki bir cihaz erişim/AP ağlarından birindeyse o numara;
    değilse hiçbir binanın kullanmadığı en küçük numara (1'den başlar)."""
    sablonlar = [_sablon_numaralari(s) for s in (ayar.yonetim_erisim_sablonu, ayar.yonetim_ap_sablonu,
                                                 KONUT_AGI.erisim_sablonu, KONUT_AGI.ap_sablonu)]
    kullanilan: dict[int, set[str]] = {}
    for d in cihazlar:
        ip = _ipv4(d.get("management_ip", ""))
        if ip is None:
            continue
        for uzunluk, numaralar in sablonlar:
            b = numaralar.get(int(ip) >> (32 - uzunluk))
            if b is not None:
                kullanilan.setdefault(b, set()).add(d["building_id"])
    kendi = sorted(b for b, binalar in kullanilan.items() if bina in binalar)
    if kendi:
        return kendi[0]
    return next(b for b in range(1, 256) if b not in kullanilan)


def ilk_bos_adres(ag: IPv4Network, cihazlar: list[Satir]) -> str:
    """Ağdaki, kampüste kullanılmayan ilk adres. Ağ doluysa Cakisma (409)."""
    dolu = {ip for d in cihazlar if (ip := _ipv4(d.get("management_ip", ""))) is not None}
    for h in ag.hosts():
        if h not in dolu:
            return str(h)
    raise Cakisma(f"Yönetim ağı {ag} dolu; KampusAyarlari'nda başka bir ağ/şablon seçin")


def cihaz_onerisi(binalar: list[Satir], cihazlar: list[Satir], bina_kod: str, tur: str,
                  ayar: KampusAyarlari, ip_oner: bool = True) -> CihazOnerisi:
    """Binaya eklenecek 'tur' türündeki yeni cihaz için kod, ad, IP, katman ve rol önerisi.

    Örnek (Fırat): cihaz_onerisi(b, c, "MUH", "ACCESS", ayar)
        → CihazOnerisi(kod="MUH-AS11", ad="Mühendislik Fakültesi erişim switch'i 11",
                       yonetim_ip="10.1.3.11", katman="Erişim", rol="access")
    Bina yoksa KeyError değil ValueError (servis bunu 422'ye çevirir).
    ip_oner=False: kullanıcı IP'yi kendisi verdi ya da açıkça boş bıraktı (H2-K12); adres aranmaz, yonetim_ip ""
    (ağ dolu olsa bile 409 verilmez).
    """
    bina = next((b for b in binalar if b["kod"] == bina_kod), None)
    if bina is None:
        raise ValueError(f"Bina '{bina_kod}' bu kampüste yok")
    if tur not in ONEK:
        raise ValueError(f"bilinmeyen cihaz türü '{tur}' (geçerli: {', '.join(CIHAZ_TURLERI)})")
    kod, n = sonraki_kod(cihazlar, bina_kod, tur)
    if not ip_oner:
        return CihazOnerisi(kod, oneri_adi(bina, tur, n), "", KATMAN[tur], ROL[tur])
    if tur in _ALTYAPI:
        ag = ip_network(ayar.yonetim_altyapi_agi)
    else:
        b = bina_ip_numarasi(cihazlar, bina_kod, ayar)
        bolum = ag_bolumu(bina["ad"])          # konut: sonradan eklenen cihaz da ayrı blokta kalsın (ADR-044 ek 1)
        erisim, ap = (bolum.erisim_sablonu, bolum.ap_sablonu) if bolum else (ayar.yonetim_erisim_sablonu, ayar.yonetim_ap_sablonu)
        ag = ip_network((ap if tur == "AP" else erisim).format(b=b))
    return CihazOnerisi(kod, oneri_adi(bina, tur, n), ilk_bos_adres(ag, cihazlar), KATMAN[tur], ROL[tur])
