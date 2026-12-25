"""Ağ profili: bina adından "bu bina ağa nasıl bağlanır?" kararı (ADR-044, 25 Aralık).

Neden var? K1–K9 bir fakülteyi iyi boyutlandırır, ama kafeye kat başına 48 portlu switch, santrala da Wi-Fi vermek
anlamsızdır. Park ya da ayrı kurum olan okul ise hiç bağlanmaz. Bu kararlar koda dağılmasın diye TEK TABLODADIR:
yeni bir tür = PROFILLER'e bir satır. Her satır bir stratejidir (Strategy): kendi kelimeleri, katsayısı, donanım kuralı.

Tablonun SIRASI önemlidir, ilk eşleşen kazanır: "Rektörlük Konutu" 'konut' ile konut olur,
"Mühendislik Kampüsü Yemekhanesi" önce 'yemekhane' ile sosyal olur. Eşleşmeyen ad None döner ("?"): sessizce
bağlanmaz, ağ yöneticisi karar verir.

Bütün katsayılar TASARIM VARSAYIMIDIR (docs/topoloji.md); kullanıcı sayıları sentetiktir. Saf Python.
"""
import math
from collections.abc import Callable
from dataclasses import dataclass

from backend.app.alan.bina_hesabi import kural_degerleri
from backend.app.alan.bina_turu import _anahtar
from backend.app.alan.kampus_ayarlari import KampusAyarlari

SOSYAL_KABLOLU_ORANI = 0.05     # kasa, turnike, yazıcı; K3'ün %15'i (laboratuvar, ofis) burada fazla
SOSYAL_EN_AZ_KABLOLU = 2
YONETIM_KABLOLU = 4             # santralda izleme ve kontrol uçları

Donanim = Callable[[int, int, KampusAyarlari], dict[str, int]]     # (kullanıcı, kat, ayar) → K kuralı yerine geçen değerler


def _tam_ag(kullanici: int, kat: int, ayar: KampusAyarlari) -> dict[str, int]:
    """K1–K9 olduğu gibi: yerine geçen değer yok."""
    return {}


def _kucuk_ag(kullanici: int, kat: int, ayar: KampusAyarlari) -> dict[str, int]:
    """AP K2 ile; switch kat başına değil, port ihtiyacı kadar (çoğunlukla 1)."""
    kablolu = max(SOSYAL_EN_AZ_KABLOLU, math.ceil(kullanici * SOSYAL_KABLOLU_ORANI))
    k = kural_degerleri(kullanici, kat, {"kablolu": kablolu}, ayar)
    return {"ap": k["ap_onerilen"], "kablolu": kablolu, "sw": math.ceil(k["port"] / ayar.switch_port)}


def _yonetim_agi(kullanici: int, kat: int, ayar: KampusAyarlari) -> dict[str, int]:
    """Yalnız yönetim switch'i, AP yok."""
    return {"ap": 0, "kablolu": YONETIM_KABLOLU, "sw": 1}


@dataclass(frozen=True)
class AgBolumu:
    """Kurumsal ağdan ayrılan bölüm: kendi VLAN'ı ve yönetim IP blokları ({b} = binanın IP numarası). Tasarım varsayımıdır;
    cihaz yapılandırması üretilmez (CLI kapsam dışı), bölüm adres planında ve panelde görünür."""
    ad: str
    vlan: int
    erisim_sablonu: str
    ap_sablonu: str


# Neden ayrı? Lojmandaki ev cihazlarını kurum yönetmez; kurumsal ağa doğrudan ulaşamamalıdır (ADR-044 ek 1).
KONUT_AGI = AgBolumu("Konut ağı (ayrı VLAN)", 300, "10.3.{b}.0/24", "10.4.{b}.0/24")


@dataclass(frozen=True)
class AgProfili:
    """ad: profil; kelimeler: ad anahtarındaki sözcük başları; m2: kullanıcı başına brüt m² (0: kullanıcı yok);
    donanim: cihaz stratejisi, None = ağa bağlanmaz; bolum: kurumsal ağdan ayrı ağ bölümü (yoksa None)."""
    ad: str
    kelimeler: tuple[str, ...]
    m2: int = 0
    donanim: Donanim | None = None
    bolum: AgBolumu | None = None

    @property
    def bagli(self) -> bool:
        return self.donanim is not None

    @property
    def hizmet(self) -> bool:
        """Sosyal, teknik ya da konut: K1–K9 yerine küçük ağ."""
        return self.donanim not in (None, _tam_ag)


PROFILLER: tuple[AgProfili, ...] = (
    AgProfili("konut", ("lojman", "konut"), 25, _kucuk_ag, KONUT_AGI),
    AgProfili("kapsam dışı: açık alan", ("park",)),
    AgProfili("kapsam dışı: ayrı kurum", ("ilkokul", "kyk")),           # MEB okulu, KYK yurdu: ağını kendi kurumu işletir
    AgProfili("teknik", ("santral", "trafo", "isi merkezi"), 0, _yonetim_agi),
    AgProfili("sosyal: yeme-içme", ("yemekhane", "kafe", "cafe", "kantin"), 8, _kucuk_ag),
    AgProfili("sosyal: konaklama, bakım", ("misafirhane", "bakimevi", "universite evi"), 25, _kucuk_ag),
    AgProfili("sosyal: spor, ibadet", ("spor salonu", "cami", "mescit"), 60, _kucuk_ag),
    AgProfili("akademik: sağlık", ("hastane", "klinig", "klinik", "morg"), 20, _tam_ag),
    AgProfili("akademik: birim, enstitü", ("enstitu", "birim", "fubap"), 20, _tam_ag),
    AgProfili("akademik: derslik, bölüm", ("fakulte", "yuksekokul", "myo", "konservatuvar", "muhendislig", "bolum"), 12, _tam_ag),
)


def profil_bul(ad: str) -> AgProfili | None:
    """Bina adı → profil; tanınmazsa None ("?"). Örnek: profil_bul("30.Yıl Cafe").ad → "sosyal: yeme-içme"."""
    metin = " " + _anahtar(ad)
    return next((p for p in PROFILLER if any(" " + k in metin for k in p.kelimeler)), None)


def ag_bolumu(ad: str) -> AgBolumu | None:
    """Binanın kurumsal ağdan ayrı bölümü; yoksa None. Örnek: ag_bolumu("Lojman").vlan → 300"""
    p = profil_bul(ad)
    return p.bolum if p else None


def hizmet_binasi_mi(ad: str, kritik: bool, yedekli: bool) -> bool:
    """Sosyal/teknik/konut, kritik olmayan ve tek hatlı bina: haritada adı yalnız yakınlaşınca görünür (ADR-044).
    Yedek hatlı olan (Fırat örneğinde 1.500 kullanıcılı Merkez Yemekhane) önemli sayılır, adı hep görünür."""
    p = profil_bul(ad)
    return bool(p and p.hizmet) and not kritik and not yedekli


def kullanici_tahmini(profil: AgProfili, alan_m2: float, kat: int) -> int:
    """Sentetik tepe kullanıcı = ⌈taban alanı × kat ÷ m²/kullanıcı⌉.
    Örnek: Makine Mühendisliği 3.472 m² × 2 kat ÷ 12 → 579."""
    return math.ceil(alan_m2 * kat / profil.m2) if profil.m2 else 0
