"""Kablo türü seçimi (tek kaynak, 2 Aralık; önceden depo/aktarim_eslemesi.py: kablo_turu_adi içindeydi).

Kural (tasarım kararı, docs/kaynaklar.md bölüm 5):
    AP_ACCESS            → bakır (AP'ler kat dolabındaki switch'e bakırla bağlanır, PoE)
    uçlar aynı binada    → çok modlu fiber, ad "(bina içi)" ile biter (kısa mesafe, ucuz modül)
    uçlar farklı binada  → tek modlu fiber, ad "(binalar arası)" ile biter (yüzlerce metre–kilometre)
    hız = bağlantının hızı
    bina içi fiber, uzunluğu biliniyorsa ve çok modlu türün azami uzunluğunu aşıyorsa → tek modlu (OS2)
Seçim verilen kablo listesinden yapılır (tohum listesi ya da veritabanındaki genel + kampüse özel türler).
Kampüse ÖZEL tür ("genel": False) genel türden önce gelir, eşitlikte kimlik sırası (25 Aralık, ADR-039; önceden hep
genel tür seçilirdi). Neden? Kampüse özel kablo eklemenin amacı onu kullanmaktır: firat-osm'de AP'ler Cat6A PoE,
Fırat'ta değişmeden Cat6 kalır.

Neden alan/'da? Kablo türünü artık üç yer biliyor: içe aktarma (depo), yazma (SqlDeposu, cihaz taşıma) ve
kablo–mesafe kuralı (alan/kurallar.py, ADR-022). Kural tek yerde olmazsa kuralın gördüğü kablo ile
veritabanına yazılan kablo ayrışabilirdi. Saf Python: liste parametre olarak gelir.
"""
from decimal import Decimal
from typing import Any


def kablo_turu_sec(baglanti_turu: str, hiz_gbps: Decimal | float | str, ayni_bina: bool,
                   kablolar: list[dict[str, Any]] | tuple[dict[str, Any], ...],
                   uzunluk_m: int | str | None = None) -> dict[str, Any]:
    """Bağlantıya uyan kablo türü kaydı. Yoksa ValueError (sessizce boş bırakmak maliyeti gizlice eksik yapardı).

    Örnek: kablo_turu_sec("DIST_CORE", 40, False, tohum) → {"ad": "Tek modlu fiber OS2 40G (binalar arası)", ...}
    """
    if baglanti_turu == "AP_ACCESS":
        ortam, ek = "bakır", None
    else:
        ortam, ek = "fiber", ("(bina içi)" if ayni_bina else "(binalar arası)")
    hiz = Decimal(str(hiz_gbps))
    for k in sorted(kablolar, key=lambda k: k.get("genel", True)):      # kararlı sıralama: özel, sonra genel
        if k["ortam"] == ortam and Decimal(str(k["hiz_gbps"])) == hiz and (ek is None or k["ad"].endswith(ek)):
            if ek == "(bina içi)" and uzunluk_m and k.get("azami_uzunluk_m") and int(uzunluk_m) > int(k["azami_uzunluk_m"]):
                return kablo_turu_sec(baglanti_turu, hiz_gbps, False, kablolar)      # OM4 yetmez → OS2
            return k
    raise ValueError(f"{baglanti_turu} {hiz_gbps} Gbps ({'aynı bina' if ayni_bina else 'binalar arası'}) "
                     "için kablo türü yok")
