"""API şemaları (DTO): istek gövdelerinin biçimi. pydantic doğrular; yanlış türde alan 422 döner."""
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Senaryo(BaseModel):
    """Arıza senaryosu: bozulan cihazların ve kopan bağlantıların kodları."""
    arizali_cihazlar: list[str] = Field(default_factory=list, examples=[["TEK-DS01"]])
    kopan_baglantilar: list[str] = Field(default_factory=list, examples=[["L0047"]])


# --- yazma (H2) ------------------------------------------------------------------------------

class KampusEkle(BaseModel):
    """Yeni kampüs (UC-15). kod URL'de kullanılır ve sonradan değiştirilemez (karar 10).
    Biçim burada denetlenir: gövde tek başına geçersizse FastAPI 422 döner (K10)."""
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

    def satir(self) -> dict[str, str]:
        """Gövdede VERİLEN alanlar → değişiklik verisi (CSV sütun adları, metin; alan/fark.py biçimi).
        bool → 'True'/'False', sayı → metin (topoloji.csv'deki gibi)."""
        return {k: str(v) for k, v in self.model_dump(exclude_unset=True).items()}


class BinaEkle(_BinaAlanlari):
    """Yeni bina (POST /api/kampusler/{kod}/binalar).
    kod: büyük harf ve rakam, 2–10 karakter. Neden tire ve Türkçe harf yok? Cihaz kodları binanın
    kodu + '-' + ek biçimindedir (MUH-AS01); tire kodu ikiye bölerdi. Kod sonradan değiştirilemez."""
    kod: str = Field(pattern=BINA_KODU, examples=["SPR"], description="Büyük harf ve rakam, 2–10 karakter")
    ad: str = Field(min_length=1, max_length=200, examples=["Spor Salonu"])
    tur: str = Field(min_length=1, max_length=60, examples=["Destek binası"],
                     description="'Fakülte', 'İdari', 'Destek binası', 'Veri merkezi' (kampüste en fazla bir)")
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
    tur: str | None = Field(None, min_length=1, max_length=60)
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
    uyarilar yalnız bu değişikliğin GETİRDİĞİ uyarılardır (K9); ozet önce/sonra sayıları
    (spof, yedeksiz_bina, asiri_abonelik_20_1)."""
    kayit: dict[str, Any] | None = None
    hatalar: list[BulguDTO] = Field(default_factory=list)
    uyarilar: list[BulguDTO] = Field(default_factory=list)
    ozet: dict[str, Any] | None = None


class HataYaniti(BaseModel):
    """404/405/409/422 (alan hataları) gövdesi: detail = mesaj; hatalar = kural bulguları;
    ayrinti = ek bilgi (ör. 409'da silinecek cihaz listesi). OpenAPI'de belgelemek için."""
    detail: str
    hatalar: list[BulguDTO] = Field(default_factory=list)
    ayrinti: dict[str, Any] = Field(default_factory=dict)


def bulgu_dto(b) -> BulguDTO:
    """alan.kurallar.Bulgu → DTO (api, alan nesnesini olduğu gibi dışarı vermez)."""
    return BulguDTO(kural=b.kural, seviye=b.seviye.value, mesaj=b.mesaj, oge=b.oge)


def yazma_yaniti(sonuc) -> YazmaYaniti:
    """servisler.topoloji_servisi.YazmaSonucu → YazmaYaniti."""
    return YazmaYaniti(kayit=sonuc.kayit, uyarilar=[bulgu_dto(b) for b in sonuc.uyarilar], ozet=sonuc.ozet)
