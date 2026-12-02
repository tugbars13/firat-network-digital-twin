"""Kablo türü seçimi (tek kaynak, 2 Aralık; önceden depo/aktarim_eslemesi.py: kablo_turu_adi içindeydi).

Kural (tasarım kararı, docs/kaynaklar.md bölüm 5):
    AP_ACCESS            → bakır (AP'ler kat dolabındaki switch'e bakırla bağlanır, PoE)
    uçlar aynı binada    → çok modlu fiber, ad "(bina içi)" ile biter (kısa mesafe, ucuz modül)
    uçlar farklı binada  → tek modlu fiber, ad "(binalar arası)" ile biter (yüzlerce metre–kilometre)
    hız = bağlantının hızı
Seçim verilen kablo listesinden yapılır (tohum listesi ya da veritabanındaki genel + kampüse özel türler);
eşleşen ilk kayıt (kimlik sırası) seçilir.

Neden alan/'da? Kablo türünü artık üç yer biliyor: içe aktarma (depo), yazma (SqlDeposu, cihaz taşıma) ve
kablo–mesafe kuralı (alan/kurallar.py, ADR-022). Kural tek yerde olmazsa kuralın gördüğü kablo ile
veritabanına yazılan kablo ayrışabilirdi. Saf Python: liste parametre olarak gelir.
"""
from decimal import Decimal
from typing import Any


def kablo_turu_sec(baglanti_turu: str, hiz_gbps: Decimal | float | str, ayni_bina: bool,
                   kablolar: list[dict[str, Any]] | tuple[dict[str, Any], ...]) -> dict[str, Any]:
    """Bağlantıya uyan kablo türü kaydı. Yoksa ValueError (sessizce boş bırakmak maliyeti gizlice eksik yapardı).

    Örnek: kablo_turu_sec("DIST_CORE", 40, False, tohum) → {"ad": "Tek modlu fiber OS2 40G (binalar arası)", ...}
    """
    if baglanti_turu == "AP_ACCESS":
        ortam, ek = "bakır", None
    else:
        ortam, ek = "fiber", ("(bina içi)" if ayni_bina else "(binalar arası)")
    hiz = Decimal(str(hiz_gbps))
    for k in kablolar:
        if k["ortam"] == ortam and Decimal(str(k["hiz_gbps"])) == hiz and (ek is None or k["ad"].endswith(ek)):
            return k
    raise ValueError(f"{baglanti_turu} {hiz_gbps} Gbps ({'aynı bina' if ayni_bina else 'binalar arası'}) "
                     "için kablo türü yok")
