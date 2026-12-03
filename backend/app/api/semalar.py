"""API şemaları (DTO): istek gövdelerinin biçimi. pydantic doğrular; yanlış türde alan 422 döner."""
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, field_validator, model_validator

from backend.app.alan.bina_turu import BinaTuru, bina_turu_bul, gecerli_turler_metni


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
# Yanıttaki kayıt GET /cihazlar ile aynı biçimdedir (CSV sütun adları) + model.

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
    """Cihaz kataloğu kaydı. Fiyatlar TL ve sentetik: 'Kasım 2026 tasarım varsayımı' (docs/kaynaklar.md)."""
    model: str
    tur: str
    port_sayisi: int
    port_hizi_gbps: float
    uplink_sayisi: int
    uplink_hizi_gbps: float | None = None
    birim_fiyat: float | None = None
    para_birimi: str
    fiyat_kaynagi: str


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


class KampusBilgisi(BaseModel):
    kod: str
    ad: str
    aciklama: str | None = None
    sentetik: bool = True
    surum: int


class BulguDTO(BaseModel):
    """Bir kural bulgusu (alan/kurallar.py: Bulgu). seviye: GECERSIZ | CAKISMA | UYARI."""
    kural: str
    seviye: str
    mesaj: str
    oge: str | None = None


class YazmaYaniti(BaseModel):
    """Her yazma isteğinin yanıtı (plan bölüm 5). Başarılı yanıtta hatalar boştur;
    uyarilar yalnız bu değişikliğin GETİRDİĞİ uyarılardır (H2-K9); ozet önce/sonra sayıları
    (spof, yedeksiz_bina, asiri_abonelik_20_1)."""
    kayit: dict[str, Any] | None = None
    hatalar: list[BulguDTO] = Field(default_factory=list)
    uyarilar: list[BulguDTO] = Field(default_factory=list)
    ozet: dict[str, Any] | None = None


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
    return BulguDTO(kural=b.kural, seviye=b.seviye.value, mesaj=b.mesaj, oge=b.oge)


def yazma_yaniti(sonuc) -> YazmaYaniti:
    """servisler.topoloji_servisi.YazmaSonucu → YazmaYaniti."""
    return YazmaYaniti(kayit=sonuc.kayit, uyarilar=[bulgu_dto(b) for b in sonuc.uyarilar], ozet=sonuc.ozet)
