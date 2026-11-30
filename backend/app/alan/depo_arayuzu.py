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
from typing import Any, Protocol, runtime_checkable

Satir = dict[str, str]


class KampusBulunamadi(LookupError):
    """İstenen kodda kampüs yok. İki depo da (CSV, SQL) aynı istisnayı fırlatır; API bunu
    404'e çevirir. Neden alan/'da? Kullanan kod hangi depoyla konuştuğunu bilmeden
    "kampüs yok" durumunu yakalayabilsin diye (ADR-008)."""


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
