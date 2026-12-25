"""API şemaları (DTO): istek gövdelerinin biçimi. pydantic doğrular; yanlış türde alan 422 döner."""
from collections.abc import Callable
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, field_validator, model_validator

from backend.app.alan.bina_eslesme import Karar
from backend.app.alan.bina_turu import BinaTuru, bina_turu_bul, gecerli_turler_metni
from backend.app.alan.guzergah import metne, noktalar


class Senaryo(BaseModel):
    """Arıza senaryosu: bozulan cihazların ve kopan bağlantıların kodları."""
    arizali_cihazlar: list[str] = Field(default_factory=list, examples=[["TEK-DS01"]])
    kopan_baglantilar: list[str] = Field(default_factory=list, examples=[["L0047"]])


# --- yazma (H2) ------------------------------------------------------------------------------

class KampusEkle(BaseModel):
    """Yeni kampüs (UC-15). kod URL'de kullanılır ve sonradan değiştirilemez (karar 10).
    Biçim burada denetlenir: gövde tek başına geçersizse FastAPI 422 döner (H2-K10)."""
    kod: str = Field(pattern=r"^[a-z0-9-]{2,30}$", examples=["ornek-b"],
                     description="Küçük harf, rakam ve tire; 2–30 karakter")
    ad: str = Field(min_length=1, examples=["Örnek Kampüs B (kurgusal)"])
    aciklama: str | None = Field(None, examples=["Kurgusal ikinci örnek kampüs; bütün veriler sentetiktir."])


# --- bina (UC-16, H2 2b) ---------------------------------------------------------------------
# Bütün sınırlar burada: gövde tek başına geçersizse FastAPI 422 döner, istek servise ve veritabanına
# hiç ulaşmaz. Neden üst sınırlar da var (kat ≤ 200, kullanıcı ≤ 1.000.000)? Sınırsız bir sayı
# veritabanındaki INTEGER'ı taşırır; bu bir kısıt ihlali değil "sayı aralık dışında" hatasıdır ve
# 500 dönerdi. Üst sınırlar ölçüm değil, makul tasarım varsayımıdır (en yüksek Fırat binası 6 kat).

BINA_KODU = r"^[A-Z0-9]{2,10}$"


class _BinaAlanlari(BaseModel):
    """Bina eklemede ve düzenlemede ortak alanlar ve sınırlar.
    str_strip_whitespace: "  " gibi yalnız boşluktan oluşan ad, kırpılınca boş kalır → 422.
    extra='forbid': bilinmeyen alan (yazım hatası, ya da düzenlemede 'kod') sessizce yok sayılmaz → 422."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("tur", mode="before", check_fields=False)
    @classmethod
    def _tur_sabit_listeden(cls, v):
        """Bina türü sabit listeden (alan/bina_turu.py; 3 Aralık, /docs bulgu 1). Yazım farkı tolere edilir:
        "Veri Merkezi", "VERI MERKEZI", "Fakulte" → listedeki yazım ("Veri merkezi", "Fakülte") kaydedilir.
        Tür kritikliği belirlemez (kritik ayrı alan; "Hastane" de kritik=False olabilir).
        Tanınmayan tür → 422 ve geçerli değerlerin listesi. Neden normalleştirme + liste (yalnız Enum değil)?
        Yalın Enum "Veri Merkezi"yi reddederdi; kullanıcıyı büyük/küçük harf yüzünden uğraştırmaya gerek yok,
        ama "Otopark" gibi gerçekten bilinmeyen bir tür sessizce kabul edilmemeli (veri merkezi tanınmazdı)."""
        if isinstance(v, str):
            tur = bina_turu_bul(v)
            if tur is None:
                raise ValueError(f"bilinmeyen bina türü '{v}'; geçerli türler: {gecerli_turler_metni()} "
                                 "(liste: GET /api/bina-turleri)")
            return tur
        return v

    def satir(self) -> dict[str, str]:
        """Gövdede VERİLEN alanlar → değişiklik verisi (CSV sütun adları, metin; alan/fark.py biçimi).
        bool → 'True'/'False', sayı → metin (topoloji.csv'deki gibi); bina türü (StrEnum) → listedeki yazım."""
        return {k: str(v) for k, v in self.model_dump(exclude_unset=True).items()}


class BinaEkle(_BinaAlanlari):
    """Yeni bina (POST /api/kampusler/{kod}/binalar).
    kod: büyük harf ve rakam, 2–10 karakter. Neden tire ve Türkçe harf yok? Cihaz kodları binanın
    kodu + '-' + ek biçimindedir (MUH-AS01); tire kodu ikiye bölerdi. Kod sonradan değiştirilemez."""
    kod: str = Field(pattern=BINA_KODU, examples=["SPR"], description="Büyük harf ve rakam, 2–10 karakter")
    ad: str = Field(min_length=1, max_length=200, examples=["Spor Salonu"])
    tur: BinaTuru = Field(examples=["Destek binası"],
                          description="Sabit listeden (GET /api/bina-turleri); büyük/küçük harf ve Türkçe karakter "
                                      "farkı tolere edilir. 'Veri merkezi' kampüste en fazla bir")
    kat: int = Field(ge=1, le=200, examples=[2])
    kullanici: int = Field(ge=0, le=1_000_000, examples=[600], description="Tepe kullanıcı sayısı (K1 girdisi)")
    enlem: float = Field(ge=-90, le=90, examples=[38.6745])
    boylam: float = Field(ge=-180, le=180, examples=[39.1960])
    kritik: bool = Field(False, description="Kritik hizmet (K7: kullanıcı az olsa da yedek hat gerekir)")
    bolge: str = Field("", max_length=60, examples=["Orta"])
    yerleske: str = Field("", max_length=120)
    konum_kaynagi: str = Field("", max_length=200)
    ag_kapsaminda: bool = Field(True, description="Ağ kapsamında mı (ADR-035): kapsam dışı binaya cihaz eklenemez ve "
                                                  "bina analiz uyarılarına girmez")

    def satir(self) -> dict[str, str]:
        """Eklemede bütün alanlar (verilmeyenler varsayılanıyla) yazılır."""
        return {k: str(v) for k, v in self.model_dump().items()}


class BinaGuncelle(_BinaAlanlari):
    """Bina düzenleme (PATCH): yalnız gönderilen alanlar değişir; sınırlar eklemedekiyle aynı.
    'kod' yok: kod değiştirilemez (gönderilirse 422). Boş gövde ve null değer 422'dir: "değiştirilecek
    bir şey yok" ve "zorunlu alanı sil" isteği anlamsızdır. Metin alanını boşaltmak için "" gönderin."""
    ad: str | None = Field(None, min_length=1, max_length=200)
    tur: BinaTuru | None = Field(None, description="Sabit listeden (GET /api/bina-turleri)")
    kat: int | None = Field(None, ge=1, le=200)
    kullanici: int | None = Field(None, ge=0, le=1_000_000)
    enlem: float | None = Field(None, ge=-90, le=90)
    boylam: float | None = Field(None, ge=-180, le=180)
    kritik: bool | None = None
    bolge: str | None = Field(None, max_length=60)
    yerleske: str | None = Field(None, max_length=120)
    konum_kaynagi: str | None = Field(None, max_length=200)
    ag_kapsaminda: bool | None = Field(None, description="Ağ kapsamını aç/kapat (ADR-035). Cihazı olan bina kapsam "
                                                         "dışına alınamaz (422: önce cihazları taşıyın/silin)")

    @model_validator(mode="after")
    def _bos_ve_null_yok(self):
        if not self.model_fields_set:
            raise ValueError("değiştirilecek en az bir alan gönderin")
        bos = sorted(k for k in self.model_fields_set if getattr(self, k) is None)
        if bos:
            raise ValueError(f"null değer verilemez: {bos}")
        return self


# --- cihaz (UC-17, H2 3a) --------------------------------------------------------------------
# DTO alanları Türkçe; servis ve depo devices.csv sütun adlarıyla çalışır. Çeviri tek yerde: CIHAZ_SUTUNU.
# Yanıttaki kayıt GET /cihazlar ile aynı biçimdedir: Türkçe ad ve tipli değer (cihaz_yaniti) + model, port.

class CihazTuru(str, Enum):
    CORE = "CORE"
    DISTRIBUTION = "DISTRIBUTION"
    ACCESS = "ACCESS"
    SERVER_SWITCH = "SERVER_SWITCH"
    AP = "AP"


CIHAZ_KODU = r"^[A-Z0-9]{2,10}-[A-Z0-9]{1,10}$"
CIHAZ_SUTUNU = {"kod": "device_id", "ad": "device_name", "tur": "device_type", "bina": "building_id",
                "kat": "floor", "yonetim_ip": "management_ip", "rol": "role", "model": "model"}


class _CihazAlanlari(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    def satir(self) -> dict[str, str]:
        """Gövdede verilen alanlar → devices.csv sütun adları ve metin (IP normalleştirilmiş: str(ip)).
        "yonetim_ip": null → management_ip "" (IP'siz cihaz, H2-K12); diğer null'lar yazılmaz.
        Fark önemli: hiç gönderilmeyen yonetim_ip sözlükte YOK → servis IP önerir."""
        sonuc = {}
        for k, v in self.model_dump(exclude_unset=True).items():
            if v is None:
                if k == "yonetim_ip":
                    sonuc["management_ip"] = ""
                continue
            sonuc[CIHAZ_SUTUNU[k]] = v.value if isinstance(v, Enum) else str(v)
        return sonuc


class CihazEkle(_CihazAlanlari):
    """Yeni cihaz (POST /api/kampusler/{kod}/cihazlar). Yalnız bina ve tür zorunlu; kod, ad, yönetim IP'si
    ve rol verilmezse önerilir (GET .../cihazlar/oneri ile aynı), model verilmezse türün varsayılanı.
    yonetim_ip pydantic ile denetlenir: '10.0.0.999' gibi geçersiz adres 422 (özel olup olmadığı T8 kuralında).
    yonetim_ip (H2-K12): gönderilmezse önerilir; açıkça null gönderilirse cihaz IP'siz eklenir."""
    bina: str = Field(min_length=1, max_length=10, examples=["MUH"])
    tur: CihazTuru = Field(examples=["ACCESS"])
    kat: int | None = Field(None, ge=1, le=200, examples=[2], description="Binanın kat sayısını aşamaz")
    kod: str | None = Field(None, pattern=CIHAZ_KODU, examples=["MUH-AS11"],
                           description="Verilmezse önerilir; binanın koduyla başlamalı")
    ad: str | None = Field(None, min_length=1, max_length=200)
    yonetim_ip: IPvAnyAddress | None = Field(None, examples=["10.1.3.11"],
                                             description="Gönderilmezse önerilir; null = IP'siz cihaz (H2-K12)")
    rol: str | None = Field(None, min_length=1, max_length=40, examples=["access"])
    model: str | None = Field(None, min_length=1, max_length=120, examples=["Erişim switch 48×1G + 4×10G"])


class CihazGuncelle(_CihazAlanlari):
    """Cihaz düzenleme (PATCH). Kod ve tür değişmez (gönderilirse 422; H2-K11): tür değişirse kod öneki ve
    IP ağı da değişmeli → sil + ekle. bina verilirse cihaz taşınır: hatlarının uzunluğu (K9), dayanağı,
    SRLG'si ve kablo türü aynı işlemde yenilenir; kod değişmez. Boş gövde 422; null yalnız yonetim_ip'de
    geçerli (IP'yi kaldırır, H2-K12), diğer alanlarda 422."""
    bina: str | None = Field(None, min_length=1, max_length=10, examples=["KUT"],
                             description="Cihazı bu binaya taşı (Senaryo B: BIDB-CS02 → KUT)")
    ad: str | None = Field(None, min_length=1, max_length=200)
    kat: int | None = Field(None, ge=1, le=200)
    yonetim_ip: IPvAnyAddress | None = Field(None, description="null = IP'yi kaldır (H2-K12)")
    rol: str | None = Field(None, min_length=1, max_length=40)
    model: str | None = Field(None, min_length=1, max_length=120)

    @model_validator(mode="after")
    def _bos_ve_null_yok(self):
        if not self.model_fields_set:
            raise ValueError("değiştirilecek en az bir alan gönderin")
        bos = sorted(k for k in self.model_fields_set if getattr(self, k) is None and k != "yonetim_ip")
        if bos:
            raise ValueError(f"null değer verilemez: {bos}")
        return self


class KatalogModeli(BaseModel):
    """Cihaz kataloğu kaydı. Fiyatlar TL ve sentetik: 'Kasım 2026 tasarım varsayımı' (docs/kaynaklar.md).
    genel: bütün kampüslerde (tohum) mı, yalnız bu kampüse özel mi (ADR-033). kullanim: bu kampüste o modeldeki
    cihaz sayısı (model kaydı yoksa türün varsayılanı sayılır; H3 P7a)."""
    model: str
    tur: str
    port_sayisi: int
    port_hizi_gbps: float
    uplink_sayisi: int
    uplink_hizi_gbps: float | None = None
    birim_fiyat: float | None = None
    para_birimi: str
    fiyat_kaynagi: str
    genel: bool = True
    kullanim: int = 0


class KapasiteSatiri(BaseModel):
    """Bir binanın 20:1 satırı. oran = uç port toplamı / bir bina hattı (aktif-pasif); asim = oran > eşik."""
    bina: str
    ad: str
    oran: float = Field(examples=[25.1])
    uc_port_gbps: float
    asim: bool
    yedek_hat: bool


class HesaplanamayanBina(BaseModel):
    bina: str
    ad: str
    neden: str = Field(examples=["veri merkezi; bina hattı yok"])


class KapasiteAnalizi(BaseModel):
    """GET .../analiz/kapasite (H3 P8a). Satırlar oranı büyükten küçüğe; eşik ve dayanağı yanıtta (ekran hesaplamaz)."""
    esik: float = Field(examples=[20])
    esik_dayanagi: str
    hat_gbps: float = Field(description="Bir bina hattının hızı (oranın paydası; kural ayarı, tasarım varsayımı)")
    binalar: list[KapasiteSatiri]
    asan_sayisi: int = Field(description="Eşiği aşan bina sayısı (/uyarilar'daki 20:1 bulgularıyla aynı)")
    hesaplanamayan: list[HesaplanamayanBina]


class N1Satiri(BaseModel):
    """Bir switch tek başına arızalıyken sonuç (/senaryo ile aynı hesap)."""
    arizali: str = Field(examples=["MUH-DS01"])
    tur: str = Field(examples=["DISTRIBUTION"], description="DISTRIBUTION | CORE | SERVER_SWITCH")
    tur_adi: str = Field(examples=["Dağıtım"], description="Switch türü: Dağıtım, Çekirdek ya da Sunucu")
    bina: str
    kopan_binalar: list[str] = Field(description="Bütün AP'leri kopan (çevrimdışı) binalar")
    kismi_binalar: list[str]
    yedege_gecen_binalar: list[str]
    devreye_giren_yedekler: list[str]
    erisilemeyen_cihaz: int = Field(description="Çekirdeğe ulaşamayan cihaz sayısı (arızalı switch hariç)")
    kaybedilen_ap: int
    etkisiz: bool = Field(description="Kopan, kısmi, yedeğe geçen bina yok ve erişilemeyen cihaz 0")


class YedeklilikAnalizi(BaseModel):
    """GET .../analiz/yedeklilik (H3 P8a): N-1, en kötüden iyiye sıralı; sıralama ölçütü yanıtta."""
    satirlar: list[N1Satiri]
    siralama: str


class KatalogModeliEkle(BaseModel):
    """POST /katalog/cihazlar gövdesi (ADR-033: yalnız ekleme). Burada yalnız TİPLER denetlenir; değer kuralları
    (tür listede, port ve hız pozitif, fiyat ≥ 0, aynı ad yok) alan/katalog.py'dedir ve bulgu + ipucu + form alanıyla
    döner. Fiyat kaynağı gönderilmez: her zaman 'Kasım 2026 tasarım varsayımı'. Marka ve gerçek ürün adı kullanmayın."""
    model_config = ConfigDict(extra="forbid")
    model: str = Field(examples=["48 port erişim switch'i, 10G uplink"])
    tur: str = Field(examples=["ACCESS"], description="CORE | DISTRIBUTION | ACCESS | SERVER_SWITCH | AP")
    port_sayisi: int = Field(examples=[48], description="Erişim portu (AP'de 0 olabilir)")
    port_hizi_gbps: float = Field(examples=[1])
    uplink_sayisi: int = Field(0, examples=[4])
    uplink_hizi_gbps: float | None = Field(None, examples=[10], description="Uplink varsa zorunlu")
    birim_fiyat: float | None = Field(None, examples=[60000], description="TL; tasarım varsayımı (Kasım 2026)")


class KabloTuruDTO(BaseModel):
    """Kablo türü kaydı. Fiyatlar TL ve sentetik: 'Kasım 2026 tasarım varsayımı'."""
    ad: str
    ortam: str
    hiz_gbps: float
    metre_fiyati: float | None = None
    sabit_maliyet: float | None = None
    azami_uzunluk_m: int | None = Field(None, description="H2-K7 tasarım varsayımı; boş = sınır bilinmiyor")
    para_birimi: str
    fiyat_kaynagi: str


class BinaTuruDTO(BaseModel):
    """Bina türü (GET /api/bina-turleri): ad = kaydedilen yazım; aciklama arayüzde ipucu olarak gösterilir."""
    ad: str = Field(examples=["Veri merkezi"])
    aciklama: str


# --- bağlantı (UC-18, parça 4a) -----------------------------------------------------------------

class BaglantiEkle(BaseModel):
    """Yeni kablo. Yalnız iki uç zorunlu (sıra önemsiz); tür, yön, hız, uzunluk ve kablo türü türetilir (H2-K4).
    yedek: üst hatlarda (BUILDING_UPLINK, DIST_CORE, SERVER_UPLINK) verilmezse grupta eksik rol seçilir.
    srlg verilmezse adlandırma kuralıyla ("SRLG-A-B" / "SITE-A")."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    uclar: list[str] = Field(min_length=2, max_length=2, examples=[["MUH-AP001", "MUH-AS01"]])
    kod: str | None = Field(None, pattern=r"^[A-Z0-9][A-Z0-9-]{1,19}$", examples=["L0764"])
    yedek: bool | None = Field(None, description="true = BACKUP, false = PRIMARY; verilmezse eksik olan")
    srlg: str | None = Field(None, max_length=60)

    def istek(self) -> dict[str, Any]:
        d: dict[str, Any] = {"uclar": list(self.uclar)}
        for alan, sutun in (("kod", "link_id"), ("yedek", "yedek"), ("srlg", "srlg")):
            if getattr(self, alan) is not None:
                d[sutun] = getattr(self, alan)
        return d


class BaglantiGuncelle(BaseModel):
    """Kablo düzenleme: yalnız yedek ve SRLG (uçlar, tür değişmez: H2-K11; uzunluk K9). yedek değişimi yer
    değiştirmedir: grubun diğer hattı ters role geçer. Boş gövde ve null 422."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    yedek: bool | None = None
    srlg: str | None = Field(None, max_length=60)

    @model_validator(mode="after")
    def _bos_ve_null_yok(self):
        if not self.model_fields_set:
            raise ValueError("değiştirilecek en az bir alan gönderin (yedek, srlg)")
        bos = sorted(k for k in self.model_fields_set if getattr(self, k) is None)
        if bos:
            raise ValueError(f"null değer verilemez: {bos}")
        return self


class BaglantiAdayi(BaseModel):
    kod: str = Field(examples=["MUH-AS03"])
    baglanti_turu: str = Field(examples=["BUILDING_UPLINK"], description="Eklenirse alacağı tür (H2-K4)")
    hiz_gbps: int | float = Field(examples=[10])
    yedek: bool | None = Field(None, description="Üst hatta eklenirse alacağı rol (eksik olan); üst hat değilse null")


class PortBilgisi(BaseModel):
    kullanilan: int = Field(examples=[1])
    kapasite: int | None = Field(examples=[1], description="Modeli bilinmeyen cihazda null")
    bos: int | None = Field(examples=[0])


class BaglantiAdaylari(BaseModel):
    """Bir cihazdan kablo çekilebilecek cihazlar (ADR-028). Hiçbir şey yazmaz; POST /baglantilar'ın kurallarıyla
    hesaplanır. elenen: neden → cihaz kodları (tanimsiz-tur → 422, ayni-kablo / port-dolu / ust-hat-siniri → 409)."""
    kaynak: str
    kaynak_dolu: bool = Field(description="Kaynağın boş portu yok: hiçbir cihaz aday değil")
    kaynak_port: PortBilgisi | None = Field(None, description="Kaynağın port doluluğu (arayüzdeki \"1/1 dolu\"); "
                                            "modeli bilinmeyen cihazda null")
    adaylar: list[BaglantiAdayi]
    elenen: dict[str, list[str]]


def adaylar_yaniti(a) -> BaglantiAdaylari:
    return BaglantiAdaylari(kaynak=a.kaynak, kaynak_dolu=a.kaynak_dolu, elenen=a.elenen,
                            kaynak_port=a.kaynak_port.sozluk() if a.kaynak_port else None,
                            adaylar=[BaglantiAdayi(kod=x.kod, baglanti_turu=x.baglanti_turu,
                                                   hiz_gbps=_sayi_ya_da_bos(x.hiz_gbps), yedek=x.yedek)
                                     for x in a.adaylar])


class KampusBilgisi(BaseModel):
    kod: str
    ad: str
    aciklama: str | None = None
    sentetik: bool = True
    surum: int
    salt_okunur: bool = Field(False, description="Korunan örnek kampüs (ADR-031): yazmalar 403; ekran düzenlemeyi kapatır")
    deneme_kampusu: str | None = Field(None, examples=["firat-deneme"],
                                       description="Korunan kampüste denemelerin yapılacağı kampüs (varsa)")


class BulguDTO(BaseModel):
    """Bir kural bulgusu (alan/kurallar.py: Bulgu). seviye (önem): GECERSIZ | CAKISMA | UYARI.
    mesaj: ne oldu (bulguya özgü açıklama); ipucu: "Nasıl düzeltirim?" (kurala özgü, H3 P6a);
    kural_adi: kuralın Türkçe adı (Uyarılar ekranındaki grup başlığı, H3 P6b)."""
    kural: str
    kural_adi: str = Field("", description="Kuralın Türkçe adı, ör. 'Tek hata noktası (SPOF)'")
    alan: str | None = Field(None, description="Hatanın gösterileceği form alanı (katalog kuralları; H3 P7a)")
    seviye: str
    mesaj: str
    oge: str | None = None
    ipucu: str = Field("", description="Nasıl düzeltirim? Kuralın somut düzeltme adımı; sınırlar kampüs ayarından")


class YazmaYaniti(BaseModel):
    """Her yazma isteğinin yanıtı (plan bölüm 5). Başarılı yanıtta hatalar boştur;
    uyarilar yalnız bu değişikliğin GETİRDİĞİ uyarılardır (H2-K9); ozet önce/sonra sayıları
    (spof, yedeksiz_bina, asiri_abonelik_20_1)."""
    kayit: dict[str, Any] | None = None
    hatalar: list[BulguDTO] = Field(default_factory=list)
    uyarilar: list[BulguDTO] = Field(default_factory=list)
    ozet: dict[str, Any] | None = None


# --- bina eşleşmesi (ADR-038) ---

class EslesmeKarari(BaseModel):
    """POST .../eslesme gövdesi: hangi ağ binası (kod), karar ve 'evet' için haritadaki bina."""
    model_config = ConfigDict(extra="forbid")
    kod: str = Field(examples=["VET"], description="Ağ binasının kodu (örnek kampüsteki)")
    karar: Karar = Field(examples=["evet"])
    bina: str | None = Field(None, examples=["B177"], description="Haritadaki binanın kodu; yalnız 'evet' için, zorunlu")

    @model_validator(mode="after")
    def _evet_icin_bina(self):
        if (self.karar is Karar.EVET) != (self.bina is not None):
            raise ValueError("'bina' yalnız 'evet' kararında ve zorunlu olarak verilir")
        return self


class EslesmeAdayi(BaseModel):
    kod: str
    ad: str
    neden: str = Field(description="ad: binanın adı uyuyor; konum: eski noktaya en yakın bina")
    mesafe_m: int
    alan_m2: int


class EslesmeBinasi(BaseModel):
    kod: str
    ad: str
    tur: str
    kat: int
    kullanici: int
    kritik: bool
    veri_merkezi: bool
    enlem: float
    boylam: float
    durum: str = Field(description="bekliyor | eslesti | haritada_yok | emin_degil")
    geri_alinabilir: bool
    aday: EslesmeAdayi | None


class EslesmeDurumu(BaseModel):
    uygun: bool
    toplam: int
    karar_verilen: int
    binalar: list[EslesmeBinasi]


class UyariListesi(BaseModel):
    """GET /api/kampusler/{k}/uyarilar: şu anki bütün bulgular, kurala göre sayılar ve tasarım özeti."""
    uyarilar: list[BulguDTO]
    sayilar: dict[str, int]
    ozet: dict[str, Any]


class HataYaniti(BaseModel):
    """404/405/409/422 (alan hataları) gövdesi: detail = mesaj; hatalar = kural bulguları;
    ayrinti = ek bilgi (ör. 409'da silinecek cihaz listesi). OpenAPI'de belgelemek için."""
    detail: str
    hatalar: list[BulguDTO] = Field(default_factory=list)
    ayrinti: dict[str, Any] = Field(default_factory=dict)


# OpenAPI (/docs) için ortak hata yanıtları. Neden burada? Her router aynı açıklamayı tekrar yazmasın;
# kodların anlamı main.py: HATA_KODLARI ve ADR-018/H2-K10 ile aynıdır. Yalnız belgedir, davranışı değiştirmez.
KAMPUS_YOK = {404: {"model": HataYaniti, "description": "Bu kodla kampüs yok"}}
VERITABANI_YOK = {503: {"model": HataYaniti, "description": "Veritabanına ulaşılamadı (Docker kapalı); "
                                                            "çözüm mesajı gövdede (ADR-015)"}}
OKUMA_HATALARI = {**KAMPUS_YOK, **VERITABANI_YOK}


def bulgu_dto(b) -> BulguDTO:
    """alan.kurallar.Bulgu → DTO (api, alan nesnesini olduğu gibi dışarı vermez)."""
    return BulguDTO(kural=b.kural, seviye=b.seviye.value, mesaj=b.mesaj, oge=b.oge, ipucu=b.ipucu, kural_adi=b.kural_adi, alan=b.alan)


def yazma_yaniti(sonuc, cevir: Callable[[dict[str, Any]], dict[str, Any]] | None = None) -> YazmaYaniti:
    """servisler.topoloji_servisi.YazmaSonucu → YazmaYaniti.
    cevir: kayıt bir cihaz ya da bağlantı satırıysa cihaz_yaniti / baglanti_yaniti (Türkçe ad + tipli değer).
    Silme yanıtındaki {"silinen": ...} bir satır değildir; orada cevir verilmez."""
    kayit = cevir(sonuc.kayit) if cevir and sonuc.kayit is not None else sonuc.kayit
    return YazmaYaniti(kayit=kayit, uyarilar=[bulgu_dto(b) for b in sonuc.uyarilar], ozet=sonuc.ozet)


# --- yanıt çevirisi: cihaz ve bağlantı satırı → Türkçe, tipli kayıt (3 Aralık sonrası, "Bekleyen" bulgu 4) ----
# Neden? Bina kaydı Türkçe ve tipliydi (kod, kat: sayı, yedek_hat: bool); cihaz ve bağlantı ise CSV sütun
# adlarıyla ve hep metin dönüyordu ("bandwidth_gbps": "40"). Arayüz (H3) iki dil ve iki tip görmesin.
# Neden YALNIZ burada (api katmanı)? İç satırlar devices.csv / links.csv biçimidir: kurallar, doğrulayıcı,
# depo ve dışa aktarma bu adlarla çalışır; onları değiştirmek golden master'ı bozardı. Çeviri tek yerde,
# tek tabloda; ters yönü de (yanittan_satira) aynı tablodan çıkar, böylece kayıpsızlık test edilebilir
# (tests/api/test_yanit_cevirisi.py: her Fırat satırı → kayıt → satır birebir aynı).
# Tablodaki her satır: CSV sütunu → (yanıt adı, metin → değer, değer → metin).
# Tabloda olmayan sütun (ör. içe aktarılan CSV'nin ek sütunu) ve satıra sonradan eklenen alanlar
# (model, port, kablo_turu) olduğu gibi geçer.

Donusum = tuple[str, Callable[[str], Any], Callable[[Any], str]]


def _ayni(m: str) -> str:
    return m


def _sayi_ya_da_bos(m: str) -> int | float | None:
    """"40" → 40, "2.5" → 2.5, "" → None. int önce denenir: "40.0" float kalır ve "40.0" olarak geri döner."""
    if m == "":
        return None
    try:
        return int(m)
    except ValueError:
        return float(m)


def _sayidan_metne(d: int | float | None) -> str:
    return "" if d is None else str(d)


def _dogruluk(m: str) -> bool:
    """CSV'deki "True"/"False" → bool. Başka yazım kayıpsız geri çevrilemeyeceği için hata verir."""
    if m not in ("True", "False"):
        raise ValueError(f"'True' ya da 'False' bekleniyordu, '{m}' geldi")
    return m == "True"


def _bos_ise_null(m: str) -> str | None:
    """yonetim_ip: "" (IP'siz cihaz, H2-K12) → null; istekte de null 'IP'siz' demektir."""
    return m or None


def _yedek(m: str) -> bool:
    """primary_or_backup → yedek (PATCH .../baglantilar gövdesindeki 'yedek' ile aynı anlam)."""
    if m not in ("PRIMARY", "BACKUP"):
        raise ValueError(f"'PRIMARY' ya da 'BACKUP' bekleniyordu, '{m}' geldi")
    return m == "BACKUP"


_ORTAK: dict[str, Donusum] = {
    "status": ("durum", _ayni, _ayni),
    "synthetic_data": ("sentetik", _dogruluk, str),
}
CIHAZ_YANIT_ADI: dict[str, Donusum] = {
    # İstekteki CIHAZ_SUTUNU'nun tersi (model hariç: satırda zaten "model")
    **{sutun: (ad, _ayni, _ayni) for ad, sutun in CIHAZ_SUTUNU.items() if ad != "model"},
    "floor": ("kat", _sayi_ya_da_bos, _sayidan_metne),
    "management_ip": ("yonetim_ip", _bos_ise_null, lambda d: d or ""),
    "region": ("bolge", _ayni, _ayni),
    "layer": ("katman", _ayni, _ayni),
    **_ORTAK,
}
BAGLANTI_YANIT_ADI: dict[str, Donusum] = {
    "link_id": ("kod", _ayni, _ayni),
    "source_device": ("kaynak", _ayni, _ayni),
    "target_device": ("hedef", _ayni, _ayni),
    "link_type": ("tur", _ayni, _ayni),
    "bandwidth_gbps": ("hiz_gbps", _sayi_ya_da_bos, _sayidan_metne),
    "fiber_length_m": ("uzunluk_m", _sayi_ya_da_bos, _sayidan_metne),
    "primary_or_backup": ("yedek", _yedek, lambda d: "BACKUP" if d else "PRIMARY"),
    "length_basis": ("uzunluk_dayanagi", _ayni, _ayni),
    "srlg": ("srlg", _ayni, _ayni),
    # Yalnız güzergâhı hesaplanmış kampüste vardır (ADR-040): [[boylam, enlem], ...]; güzergâhsız hatta null
    "route": ("guzergah", lambda m: [list(p) for p in noktalar(m)] or None, lambda d: metne(d or [])),
    **_ORTAK,
}


def _cevir(satir: dict[str, Any], tablo: dict[str, Donusum]) -> dict[str, Any]:
    sonuc = {}
    for k, v in satir.items():
        if k in tablo:
            ad, ileri, _ = tablo[k]
            sonuc[ad] = ileri(v)
        else:
            sonuc[k] = v
    return sonuc


def _geri_cevir(kayit: dict[str, Any], tablo: dict[str, Donusum]) -> dict[str, Any]:
    ters = {ad: (sutun, geri) for sutun, (ad, _, geri) in tablo.items()}
    sonuc = {}
    for k, v in kayit.items():
        if k in ters:
            sutun, geri = ters[k]
            sonuc[sutun] = geri(v)
        else:
            sonuc[k] = v
    return sonuc


def cihaz_yaniti(satir: dict[str, Any]) -> dict[str, Any]:
    """devices.csv satırı (+ model, port) → yanıt kaydı. Örn. {"device_id": "MUH-AS01", "floor": "2", ...}
    → {"kod": "MUH-AS01", "kat": 2, ...}."""
    return _cevir(satir, CIHAZ_YANIT_ADI)


def baglanti_yaniti(satir: dict[str, Any]) -> dict[str, Any]:
    """links.csv satırı (+ kablo_turu) → yanıt kaydı. Örn. {"link_id": "L0002", "bandwidth_gbps": "40",
    "fiber_length_m": "1663", "primary_or_backup": "PRIMARY", ...} → {"kod": "L0002", "hiz_gbps": 40,
    "uzunluk_m": 1663, "yedek": false, ...}."""
    return _cevir(satir, BAGLANTI_YANIT_ADI)


def cihaz_satirina(kayit: dict[str, Any]) -> dict[str, Any]:
    """cihaz_yaniti'nın tersi. Uygulama kullanmaz; kayıpsızlık testi ve belgeleme için (tablo tek kaynak)."""
    return _geri_cevir(kayit, CIHAZ_YANIT_ADI)


def baglanti_satirina(kayit: dict[str, Any]) -> dict[str, Any]:
    """baglanti_yaniti'nın tersi (kayıpsızlık testi için)."""
    return _geri_cevir(kayit, BAGLANTI_YANIT_ADI)
