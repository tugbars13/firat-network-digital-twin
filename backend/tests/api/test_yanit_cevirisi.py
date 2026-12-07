"""Yanıt çevirisinin birim testleri (api/semalar.py): sınır değerler. Fırat'ın bütün satırları için kayıpsızlık
tests/firat/test_firat_yanit_cevirisi.py'dedir."""
import pytest

from backend.app.api.semalar import (CIHAZ_SUTUNU, CIHAZ_YANIT_ADI, baglanti_satirina, baglanti_yaniti,
                                     cihaz_satirina, cihaz_yaniti)

HAT = {"link_id": "L0002", "source_device": "MUH-DS01", "target_device": "BIDB-CS01", "link_type": "DIST_CORE",
       "bandwidth_gbps": "40", "fiber_length_m": "1663", "primary_or_backup": "PRIMARY", "status": "up",
       "synthetic_data": "True", "length_basis": "K9 (bina koordinatlarından)", "srlg": "SRLG-MUH-BIDB"}


def test_baglanti_ornegi():
    k = baglanti_yaniti(HAT)
    assert k == {"kod": "L0002", "kaynak": "MUH-DS01", "hedef": "BIDB-CS01", "tur": "DIST_CORE", "hiz_gbps": 40,
                 "uzunluk_m": 1663, "yedek": False, "durum": "up", "sentetik": True,
                 "uzunluk_dayanagi": "K9 (bina koordinatlarından)", "srlg": "SRLG-MUH-BIDB"}
    assert baglanti_satirina(k) == HAT


@pytest.mark.parametrize("hiz, uzunluk", [("2.5", ""), ("40.0", "12"), ("1", "")])
def test_ondalik_ve_bos_degerler_kayipsiz(hiz, uzunluk):
    """'40.0' float kalır ve '40.0' olarak döner (int'e çevrilip '40' olsaydı satır değişirdi)."""
    satir = {**HAT, "bandwidth_gbps": hiz, "fiber_length_m": uzunluk, "primary_or_backup": "BACKUP"}
    k = baglanti_yaniti(satir)
    assert k["yedek"] is True and (k["uzunluk_m"] is None) == (uzunluk == "")
    assert baglanti_satirina(k) == satir


def test_cihaz_ip_siz_kat_siz_ve_ek_alanlar():
    """IP'siz cihaz (H2-K12) null; katsız cihaz null; satırda olmayan alanlar (model, port, içe aktarılan
    CSV'nin ek sütunu) olduğu gibi geçer."""
    satir = {"device_id": "SPR-AP001", "device_name": "AP 1", "device_type": "AP", "building_id": "SPR",
             "region": "Orta", "layer": "Kablosuz", "management_ip": "", "status": "up", "synthetic_data": "True",
             "role": "ap", "floor": "", "model": "X", "port": {"kullanilan": 0}, "notlar": "ek sütun"}
    k = cihaz_yaniti(satir)
    assert (k["yonetim_ip"], k["kat"], k["model"], k["port"], k["notlar"]) == (None, None, "X", {"kullanilan": 0},
                                                                               "ek sütun")
    assert cihaz_satirina(k) == satir


def test_cihaz_adlari_istekle_ayni():
    """Yanıt adı, istekteki adla aynı (CIHAZ_SUTUNU'nun tersi): kullanıcı okuduğunu aynen geri gönderebilir."""
    for ad, sutun in CIHAZ_SUTUNU.items():
        if ad != "model":
            assert CIHAZ_YANIT_ADI[sutun][0] == ad


def test_bilinmeyen_deger_sessizce_degismez():
    """Kayıpsız geri çevrilemeyecek bir değer hata verir (sessizce yanlış bool üretmez)."""
    with pytest.raises(ValueError):
        baglanti_yaniti({**HAT, "primary_or_backup": "YEDEK"})
    with pytest.raises(ValueError):
        baglanti_yaniti({**HAT, "synthetic_data": "evet"})
