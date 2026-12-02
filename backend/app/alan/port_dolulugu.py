"""Port doluluğu (H2-K6, 2 Aralık 2026): bir cihazda kaç port kullanılıyor, kaç port var?

Kural (H2-K6):
    kapasite   = katalog modelinin port_sayisi + uplink_sayisi   (Erişim switch 48×1G + 4×10G → 52)
    kullanılan = cihaza bağlı kablo sayısı (her kablo 1 port)
Neden bu kadar basit? Açıklanabilir ve Fırat'ta katalog sınırının içinde kalıyor (en yoğun erişim
switch'i 13/52, dağıtım 13/28, çekirdek 6/32). Hıza göre port ayrımı (1G kabloyu 10G porta takmak)
"zaman kalırsa"; port numaraları (Gi0/1) kapsam dışı. Port sayısı ayrı bir sütunda tutulmaz,
bağlantılardan hesaplanır (plan 3.2: tutarsızlık olmasın).

Saf Python. Modeli bilinmeyen cihazın kapasitesi None'dır (kural onu denetlemez; ör. CSV deposu).
"""
from collections import Counter
from dataclasses import dataclass
from typing import Any

from backend.app.alan.depo_arayuzu import Satir


@dataclass(frozen=True)
class PortDurumu:
    kullanilan: int
    kapasite: int | None

    @property
    def bos(self) -> int | None:
        return None if self.kapasite is None else self.kapasite - self.kullanilan

    @property
    def asildi_mi(self) -> bool:
        """Kablo sayısı port sayısından fazla (karar 6: yeni kabloda HATA)."""
        return self.kapasite is not None and self.kullanilan > self.kapasite

    def sozluk(self) -> dict[str, int | None]:
        """API biçimi: {"kullanilan": 12, "kapasite": 52, "bos": 40} (arayüzdeki "12/52" çubuğu)."""
        return {"kullanilan": self.kullanilan, "kapasite": self.kapasite, "bos": self.bos}


def port_kapasitesi(katalog_kaydi: dict[str, Any] | None) -> int | None:
    """Katalog kaydının toplam portu (erişim + uplink); kayıt yoksa None."""
    if katalog_kaydi is None:
        return None
    return int(katalog_kaydi["port_sayisi"]) + int(katalog_kaydi["uplink_sayisi"] or 0)


def port_kullanimi(baglantilar: list[Satir]) -> Counter:
    """Cihaz kodu → bağlı kablo sayısı (bir kablo iki ucundaki cihazın birer portunu kullanır)."""
    sayim: Counter = Counter()
    for l in baglantilar:
        sayim[l["source_device"]] += 1
        sayim[l["target_device"]] += 1
    return sayim
