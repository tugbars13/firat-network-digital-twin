"""CSV satırı ⇄ veritabanı kaydı eşlemesi (iki yönlü) ve sentetik tohum verisi.

Neden ayrı ve saf (veritabanı import etmeyen) bir modül?
- Eşleme, aktarımın kalbidir: "CSV'deki her sütun nereye gidiyor?" sorusunun cevabı burada,
  tek yerde yazılıdır (plan bölüm 3, kayıpsızlık ilkesi).
- İki yönlü yazıldığı için kayıpsızlık veritabanı olmadan da test edilir:
  satır → kayıt → satır, asıl satırla birebir aynı olmalıdır (test_aktarim_eslemesi.py).
  Dışa aktarma (veritabanı → CSV) ve SqlDeposu aynı ters fonksiyonu (kayittan_satira) kullanır.

Neden depo/ katmanında? (3 Aralık'ta servisler/'den taşındı) Satır ⇄ kayıt eşlemesi, verinin
depoda nasıl saklandığının ayrıntısıdır. SqlDeposu bu eşlemeyi kullanır; dosya servisler/'de
kalsaydı depo → servisler yönünde bir bağımlılık oluşurdu (katman kuralı: servisler depoyu
kullanır, tersi olmaz). Tohum verisi (katalog, kablo türleri) aynı dosyada kaldı: o da
"veritabanına ilk yazılan veri"dir ve ayrı dosya bugün bir şey kazandırmaz (YAGNI).

Kural: tabloda karşılığı olan sütun o sütuna, olmayan her sütun "ek" alanına (metin olarak,
aynen) gider. Bilinmeyen sütun da kaybolmaz, "ek"e düşer; böylece başka bir kampüsün CSV'si
fazladan sütun içerse bile veri kaybı olmaz.

Kayıtlarda bina ve cihaz referansları KOD ile tutulur (bina_kod, kaynak_kod, hedef_kod);
kodları kimliğe (id) çeviren aktarım servisidir, çünkü id'ler ancak veritabanına
yazıldıktan sonra belli olur.
"""
from decimal import Decimal, InvalidOperation
from ipaddress import IPv4Address, IPv6Address, ip_address
from typing import Any, Callable

from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.kablo_turu import kablo_turu_sec


class AktarimHatasi(ValueError):
    """Verideki bir hata (eksik bina, geçersiz sayı ...). Mesaj dosya ve satırı söyler;
    aktarım bu hatada tamamen geri alınır."""


# --- tür dönüştürücüler (metin ⇄ değer) -------------------------------------------------

def _int(m: str) -> int:
    return int(m)


def _int_bos(m: str) -> int | None:
    return None if m == "" else int(m)


def _bool(m: str) -> bool:
    if m not in ("True", "False"):
        raise ValueError(f"'True' ya da 'False' bekleniyordu, '{m}' geldi")
    return m == "True"


def _ip(m: str) -> IPv4Address | IPv6Address:
    """Yönetim IP'si: geçersizse (ör. 10.0.0.999) satır numarasıyla birlikte hata verir.
    Veritabanındaki INET türü de reddederdi, ama hangi satır olduğunu söyleyemezdi."""
    try:
        return ip_address(m)
    except ValueError:
        raise ValueError(f"geçerli bir IP adresi değil: '{m}'") from None


def _ip_bos(m: str) -> IPv4Address | IPv6Address | None:
    """Boş metin = IP'siz cihaz (H2-K12, 2 Aralık); doluysa _ip gibi denetlenir. Dışa aktarmada None → ''."""
    return None if m == "" else _ip(m)


def _ondalik(m: str) -> Decimal:
    try:
        return Decimal(m)
    except InvalidOperation:
        raise ValueError(f"sayı bekleniyordu, '{m}' geldi") from None


def _metin(d: Any) -> str:
    """Kayıt değerini CSV metnine geri çevirir. None → '', bool → 'True'/'False',
    IPv4Address/Decimal/int/float → str (Python float'ı en kısa ve birebir dönen biçimde yazar)."""
    if d is None:
        return ""
    return str(d)


# CSV sütunu → (tablo alanı, metinden değere dönüştürücü). Burada olmayan her sütun "ek"e gider.
Eslem = dict[str, tuple[str, Callable[[str], Any]]]

BINA_ESLEMI: Eslem = {
    "kod": ("kod", str), "ad": ("ad", str), "tur": ("tur", str),
    "kat": ("kat", _int), "kullanici": ("kullanici", _int),
    "yerleske": ("yerleske", str), "bolge": ("bolge", str),
    "enlem": ("enlem", float), "boylam": ("boylam", float),
    "konum_kaynagi": ("konum_kaynagi", str), "deger_turu": ("deger_turu", str),
    "kritik": ("kritik", _bool),
    # ADR-035: yalnız haritadan (OSM/Overture) kurulan kampüsün başlıklarında var; Fırat'ın topoloji.csv'sinde yok
    "ag_kapsaminda": ("ag_kapsaminda", _bool), "ad_kaynagi": ("ad_kaynagi", str),
}
CIHAZ_ESLEMI: Eslem = {
    "device_id": ("kod", str), "device_name": ("ad", str), "device_type": ("tur", str),
    "building_id": ("bina_kod", str), "management_ip": ("yonetim_ip", _ip_bos),
    "status": ("durum", str), "role": ("rol", str), "floor": ("kat", _int_bos),
}
BAGLANTI_ESLEMI: Eslem = {
    "link_id": ("kod", str), "source_device": ("kaynak_kod", str), "target_device": ("hedef_kod", str),
    "link_type": ("tur", str), "bandwidth_gbps": ("hiz_gbps", _ondalik),
    "fiber_length_m": ("uzunluk_m", _int_bos), "primary_or_backup": ("birincil_yedek", str),
    "status": ("durum", str), "length_basis": ("uzunluk_dayanagi", str), "srlg": ("srlg", str),
}


# Yeni (boş) kampüsün CSV sütun sırası: data/ klasöründeki biçim (plan bölüm 7: "biçim data/ ile
# aynıdır"). Neden gerekli? SqlDeposu satırları kampus.ek.csv_basliklari'na göre kurar; başlık
# listesi boş olursa API'den eklenen her bina/cihaz/bağlantı BOŞ sözlük olarak okunurdu.
# İçe aktarılan kampüs kendi dosyasının başlıklarını kullanmaya devam eder.
VARSAYILAN_BASLIKLAR: dict[str, list[str]] = {
    "topoloji": ["kod", "ad", "tur", "kat", "kullanici", "eszamanli", "cihaz", "ap", "kablolu", "port", "sw",
                 "yerleske", "bolge", "birincil", "birincil_m", "yedek", "yedek_m", "kural_yedek",
                 "enlem", "boylam", "konum_kaynagi", "deger_turu", "kritik"],
    "devices": ["device_id", "device_name", "device_type", "building_id", "region", "layer", "management_ip",
                "status", "synthetic_data", "role", "floor"],
    "links": ["link_id", "source_device", "target_device", "link_type", "bandwidth_gbps", "fiber_length_m",
              "primary_or_backup", "status", "synthetic_data", "length_basis", "srlg"],
}


def satirdan_kayda(satir: Satir, eslem: Eslem, dosya: str, sira: int) -> dict[str, Any]:
    """CSV satırını tablo alanlarına çevirir; eşlemede olmayan sütunlar 'ek'e gider.

    Örnek: satirdan_kayda({"device_id": "MUH-AS01", "region": "Batı", ...}, CIHAZ_ESLEMI, "devices.csv", 2)
           → {"kod": "MUH-AS01", ..., "ek": {"region": "Batı"}}
    Hatalı değerde AktarimHatasi verir (dosya adı, satır numarası ve sütun mesajda yazar).
    """
    kayit: dict[str, Any] = {}
    ek: dict[str, str] = {}
    for sutun, metin in satir.items():
        if sutun not in eslem:
            ek[sutun] = metin
            continue
        alan, cevir = eslem[sutun]
        try:
            kayit[alan] = cevir(metin)
        except ValueError as h:
            raise AktarimHatasi(f"{dosya} satır {sira}, sütun '{sutun}': {h}") from None
    kayit["ek"] = ek or None
    return kayit


def kayittan_satira(kayit: dict[str, Any], eslem: Eslem, basliklar: list[str]) -> Satir:
    """satirdan_kayda'nın tersi: kaydı, asıl CSV'nin sütun sırasıyla metin satırına çevirir."""
    ters = {sutun: alan for sutun, (alan, _) in eslem.items()}
    ek = kayit.get("ek") or {}
    return {s: (_metin(kayit.get(ters[s])) if s in ters else ek.get(s, "")) for s in basliklar}


# --- sentetik tohum: cihaz kataloğu ve kablo türleri -------------------------------------
# Hepsi SENTETİK; marka/model adı yok. Fiyatlar TL ve kaynaksızdır: "Kasım 2026 tasarım
# varsayımı" (docs/kaynaklar.md). kampus_id boş → bütün kampüslerde kullanılabilir.

FIYAT_KAYNAGI = "Kasım 2026 tasarım varsayımı"

CIHAZ_KATALOGU: list[dict[str, Any]] = [
    dict(model="Çekirdek switch 32×40G", tur="CORE", port_sayisi=32, port_hizi_gbps=Decimal(40),
         uplink_sayisi=0, uplink_hizi_gbps=None, birim_fiyat=Decimal("650000.00")),
    dict(model="Dağıtım switch 24×10G + 4×40G", tur="DISTRIBUTION", port_sayisi=24, port_hizi_gbps=Decimal(10),
         uplink_sayisi=4, uplink_hizi_gbps=Decimal(40), birim_fiyat=Decimal("280000.00")),
    dict(model="Erişim switch 48×1G + 4×10G", tur="ACCESS", port_sayisi=48, port_hizi_gbps=Decimal(1),
         uplink_sayisi=4, uplink_hizi_gbps=Decimal(10), birim_fiyat=Decimal("55000.00")),
    dict(model="Sunucu switch 48×10G + 6×40G", tur="SERVER_SWITCH", port_sayisi=48, port_hizi_gbps=Decimal(10),
         uplink_sayisi=6, uplink_hizi_gbps=Decimal(40), birim_fiyat=Decimal("320000.00")),
    dict(model="Kablosuz erişim noktası (çift bant)", tur="AP", port_sayisi=0, port_hizi_gbps=Decimal(1),
         uplink_sayisi=1, uplink_hizi_gbps=Decimal(1), birim_fiyat=Decimal("18000.00")),
]

# azami_uzunluk_m: H2-K7 / ADR-022 tasarım varsayımı (kaynak yok; docs/kaynaklar.md bölüm 5). Göç 0004 ile aynı.
KABLO_TURLERI: list[dict[str, Any]] = [
    dict(ad="Bakır Cat6 1G", ortam="bakır", hiz_gbps=Decimal(1),
         metre_fiyati=Decimal("25.00"), sabit_maliyet=Decimal("150.00"), azami_uzunluk_m=100),
    dict(ad="Çok modlu fiber OM4 10G (bina içi)", ortam="fiber", hiz_gbps=Decimal(10),
         metre_fiyati=Decimal("45.00"), sabit_maliyet=Decimal("6000.00"), azami_uzunluk_m=400),
    dict(ad="Çok modlu fiber OM4 40G (bina içi)", ortam="fiber", hiz_gbps=Decimal(40),
         metre_fiyati=Decimal("45.00"), sabit_maliyet=Decimal("24000.00"), azami_uzunluk_m=150),
    dict(ad="Tek modlu fiber OS2 10G (binalar arası)", ortam="fiber", hiz_gbps=Decimal(10),
         metre_fiyati=Decimal("60.00"), sabit_maliyet=Decimal("12000.00"), azami_uzunluk_m=10000),
    dict(ad="Tek modlu fiber OS2 40G (binalar arası)", ortam="fiber", hiz_gbps=Decimal(40),
         metre_fiyati=Decimal("60.00"), sabit_maliyet=Decimal("40000.00"), azami_uzunluk_m=10000),
]


# Kampüse özel eklenen kablo (ADR-039): genel tohumda DEĞİL, çünkü Fırat örnek kampüsünün AP kabloları Cat6'dır ve
# değişmez. Sınır: 100 m kanal = 90 m kalıcı bağlantı + 10 m ara kablo (docs/kaynaklar.md). Fiyat tasarım varsayımı.
CAT6A_POE: dict[str, Any] = dict(ad="Bakır Cat6A PoE 1G", ortam="bakır", hiz_gbps=Decimal(1),
                                 metre_fiyati=Decimal("35.00"), sabit_maliyet=Decimal("200.00"), azami_uzunluk_m=100)

# Kampüse özel küçük switch (ADR-044): sosyal ve teknik binalara 48 port fazla. Genel tohumda değil: Fırat kataloğu değişmez.
KUCUK_SWITCH: dict[str, Any] = dict(model="Erişim switch 24×1G + 4×10G", tur="ACCESS", port_sayisi=24, port_hizi_gbps=Decimal(1),
                                    uplink_sayisi=4, uplink_hizi_gbps=Decimal(10), birim_fiyat=Decimal("30000.00"),
                                    fiyat_kaynagi=FIYAT_KAYNAGI)


KATALOG_ALANLARI = ("model", "tur", "port_sayisi", "port_hizi_gbps", "uplink_sayisi", "uplink_hizi_gbps",
                    "birim_fiyat", "para_birimi", "fiyat_kaynagi")


def katalog_kaydi(k: Any) -> dict[str, Any]:
    """Katalog satırı (tablo nesnesi ya da tohum sözlüğü) → API/alan biçimi. Decimal → float (JSON).
    Para birimi ve fiyat kaynağı tohumda yoksa tablo varsayılanları yazılır (TRY, tasarım varsayımı)."""
    al = (lambda a: k.get(a)) if isinstance(k, dict) else (lambda a: getattr(k, a))
    kayit = {a: al(a) for a in KATALOG_ALANLARI}
    for a in ("port_hizi_gbps", "uplink_hizi_gbps", "birim_fiyat"):
        kayit[a] = None if kayit[a] is None else float(kayit[a])
    kayit["para_birimi"] = kayit["para_birimi"] or "TRY"
    kayit["fiyat_kaynagi"] = kayit["fiyat_kaynagi"] or FIYAT_KAYNAGI
    kayit["genel"] = al("kampus_id") is None      # tohum sözlüğünde kampus_id yok: genel (H3 P7a)
    return kayit


KABLO_ALANLARI = ("ad", "ortam", "hiz_gbps", "metre_fiyati", "sabit_maliyet", "azami_uzunluk_m", "para_birimi",
                  "fiyat_kaynagi")


def kablo_kaydi(k: Any) -> dict[str, Any]:
    """Kablo türü (tablo nesnesi ya da tohum sözlüğü) → API biçimi; katalog_kaydi ile aynı yaklaşım."""
    al = (lambda a: k.get(a)) if isinstance(k, dict) else (lambda a: getattr(k, a))
    kayit = {a: al(a) for a in KABLO_ALANLARI}
    for a in ("hiz_gbps", "metre_fiyati", "sabit_maliyet"):
        kayit[a] = None if kayit[a] is None else float(kayit[a])
    kayit["para_birimi"] = kayit["para_birimi"] or "TRY"
    kayit["fiyat_kaynagi"] = kayit["fiyat_kaynagi"] or FIYAT_KAYNAGI
    kayit["genel"] = al("kampus_id") is None      # seçimde kampüse özel tür önce gelir (alan/kablo_turu.py)
    return kayit


def katalog_modeli(cihaz_turu: str) -> str:
    """Cihaz türünün katalogdaki modeli (her türün tek modeli var; ACCESS 48 port, K5).
    Eşleşme yoksa hata: sessizce boş bırakmak maliyet hesabını gizlice eksik yapardı."""
    for m in CIHAZ_KATALOGU:
        if m["tur"] == cihaz_turu:
            return m["model"]
    raise AktarimHatasi(f"'{cihaz_turu}' türü için katalogda model yok")


def kablo_turu_adi(baglanti_turu: str, hiz_gbps: Decimal, ayni_bina: bool, uzunluk_m: int | None = None) -> str:
    """Bağlantının kablo türü adı, sentetik tohum listesinden (içe aktarma). Kural alan/kablo_turu.py'dedir
    (2 Aralık'ta tek kaynağa taşındı); burada yalnız tohum listesi verilir ve hata AktarimHatasi'na çevrilir."""
    try:
        return kablo_turu_sec(baglanti_turu, hiz_gbps, ayni_bina, KABLO_TURLERI, uzunluk_m)["ad"]
    except ValueError as h:
        raise AktarimHatasi(str(h)) from None
