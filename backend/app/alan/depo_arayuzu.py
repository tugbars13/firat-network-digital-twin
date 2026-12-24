"""Depo arayüzü: kampüs verisini nereden okursak okuyalım aynı biçimde vermek.

Neden arayüz alan katmanında? Bağımlılık içe doğru akmalıdır: üst katmanlar bu
arayüzü bilir, CSV'yi ya da PostgreSQL'i bilmez. Uygulamalar (CsvDeposu, H1'de
SqlDeposu) depo/ klasöründedir ve bu arayüze uyar. Böylece CSV'den veritabanına
geçiş, kullanan kodu değiştirmeden yapılır (docs/mimari_kararlar.md, ADR-008).

Neden Protocol (abstract class değil)? Uygulamaların bu sınıftan miras alması
gerekmez; aynı metotları sağlamaları yeterlidir ("duck typing", tip denetimiyle).

Satırlar bugünkü CSV sütun adlarıyla (device_id, building_id ...) düz sözlüklerdir;
analiz kodu (alan/graf.py) bu biçimi bekler. Bu adımda biçim bilerek değiştirilmedi.
"""
from collections.abc import Sequence
from typing import Any, Protocol, runtime_checkable

# KampusBulunamadi 1 Aralık'ta alan/hatalar.py'ye taşındı (bütün alan hataları bir arada);
# eski import yolları bozulmasın diye buradan da verilir.
from backend.app.alan.hatalar import KampusBulunamadi  # noqa: F401

Satir = dict[str, str]

# Bir değişiklik ve hangi varlığa ait olduğu: ("bina" | "cihaz" | "baglanti", Degisiklik).
# taslak_degisiklik tablosu ve SqlDeposu.taslak_degisiklikleri() ile aynı biçim (ADR-009, ADR-017).
VarlikDegisikligi = tuple[str, Any]   # Any = alan.fark.Degisiklik (döngüsel import olmasın diye)

@runtime_checkable
class DepoArayuzu(Protocol):
    """Bir kampüsün binalarını, cihazlarını, bağlantılarını ve 3B bina şekillerini veren depo."""

    def binalar(self) -> list[Satir]:
        """topoloji.csv satırları (kod, ad, kat, kullanici, enlem, boylam ...)."""
        ...

    def cihazlar(self) -> list[Satir]:
        """devices.csv satırları (device_id, device_type, building_id ...)."""
        ...

    def baglantilar(self) -> list[Satir]:
        """links.csv satırları (link_id, source_device, target_device, link_type ...)."""
        ...

    def bina_sekilleri(self) -> dict[str, Any] | None:
        """3B taban şekilleri (GeoJSON); hiç üretilmediyse None."""
        ...

    def sinir(self) -> dict[str, Any] | None:
        """Kampüs sınırı: GeoJSON Feature (geometri Polygon/MultiPolygon; properties.kaynak = atıf ve veri tarihi).
        Bilinmiyorsa None (ADR-034; bugün yalnız OSM'den içe aktarılan kampüslerde var)."""
        ...

    def zemin(self) -> dict[str, Any] | None:
        """Kampüs zemini (yol, yeşil alan, orman, saha, otopark, su): GeoJSON FeatureCollection, properties.kaynak atıf.
        Yalnız 3B görüntü içindir; hiçbir hesap okumaz. Yoksa None (3B Seviye 2, 14 Aralık)."""
        ...

    def kablolar(self) -> list[dict[str, Any]]:
        """Bu kampüsün kablo türleri (genel + kampüse özel), kimlik sırasıyla: [{ad, ortam, hiz_gbps,
        azami_uzunluk_m, ...}]. Kablo türü seçimi (alan/kablo_turu.py), kablo–mesafe kuralı ve bağlantı
        okumasındaki kablo_turu alanı bunu kullanır. Neden okuma arayüzünde (3 Aralık; önceden yalnız
        YazilabilirDepo'daydı)? Bağlantı okuması CSV deposunda da kablo türünü vermeli (CSV = SQL)."""
        ...


@runtime_checkable
class YazilabilirDepo(DepoArayuzu, Protocol):
    """Yazmayı da destekleyen depo (ADR-017). Bugün yalnız SqlDeposu.

    Neden ayrı bir arayüz (DepoArayuzu'na metot eklemek yerine)? Arayüz ayrımı ilkesi (SOLID "I"):
    CsvDeposu yalnız okur; ona "yazamam" diyen boş bir metot zorlamak yerine yazma ayrı bir
    sözleşmedir. Servis 'isinstance(depo, YazilabilirDepo)' ile sorar; değilse SaltOkunurDepo (405).

    Neden tek metot (bina_ekle, cihaz_sil ... yerine)? Her kullanıcı işlemi bir değişiklik
    listesidir (Command deseni). Liste tek işlemde (transaction) uygulanır: ya hepsi ya hiçbiri.
    H4'te taslak onayı da aynı metodu çağırır; ikinci bir yazma yolu yazılmaz.
    """

    def uygula(self, degisiklikler: Sequence[VarlikDegisikligi]) -> None:
        """Değişiklikleri sırayla, tek işlemde uygular ve kampüs sürümünü 1 artırır.
        Hata olursa hiçbir şey yazılmaz (GecersizIstek, Cakisma ya da KayitBulunamadi)."""
        ...

    def katalog_ekle(self, kayit: dict[str, Any]) -> dict[str, Any]:
        """Bu kampüse ÖZEL yeni cihaz modeli ekler (ADR-033; genel modeller tohumdur, API'den eklenmez) ve kaydı
        katalog() biçiminde döndürür. Kampüs sürümü artmaz: katalog topoloji değildir. Değerler servisteki katalog
        kurallarından geçmiş olmalı (alan/katalog.py); aynı ad yarışta yine de gelirse Cakisma (409)."""
        ...

    def ayarlar(self) -> Any:
        """Kampüsün KampusAyarlari nesnesi (K1–K9 katsayıları). Yazmada "sonra" modelinin hesaplanan
        bina sütunları, K7/K2/K5 uyarıları ve K9 uzunlukları bununla hesaplanır (2 Aralık, H2 2b)."""
        ...

    def elle_degerler(self) -> dict[str, dict[str, int]]:
        """Bina kodu → kuralın yerine geçen elle değerler (ADR-019; Fırat'ta yalnız BIDB)."""
        ...

    def katalog(self) -> list[dict[str, Any]]:
        """Bu kampüste kullanılabilen cihaz modelleri (genel + kampüse özel), kimlik sırasıyla:
        [{model, tur, port_sayisi, port_hizi_gbps, uplink_sayisi, uplink_hizi_gbps, birim_fiyat, ...}]."""
        ...

    def cihaz_modelleri(self) -> dict[str, str]:
        """Cihaz kodu → katalog modeli (modeli olmayan cihaz listede yok)."""
        ...


@runtime_checkable
class EslesmeDeposu(Protocol):
    """Bina eşleşmesinin notları (ADR-038). Ayrı arayüz: yalnız eşleşme servisi kullanır (arayüz ayrımı ilkesi)."""

    def eslesme_kararlari(self) -> dict[str, str]:
        """Ağ binası kodu → "haritada_yok" | "emin_degil" (onaylananlar burada değil, binanın kendisindedir)."""
        ...

    def eslesme_karari_yaz(self, kod: str, karar: str | None) -> None:
        """Notu yazar; None: siler. Topoloji değişmediği için kampüs sürümü artmaz."""
        ...

    def eslesme_oncesi(self) -> dict[str, str]:
        """Eşleşmiş bina kodu → eşleşmeden önceki değerler (JSON metni; "Geri al" için)."""
        ...


@runtime_checkable
class KampusDeposu(Protocol):
    """Kampüslerin kendisi (bir kampüsün içi değil): listele ve yeni kampüs ekle (UC-15)."""

    def kampusler(self) -> list[dict[str, Any]]:
        """[{kod, ad, aciklama, sentetik, surum}, ...] koda göre sıralı."""
        ...

    def kampus_ekle(self, kod: str, ad: str, aciklama: str | None = None) -> dict[str, Any]:
        """Boş bir kampüs oluşturur; kod varsa Cakisma, depo salt okunursa SaltOkunurDepo."""
        ...

    def katalog(self, kampus_kod: str) -> list[dict[str, Any]]:
        """Kampüste kullanılabilen cihaz modelleri: genel + o kampüse özel (H2-K13). Kampüs yoksa KampusBulunamadi."""
        ...

    def kablolar(self, kampus_kod: str) -> list[dict[str, Any]]:
        """Kampüste kullanılabilen kablo türleri: genel + o kampüse özel (H2-K13). Kampüs yoksa KampusBulunamadi."""
        ...
