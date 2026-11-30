"""servisler/aktarim_eslemesi.py: CSV ⇄ kayıt eşlemesi, kablo/katalog kuralı (veritabanı gerekmez)."""
from decimal import Decimal
from ipaddress import IPv4Address

import pytest

from backend.app.servisler.aktarim_eslemesi import (BAGLANTI_ESLEMI, BINA_ESLEMI, CIHAZ_ESLEMI, CIHAZ_KATALOGU,
                                                    FIYAT_KAYNAGI, KABLO_TURLERI, AktarimHatasi,
                                                    kablo_turu_adi, katalog_modeli, kayittan_satira,
                                                    satirdan_kayda)


def test_bilinen_sutun_alana_bilinmeyen_eke_gider():
    s = {"device_id": "AAA-AS01", "device_name": "x", "device_type": "ACCESS", "building_id": "AAA",
         "management_ip": "10.0.0.1", "status": "up", "role": "access", "floor": "", "region": "Batı"}
    k = satirdan_kayda(s, CIHAZ_ESLEMI, "devices.csv", 2)
    assert k["kod"] == "AAA-AS01" and k["bina_kod"] == "AAA" and k["kat"] is None
    assert k["ek"] == {"region": "Batı"}


def test_gidis_donus_birebir_ayni_ve_veritabani_turleriyle_de_calisir():
    s = {"link_id": "L1", "source_device": "A", "target_device": "B", "link_type": "DIST_CORE",
         "bandwidth_gbps": "40", "fiber_length_m": "", "primary_or_backup": "PRIMARY", "status": "up",
         "synthetic_data": "True", "length_basis": "K9", "srlg": "S1"}
    k = satirdan_kayda(s, BAGLANTI_ESLEMI, "links.csv", 2)
    assert k["hiz_gbps"] == Decimal(40) and k["uzunluk_m"] is None
    assert kayittan_satira(k, BAGLANTI_ESLEMI, list(s)) == s
    # Veritabanından IP IPv4Address, sayı Decimal döner; ters eşleme yine aynı metni verir.
    c = {"device_id": "X", "management_ip": "10.0.0.7", "floor": "3"}
    kc = satirdan_kayda(c, CIHAZ_ESLEMI, "devices.csv", 2)
    assert kc["yonetim_ip"] == IPv4Address("10.0.0.7")
    assert kayittan_satira(kc, CIHAZ_ESLEMI, list(c)) == c


def test_hatali_deger_dosya_satir_ve_sutunu_soyler():
    with pytest.raises(AktarimHatasi, match=r"topoloji.csv satır 5, sütun 'kat'"):
        satirdan_kayda({"kod": "A", "kat": "iki"}, BINA_ESLEMI, "topoloji.csv", 5)
    with pytest.raises(AktarimHatasi, match="kritik"):
        satirdan_kayda({"kod": "A", "kritik": "evet"}, BINA_ESLEMI, "topoloji.csv", 2)


def test_kablo_turu_kurali():
    assert kablo_turu_adi("AP_ACCESS", Decimal(1), True) == "Bakır Cat6 1G"
    assert kablo_turu_adi("ACCESS_RING", Decimal(10), True) == "Çok modlu fiber OM4 10G (bina içi)"
    assert kablo_turu_adi("DIST_CORE", Decimal(40), False) == "Tek modlu fiber OS2 40G (binalar arası)"
    with pytest.raises(AktarimHatasi):
        kablo_turu_adi("DIST_CORE", Decimal(100), False)          # 100G kablo türü yok → sessiz boş değil, hata


def test_katalog_her_ture_bir_model_ve_bilinmeyen_tur_hata():
    turler = [m["tur"] for m in CIHAZ_KATALOGU]
    assert sorted(turler) == sorted(set(turler)) == ["ACCESS", "AP", "CORE", "DISTRIBUTION", "SERVER_SWITCH"]
    assert katalog_modeli("ACCESS") == "Erişim switch 48×1G + 4×10G"
    with pytest.raises(AktarimHatasi):
        katalog_modeli("ROUTER")


def test_tohum_sentetik_ve_fiyat_tasarim_varsayimi():
    """Değişmez kural 2: kaynağı olmayan fiyat 'tasarım varsayımı' olarak işaretlenir."""
    assert FIYAT_KAYNAGI == "Kasım 2026 tasarım varsayımı"
    assert all(m["birim_fiyat"] > 0 for m in CIHAZ_KATALOGU)
    assert all(k["metre_fiyati"] > 0 and k["sabit_maliyet"] > 0 for k in KABLO_TURLERI)
