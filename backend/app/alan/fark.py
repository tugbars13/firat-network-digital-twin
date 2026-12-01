"""İki satır listesi arasındaki farkı değişiklik listesine çevirir.

Neden var? Taslak, tabloların kopyası olarak değil "ne değişti" listesi olarak saklanır
(ADR-009, Command). Senaryo B, Fırat verisinin değiştirilmiş bir kopyası olarak
data/senaryo_b/ klasöründe duruyor; onu taslağa çevirmek için iki CSV arasındaki farkı
"ekle / guncelle / sil" adımlarına dönüştürmek gerekir. İleride bir CSV'yi mevcut kampüsün
üstüne taslak olarak içe aktarmak da aynı fonksiyonla yapılır.

Tersi farki_uygula'dır: değişiklik listesini satırların üstüne uygular. İkisi birlikte
"farkı al → uygula → aynı veri" gidiş-dönüşünü sağlar; taslağın kayıpsız saklandığının kanıtı budur.

Neden alan/ katmanında? Saf Python: veritabanı da dosya da bilmez, düz sözlükler alır.
"""
from dataclasses import dataclass
from collections.abc import Iterable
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


class FarkHatasi(ValueError):
    """Değişiklik uygulanamıyor (ör. olmayan bir satır güncelleniyor). Sessizce atlamak,
    taslağın yanlış uygulandığını gizlerdi; bu yüzden hata verilir."""


class KodZatenVar(FarkHatasi):
    """'ekle' edilen kod zaten var. Yazma servisinde 409 (Cakisma) olur (1 Aralık)."""


class KodYok(FarkHatasi):
    """'guncelle'/'sil' edilen kod yok. Yazma servisinde 404 (KayitBulunamadi) olur (1 Aralık)."""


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


def farki_uygula(satirlar: list[Satir], degisiklikler: Iterable[Degisiklik], anahtar: str) -> list[Satir]:
    """satir_farki'nin tersi: değişiklikleri sırayla satırlara uygular, YENİ bir liste döndürür
    (girdi değişmez; ana kampüs verisi taslak uygulanırken bozulmasın diye).

    - guncelle: satırın yalnız verilen alanları değişir; değer None ise sütun kaldırılır.
    - sil     : satır çıkarılır.
    - ekle    : satır sona eklenir (satir_farki eklenenleri de sona koyar; sıra korunur).

    Garanti (testle): farki_uygula(once, satir_farki(once, sonra, k), k) == sonra
    (sonra'daki mevcut satırlar once'deki sırayla durduğu sürece; CSV'lerde böyledir).

    Örnek:
        farki_uygula([{"id": "A", "x": "1"}], [Degisiklik("guncelle", "A", {"x": "2"})], "id")
        → [{"id": "A", "x": "2"}]

    Neden ayrı ve saf? Dışa aktarma (Senaryo B'yi klasöre yazmak) bugün, AgModeli.uygula
    (taslağı modele uygulamak, H4) yarın aynı fonksiyonu kullanır; veritabanı gerekmeden test edilir.
    """
    sonuc = [dict(s) for s in satirlar]
    for d in degisiklikler:
        yer = {s[anahtar]: i for i, s in enumerate(sonuc)}
        if d.islem == "ekle":
            if d.kod in yer:
                raise KodZatenVar(f"'{d.kod}' zaten var, eklenemez")
            sonuc.append(dict(d.veri or {}))
        elif d.kod not in yer:
            raise KodYok(f"'{d.kod}' bulunamadı ({d.islem} uygulanamaz)")
        elif d.islem == "sil":
            del sonuc[yer[d.kod]]
        elif d.islem == "guncelle":
            satir = sonuc[yer[d.kod]]
            for alan, deger in (d.veri or {}).items():
                if deger is None:
                    satir.pop(alan, None)
                else:
                    satir[alan] = deger
        else:
            raise FarkHatasi(f"bilinmeyen işlem: '{d.islem}'")
    return sonuc
