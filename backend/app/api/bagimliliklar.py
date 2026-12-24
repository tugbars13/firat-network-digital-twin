"""API bağımlılıkları (Dependency Injection, FastAPI Depends): hangi depo, hangi kampüs modeli.

Neden DI? Uç noktalar "veri nereden geliyor" sorusunu bilmez; Depends(kampus_modeli) ile
hazır modeli alır. Hangi deponun kullanılacağına YALNIZ burada, yapılandırmaya (.env'deki
DEPO_TURU) bakılarak karar verilir (ADR-008, ADR-015). Testler aynı uç noktaları
app.dependency_overrides[kampus_onbellegi] ile CSV'ye ya da test veritabanına bağlar;
uygulama kodu değişmez.

Zincir:  kampus_modeli(kod) ← kampus_onbellegi() ← depo_fabrikasi(ayarlar) ← CsvDeposu | SqlDeposu
Yazma:   topoloji_servisi ← kampus_onbellegi() + kampus_deposu() ← CsvKampusDeposu | SqlKampusDeposu
                          + kampus_korumasi() ← KORUNAN_KAMPUSLER, DENEME_KAMPUSU (ADR-031)
"""
from collections.abc import Callable
from functools import lru_cache

from fastapi import Depends

from backend.app.alan.depo_arayuzu import DepoArayuzu, KampusBulunamadi, KampusDeposu
from backend.app.alan.kampus_korumasi import KampusKorumasi, korunan_listesi
from backend.app.altyapi.yapilandirma import Ayarlar, ayarlari_getir
from backend.app.servisler.eslesme_servisi import EslesmeServisi
from backend.app.servisler.kampus_servisi import KampusModeli, KampusOnbellegi
from backend.app.servisler.topoloji_servisi import TopolojiServisi

# Eski adresler (/api/binalar ...) bu kampüse yönlenir (karar 9; 16 Aralık'ta kaldırılacak).
ESKI_ADRES_KAMPUSU = "firat"
# Eşleştirilen 20 ağ binasının adı, kodu, katı … bu kampüsten gelir (ADR-038).
ORNEK_KAMPUS = "firat"


def depo_fabrikasi(ayar: Ayarlar) -> Callable[[str], DepoArayuzu]:
    """Ayara göre 'kampüs kodu → depo' fonksiyonu döndürür.

    csv: yalnız ayar.csv_kampus_kodu ('firat') vardır; data/ klasöründen okunur.
    sql: her kod veritabanında aranır; yoksa KampusBulunamadi, sunucu kapalıysa OperationalError.
    """
    if ayar.depo_turu == "csv":
        from backend.app.depo.csv_deposu import CsvDeposu

        def csv_deposu(kod: str) -> DepoArayuzu:
            if kod != ayar.csv_kampus_kodu:
                raise KampusBulunamadi(f"'{kod}' kodlu kampüs yok (CSV deposunda yalnız '{ayar.csv_kampus_kodu}' var)")
            return CsvDeposu(ayar.csv_klasoru)
        return csv_deposu

    from backend.app.altyapi.veritabani import motor
    from backend.app.depo.sql_deposu import SqlDeposu
    return lambda kod: SqlDeposu(motor(), kod)


@lru_cache
def kampus_onbellegi() -> KampusOnbellegi:
    """Uygulama boyunca tek önbellek (ilk istekte ayarlardan kurulur)."""
    return KampusOnbellegi(depo_fabrikasi(ayarlari_getir()))


@lru_cache
def kampus_deposu() -> KampusDeposu:
    """Kampüs listesi/ekleme deposu, depo_fabrikasi ile aynı ayara göre (csv | sql)."""
    ayar = ayarlari_getir()
    if ayar.depo_turu == "csv":
        from backend.app.depo.csv_deposu import CsvKampusDeposu
        return CsvKampusDeposu(ayar.csv_kampus_kodu, ayar.csv_kampus_adi)
    from backend.app.altyapi.veritabani import motor
    from backend.app.depo.sql_deposu import SqlKampusDeposu
    return SqlKampusDeposu(motor())


@lru_cache
def kampus_korumasi() -> KampusKorumasi:
    """Korunan kampüsler, yapılandırmadan (ADR-031). Testler bunu boş korumayla geçersiz kılar
    (conftest.api_istemcisi): test veritabanındaki Fırat kopyasına yazan testler etkilenmez."""
    ayar = ayarlari_getir()
    return KampusKorumasi(korunan_listesi(ayar.korunan_kampusler), ayar.deneme_kampusu or None)


def topoloji_servisi(onbellek: KampusOnbellegi = Depends(kampus_onbellegi),
                     kd: KampusDeposu = Depends(kampus_deposu),
                     koruma: KampusKorumasi = Depends(kampus_korumasi)) -> TopolojiServisi:
    """Yazma servisi. Okuma API'siyle AYNI önbelleği kullanır: yazma onu temizleyince bir sonraki
    okuma taze veriyi görür."""
    return TopolojiServisi(onbellek, kd, koruma=koruma)


def eslesme_servisi(servis: TopolojiServisi = Depends(topoloji_servisi)) -> EslesmeServisi:
    """Bina eşleşmesi (ADR-038). Bilgi örnek kampüsten (firat) okunur; o kampüse hiç yazılmaz."""
    return EslesmeServisi(servis, ORNEK_KAMPUS)


def kampus_modeli(kod: str, onbellek: KampusOnbellegi = Depends(kampus_onbellegi)) -> KampusModeli:
    """Adresteki {kod} kampüsünün modeli."""
    return onbellek.getir(kod)


def eski_adres_modeli(onbellek: KampusOnbellegi = Depends(kampus_onbellegi)) -> KampusModeli:
    """Eski adreslerin (kampüs kodsuz) kullandığı model: her zaman ESKI_ADRES_KAMPUSU."""
    return onbellek.getir(ESKI_ADRES_KAMPUSU)
