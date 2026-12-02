"""alan/kablo_turu.py: kablo türü seçimi (tek kaynak; içe aktarma, yazma ve kablo–mesafe kuralı kullanır)."""
from decimal import Decimal

import pytest

from backend.app.alan.kablo_turu import kablo_turu_sec
from backend.app.depo.aktarim_eslemesi import KABLO_TURLERI, kablo_kaydi

TOHUM = [kablo_kaydi(k) for k in KABLO_TURLERI]


@pytest.mark.parametrize("tur, hiz, ayni, ad", [
    ("AP_ACCESS", 1, True, "Bakır Cat6 1G"),
    ("ACCESS_RING", 10, True, "Çok modlu fiber OM4 10G (bina içi)"),
    ("BUILDING_UPLINK", 10, False, "Tek modlu fiber OS2 10G (binalar arası)"),
    ("DIST_CORE", 40, False, "Tek modlu fiber OS2 40G (binalar arası)"),
    ("CORE_INTERCONNECT", 40, True, "Çok modlu fiber OM4 40G (bina içi)"),
])
def test_kural(tur, hiz, ayni, ad):
    assert kablo_turu_sec(tur, hiz, ayni, TOHUM)["ad"] == ad


def test_hiz_metin_float_decimal_ayni_sonuc():
    for hiz in ("10", 10.0, Decimal("10"), 10):
        assert kablo_turu_sec("ACCESS_RING", hiz, True, KABLO_TURLERI)["ad"] == "Çok modlu fiber OM4 10G (bina içi)"


def test_ilk_eslesen_kimlik_sirasi_genel_once():
    ozel = {**TOHUM[3], "ad": "Kampüse özel OS2 10G (binalar arası)"}
    assert kablo_turu_sec("BUILDING_UPLINK", 10, False, TOHUM + [ozel])["ad"] == TOHUM[3]["ad"]


def test_uygun_tur_yoksa_hata():
    with pytest.raises(ValueError, match="100 Gbps"):
        kablo_turu_sec("DIST_CORE", 100, False, TOHUM)
