"""İki satır listesi arasındaki farkı değişiklik listesine çevirir.

Neden var? Taslak, tabloların kopyası olarak değil "ne değişti" listesi olarak saklanır
(ADR-009, Command). Senaryo B, Fırat verisinin değiştirilmiş bir kopyası olarak
data/senaryo_b/ klasöründe duruyor; onu taslağa çevirmek için iki CSV arasındaki farkı
"ekle / guncelle / sil" adımlarına dönüştürmek gerekir. İleride bir CSV'yi mevcut kampüsün
üstüne taslak olarak içe aktarmak da aynı fonksiyonla yapılır.

Neden alan/ katmanında? Saf Python: veritabanı da dosya da bilmez, düz sözlükler alır.
"""
from dataclasses import dataclass
from typing import Any

from backend.app.alan.depo_arayuzu import Satir


@dataclass(frozen=True)
class Degisiklik:
    """Tek bir değişiklik. islem: 'ekle' | 'guncelle' | 'sil'.
    veri: ekle'de satırın tamamı, guncelle'de YALNIZ değişen alanların yeni değerleri,
    sil'de None. (taslak_degisiklik tablosundaki satırla aynı biçim.)"""
    islem: str
    kod: str
    veri: dict[str, Any] | None


def satir_farki(once: list[Satir], sonra: list[Satir], anahtar: str) -> list[Degisiklik]:
    """'once'yi 'sonra'ya çeviren değişiklikleri döndürür.

    Sıra kararlıdır (hep aynı sonucu verir): önce güncellenen ve silinenler 'once'deki
    sırayla, sonra eklenenler 'sonra'daki sırayla. Böylece taslak her çalıştırmada aynı
    sira numaralarıyla yazılır ve testte karşılaştırılabilir.

    Örnek:
        satir_farki([{"id": "A", "x": "1"}], [{"id": "A", "x": "2"}], "id")
        → [Degisiklik("guncelle", "A", {"x": "2"})]
    """
    sonra_harita = {s[anahtar]: s for s in sonra}
    once_kodlar = {s[anahtar] for s in once}
    sonuc: list[Degisiklik] = []
    for eski in once:
        kod = eski[anahtar]
        yeni = sonra_harita.get(kod)
        if yeni is None:
            sonuc.append(Degisiklik("sil", kod, None))
            continue
        degisen = {k: v for k, v in yeni.items() if eski.get(k) != v}
        degisen |= {k: None for k in eski if k not in yeni}      # sütun kaldırıldıysa
        if degisen:
            sonuc.append(Degisiklik("guncelle", kod, degisen))
    sonuc += [Degisiklik("ekle", s[anahtar], dict(s)) for s in sonra if s[anahtar] not in once_kodlar]
    return sonuc
