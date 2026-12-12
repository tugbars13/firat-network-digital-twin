"""Bina türleri: sabit liste ve yazım farkını tolere eden eşleştirme (3 Aralık 2026, /docs denemesi bulgu 1).

Neden sabit liste? Önceden 'tur' serbest metindi. Veri merkezi binası tur == "Veri merkezi" ile tanınıyor
(bina.veri_merkezi_mi, AgModeli.veri_merkezi, TekVeriMerkezi kuralı); kullanıcı "Veri Merkezi" yazınca bina
sıradan bina sayıldı, veri_merkezi false geldi ve K7 "yedek hat gerekli" diye yanlış uyarı verdi. Serbest
metinde her yazım farkı (büyük harf, "Fakulte", fazladan boşluk) yeni bir "tür" demekti; arayüzdeki renk ve
süzgeçler de bölünürdü. Sabit liste: tek kaynak, açılır liste (H3) ve 422 ile anlaşılır hata.

İlk dört değer Fırat örnek kampüsündeki topoloji.csv 'tur' değerleridir (20 binanın hepsi bu dört türden biri;
değiştirilmez, golden master). Sonrakiler başka kampüsler için yaygın türlerdir (3 Aralık). Fırat'ın binaları
yeni türlere TAŞINMADI (ör. KUT "Destek binası" kalır): veri ve REG değerleri değişmesin.
"Belirsiz" (13 Aralık, ADR-034): OSM'den içe aktarılan binada işlev bilgisi yoksa. "Diğer"den farkı: Diğer'de
binanın ne olduğu bilinir ama listede yoktur; Belirsiz'de ne olduğu bilinmez. Yeni bir tür gerekirse
buraya bir satır (ve bir açıklama) eklenir; başka bir yere dokunulmaz.

Tür yalnız sınıflandırmadır. Kritiklik ayrı alandır (bina.kritik) ve türden TÜRETİLMEZ: "Hastane" kritik olmayabilir,
bir "Fakülte" kritik olabilir; K7 kararı tasarımcınındır. Türün davranışa tek etkisi: "Veri merkezi" (kampüste
en fazla bir, bina hattı yok, K7 uygulanmaz).

Neden Enum (StrEnum)? DTO'da tür olarak kullanılınca OpenAPI (/docs) geçerli değerleri listeler; StrEnum
olduğu için str() ve karşılaştırma metinle aynıdır ("Veri merkezi" == BinaTuru.VERI_MERKEZI). Saf Python.
"""
import unicodedata
from enum import StrEnum


class BinaTuru(StrEnum):
    FAKULTE = "Fakülte"
    IDARI = "İdari"
    DESTEK = "Destek binası"
    VERI_MERKEZI = "Veri merkezi"
    REKTORLUK = "Rektörlük"
    KUTUPHANE = "Kütüphane"
    YURT = "Yurt"
    HASTANE = "Hastane"
    LABORATUVAR = "Laboratuvar"
    SPOR_TESISI = "Spor tesisi"
    YEMEKHANE = "Yemekhane"
    DIGER = "Diğer"
    BELIRSIZ = "Belirsiz"


VERI_MERKEZI_TURU = BinaTuru.VERI_MERKEZI.value   # topoloji.csv "tur" değeri; bina.veri_merkezi_mi bundan türer

ACIKLAMALAR: dict[BinaTuru, str] = {
    BinaTuru.FAKULTE: "Eğitim binası (fakülte, yüksekokul)",
    BinaTuru.IDARI: "Yönetim binası (idari birimler; Fırat'ta Rektörlük de bu türde)",
    BinaTuru.DESTEK: "Ortak kullanım binası (kültür merkezi, müze; Fırat'ta kütüphane ve yemekhane de bu türde)",
    BinaTuru.VERI_MERKEZI: "Kampüste en fazla bir; çekirdek ve sunucu switch'leri burada, bina hattı yok "
                           "(K7 yedek hat kuralı uygulanmaz)",
    BinaTuru.REKTORLUK: "Rektörlük binası",
    BinaTuru.KUTUPHANE: "Kütüphane",
    BinaTuru.YURT: "Öğrenci yurdu, misafirhane",
    BinaTuru.HASTANE: "Hastane, sağlık merkezi (kritiklik ayrıca işaretlenir)",
    BinaTuru.LABORATUVAR: "Araştırma ya da uygulama laboratuvarı binası",
    BinaTuru.SPOR_TESISI: "Spor salonu, stadyum, yüzme havuzu",
    BinaTuru.YEMEKHANE: "Yemekhane, kafeterya",
    BinaTuru.DIGER: "İşlevi belli ama listede karşılığı olmayan bina (cami, lojman, garaj ...)",
    BinaTuru.BELIRSIZ: "İşlevi bilinmiyor (ör. OpenStreetMap'ten içe aktarılan, etiketi işlev söylemeyen bina); "
                       "ağ yöneticisi sınıflandırmalı",
}


def _anahtar(metin: str) -> str:
    """Karşılaştırma anahtarı: aksan/nokta işaretleri atılır, küçük harf, 'ı' → 'i', boşluklar teke iner.

    Neden bu kadar hoşgörülü? Liste küçük ve değerler birbirinden çok farklı; "VERI MERKEZI", "veri  merkezi",
    "Fakulte", "IDARI", "kutuphane", "DİĞER" gibi yazımların hepsi tek bir türe gider, iki tür aynı anahtara
    düşmez (test var).
    Türkçe 'İ'.lower() 'i' + birleşik nokta verir; NFKD ayrıştırıp işaretleri atmak bunu da temizler."""
    ayrik = unicodedata.normalize("NFKD", metin)
    sade = "".join(h for h in ayrik if not unicodedata.combining(h)).lower().replace("ı", "i")
    return " ".join(sade.split())


_ANAHTARDAN_TURE = {_anahtar(t.value): t for t in BinaTuru}


def bina_turu_bul(metin: str) -> BinaTuru | None:
    """Kullanıcının yazdığı türe karşılık gelen sabit tür; tanınmazsa None.

    Örnek: bina_turu_bul("Veri Merkezi") → BinaTuru.VERI_MERKEZI; bina_turu_bul("Otopark") → None."""
    return _ANAHTARDAN_TURE.get(_anahtar(metin))


def gecerli_turler_metni() -> str:
    """Hata mesajları için: 'Fakülte', 'İdari', ..., 'Diğer' (liste sırasıyla)."""
    return ", ".join(f"'{t.value}'" for t in BinaTuru)
