"""alan/katalog.py (H3 P7a, ADR-033): katalog kuralları, yeni kayıt biçimi ve kullanım sayısı.

Kurallar veritabanısız, tohum katalogla (5 genel model) sınanır: tohum her kuralı sağlar; geçersiz yeni model
tam olarak bir bulgu verir (form alanı, Türkçe kural adı ve ipucuyla). AP'nin erişim portu 0 olabilir.
"""
from dataclasses import replace

import pytest

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.katalog import (FIYAT_KAYNAGI, KATALOG_KURALLARI, kullanim_sayilari, model_anahtari,
                                      yeni_katalog_kaydi)
from backend.app.alan.kurallar import Seviye, denetle, yeni_bulgular
from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, katalog_kaydi

TOHUM = AgModeli([], [], [], katalog=tuple(katalog_kaydi(k) for k in CIHAZ_KATALOGU))
GECERLI = {"model": "48 port erişim switch'i, 10G uplink", "tur": "ACCESS", "port_sayisi": 48, "port_hizi_gbps": 1,
           "uplink_sayisi": 4, "uplink_hizi_gbps": 10, "birim_fiyat": 60000}


def bulgular(**degisen):
    yeni = yeni_katalog_kaydi({**GECERLI, **degisen})
    return yeni_bulgular(KATALOG_KURALLARI, TOHUM, replace(TOHUM, katalog=(*TOHUM.katalog, yeni)), [])


def test_tohum_katalog_butun_kurallari_saglar():
    assert denetle(KATALOG_KURALLARI, TOHUM, TOHUM, []) == []


def test_gecerli_yeni_model_bulgu_vermez():
    assert bulgular() == []


@pytest.mark.parametrize("degisen, kural, alan", [
    ({"model": "   "}, "katalog-model-adi", "model"),
    ({"tur": "ROUTER"}, "katalog-tur", "tur"),
    ({"port_sayisi": 0}, "katalog-port", "port_sayisi"),                 # switch'te erişim portu şart
    ({"port_sayisi": -1}, "katalog-port", "port_sayisi"),
    ({"uplink_sayisi": -2}, "katalog-port", "uplink_sayisi"),
    ({"port_hizi_gbps": 0}, "katalog-hiz", "port_hizi_gbps"),
    ({"uplink_hizi_gbps": None}, "katalog-hiz", "uplink_hizi_gbps"),     # uplink var, hızı yok
    ({"birim_fiyat": -1}, "katalog-fiyat", "birim_fiyat"),
    ({"birim_fiyat": None}, "katalog-fiyat", "birim_fiyat"),
], ids=["ad-bos", "tur", "switch-portsuz", "port-negatif", "uplink-negatif", "hiz-sifir", "uplink-hizi-yok",
        "fiyat-negatif", "fiyat-yok"])
def test_gecersiz_deger_tek_bulgu_alan_ad_ipucu(degisen, kural, alan):
    b = bulgular(**degisen)
    assert [(x.kural, x.seviye, x.alan) for x in b] == [(kural, Seviye.GECERSIZ, alan)]
    assert b[0].kural_adi and b[0].ipucu


def test_ap_erisim_portu_0_olabilir_ama_hic_portsuz_olamaz():
    ap = {"model": "Genel AP, tek uplink", "tur": "AP", "port_sayisi": 0, "port_hizi_gbps": 1}
    assert bulgular(**ap, uplink_sayisi=1, uplink_hizi_gbps=1) == []
    assert [x.alan for x in bulgular(**ap, uplink_sayisi=0)] == ["uplink_sayisi"]


def test_ayni_ad_buyuk_kucuk_harf_ve_bosluk_farkiyla_da_cakisma():
    b = bulgular(model="  erişim SWITCH 48×1G   + 4×10G ")
    assert [(x.kural, x.seviye, x.alan) for x in b] == [("katalog-model-tekrari", Seviye.CAKISMA, "model")]
    assert "Erişim switch 48×1G + 4×10G" in b[0].mesaj                  # var olan modelin adı söylenir


def test_her_katalog_kuralinin_adi_ve_ipucu_var():
    assert len({k.kod for k in KATALOG_KURALLARI}) == len(KATALOG_KURALLARI) == 6
    for k in KATALOG_KURALLARI:
        assert k.kural_adi.strip() and len(k.ipucu(TOHUM)) > 20


def test_fiyat_ipucu_tasarim_varsayimi_der():
    fiyat = next(k for k in KATALOG_KURALLARI if k.kod == "katalog-fiyat")
    assert "tasarım varsayımı" in fiyat.ipucu(TOHUM)


def test_yeni_kayit_fiyat_kaynagini_istemciden_almaz():
    k = yeni_katalog_kaydi({**GECERLI, "fiyat_kaynagi": "üretici listesi", "model": "  A   B  "})
    assert k["fiyat_kaynagi"] == FIYAT_KAYNAGI == "Kasım 2026 tasarım varsayımı"
    assert k["model"] == "A B" and k["genel"] is False
    assert yeni_katalog_kaydi({**GECERLI, "uplink_sayisi": 0})["uplink_hizi_gbps"] is None


def test_model_anahtari_turkce_i_ve_bosluk():
    assert model_anahtari(" Erişim  Switch ") == model_anahtari("erişim switch")
    assert model_anahtari("ERİŞİM SWITCH") == model_anahtari("erişim switch")      # İ ve İngilizce I
    assert model_anahtari("Işık") != model_anahtari("Isık x")


def test_kullanim_sayisi_kayitli_model_yoksa_turun_varsayilani():
    katalog = [{"model": "A1", "tur": "ACCESS"}, {"model": "A2", "tur": "ACCESS"}, {"model": "P", "tur": "AP"},
               {"model": "C", "tur": "CORE"}]
    cihazlar = [{"device_id": "X-AS01", "device_type": "ACCESS"}, {"device_id": "X-AS02", "device_type": "ACCESS"},
                {"device_id": "X-AP001", "device_type": "AP"}]
    assert kullanim_sayilari(katalog, cihazlar, {"X-AS02": "A2"}) == {"A1": 1, "A2": 1, "P": 1, "C": 0}
