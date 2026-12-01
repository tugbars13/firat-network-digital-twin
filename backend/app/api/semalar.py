"""API şemaları (DTO): istek gövdelerinin biçimi. pydantic doğrular; yanlış türde alan 422 döner."""
from typing import Any

from pydantic import BaseModel, Field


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
