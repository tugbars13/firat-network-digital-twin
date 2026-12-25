"""alan/kurallar.py: "Nasıl düzeltirim?" ipuçları (H3 P6a).

Üç şey kanıtlanır:
1. 18 kuralın her birinin boş olmayan kendi ipucu var (yeni kural ipucusuz eklenemez: sayı ve liste burada).
2. İpucundaki sayısal sınırlar elle yazılmamış, kuralın kullandığı kaynaktan geliyor: ayar ya da kablo
   kataloğu değişince metin de değişir; tasarım varsayımı / kaynak ibaresi korunur.
3. denetle() her bulguya kuralının ipucunu ekler; ipucu bulgunun kimliğini ve eşitliğini değiştirmez.
"""
import pytest

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.fark import Degisiklik
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kurallar import (VARSAYILAN_KURALLAR, AsiriAbonelik, ApOnerininAltinda, Bulgu,
                                       IzoleCihazYok, KabloMesafeSiniri, Seviye, SwitchOnerininAltinda,
                                       YedekGerekenBinaYedeksiz, YonetimIpGecerli, denetle, yeni_bulgular)
from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR

VARSAYILAN = AgModeli([], [], [])                       # ayar yok → KampusAyarlari() (Fırat)
KURAL_KODLARI = {k.kod for k in VARSAYILAN_KURALLAR}


def ipucu(kural_sinifi, model=VARSAYILAN):
    return next(k for k in VARSAYILAN_KURALLAR if isinstance(k, kural_sinifi)).ipucu(model)


# --- 1. her kuralın ipucu var ------------------------------------------------------------------

def test_on_sekiz_kural_ve_kodlari_benzersiz():
    """16 kural + ADR-035'in KapsamDisiBinadaCihaz kuralı (13 Aralık) + ADR-040'ın OrtakGuzergah kuralı."""
    assert len(VARSAYILAN_KURALLAR) == 18 and len(KURAL_KODLARI) == 18


@pytest.mark.parametrize("kural", VARSAYILAN_KURALLAR, ids=lambda k: k.kod)
def test_her_kuralin_ipucu_bos_degil(kural):
    metin = kural.ipucu(VARSAYILAN)
    assert isinstance(metin, str) and len(metin.strip()) > 20
    assert "{" not in metin and "}" not in metin          # biçimlenmemiş yer tutucu kalmadı


def test_ipuclari_birbirinden_farkli():
    """Her kural kendi ipucunu taşır (kopyala-yapıştır ortak metin değil)."""
    assert len({k.ipucu(VARSAYILAN) for k in VARSAYILAN_KURALLAR}) == len(VARSAYILAN_KURALLAR)


# --- 2. sınır değerleri kaynaktan ----------------------------------------------------------------

DEGISIK = KampusAyarlari(yedek_hat_esigi=2500, ap_basina_cihaz=30, switch_port=24, asiri_abonelik_hedefi=15,
                         bina_hatti_gbps=40, yonetim_altyapi_agi="192.168.0.0/24",
                         yonetim_erisim_sablonu="172.16.{b}.0/24", yonetim_ap_sablonu="172.17.{b}.0/24")
DEGISIK_MODEL = AgModeli([], [], [], ayar=DEGISIK)


@pytest.mark.parametrize("sinif, varsayilan, degisik", [
    (YedekGerekenBinaYedeksiz, "1.500", "2.500"),
    (ApOnerininAltinda, "en fazla 25 ", "en fazla 30 "),
    (SwitchOnerininAltinda, "48 porta", "24 porta"),
    (AsiriAbonelik, "20:1", "15:1"),
    (AsiriAbonelik, "10 Gbps", "40 Gbps"),
    (YonetimIpGecerli, "10.1.<bina no>.0/24", "172.16.<bina no>.0/24"),
], ids=["K7-esik", "K2-ap-basina", "K5-port", "20:1-hedef", "K8-hat-hizi", "T8-ip-plani"])
def test_sinir_degeri_ayardan_gelir(sinif, varsayilan, degisik):
    assert varsayilan in ipucu(sinif)
    assert degisik in ipucu(sinif, DEGISIK_MODEL) and varsayilan not in ipucu(sinif, DEGISIK_MODEL)


def test_kablo_siniri_katalogdan_gelir():
    kablolar = ({"ad": "Kısa kablo", "azami_uzunluk_m": 300}, {"ad": "Uzun fiber", "azami_uzunluk_m": 25000},
                {"ad": "Sınırı bilinmeyen", "azami_uzunluk_m": None})
    metin = KabloMesafeSiniri().ipucu(AgModeli([], [], [], kablolar=kablolar))
    assert "Uzun fiber: 25.000 m" in metin and "tasarım varsayımı" in metin


def test_kablo_katalogu_yoksa_sayi_uydurulmaz():
    metin = KabloMesafeSiniri().ipucu(VARSAYILAN)
    assert not any(c.isdigit() for c in metin) and "tasarım varsayımı" not in metin


@pytest.mark.parametrize("sinif", [YedekGerekenBinaYedeksiz, SwitchOnerininAltinda, YonetimIpGecerli],
                         ids=lambda s: s.kod)
def test_tasarim_varsayimi_ibaresi_korunur(sinif):
    assert "tasarım varsayımı" in ipucu(sinif)


def test_kaynakli_sinirda_kaynak_yazar():
    assert "Cisco 2013" in ipucu(AsiriAbonelik)


# --- 3. denetle() bulguya ipucunu ekler ------------------------------------------------------------

def test_denetle_bulguya_kuralin_ipucunu_ekler():
    model = AgModeli(BINALAR, CIHAZLAR, HATLAR)
    sonra = model.uygula([("cihaz", Degisiklik("ekle", "Z1", {"device_id": "Z1", "device_type": "ACCESS",
                                                               "building_id": "Y", "role": "access"}))])
    bulgular = [b for b in denetle(VARSAYILAN_KURALLAR, model, sonra, []) if b.kural == IzoleCihazYok.kod]
    assert [b.oge for b in bulgular] == ["Z1"]
    assert bulgular[0].ipucu == IzoleCihazYok().ipucu(sonra)


def test_her_bulguda_ipucu_var():
    """Bulgu üreten her kural (örnek ağda bir değişiklikle) ipucusuz bulgu döndürmez."""
    model = AgModeli(BINALAR, CIHAZLAR, HATLAR)
    sonra = model.uygula([("cihaz", Degisiklik("ekle", "Z1", {"device_id": "Z1", "device_type": "ACCESS",
                                                               "building_id": "Y", "role": "access"}))])
    bulgular = yeni_bulgular(VARSAYILAN_KURALLAR, model, sonra, [])
    assert bulgular and all(b.ipucu for b in bulgular)


def test_ipucu_esitlige_ve_kimlige_katilmaz():
    a = Bulgu("SPOF", Seviye.UYARI, "m", "X", ipucu="bir")
    b = Bulgu("SPOF", Seviye.UYARI, "m", "X", ipucu="iki")
    assert a == b and a.kimlik == b.kimlik == ("SPOF", "X")


# --- 8 Aralık metin düzeltmeleri (Tuğba) ------------------------------------------------------------

def test_k2_degeri_kaynak_araligindaysa_secilmis_tasarim_degeri_der():
    assert "25 eşzamanlı cihaz taşır (Cisco'nun 20–30 aralığından seçilmiş tasarım değeri)" in ipucu(ApOnerininAltinda)


def test_k2_degeri_kaynak_araligi_disindaysa_kaynaga_dayandirilmaz():
    metin = ipucu(ApOnerininAltinda, AgModeli([], [], [], ayar=KampusAyarlari(ap_basina_cihaz=40)))
    assert "40 eşzamanlı cihaz taşır (tasarım varsayımı)" in metin and "Cisco" not in metin


def test_k7_yedek_hattin_ayri_guzergahi_onerilir():
    assert "farklı bir güzergâhtan (kanal)" in ipucu(YedekGerekenBinaYedeksiz)


def test_kablo_mesafede_ilk_cozum_kablo_turu():
    metin = ipucu(KabloMesafeSiniri)
    assert metin.startswith("Kablo türünü daha uzun mesafeyi destekleyen")
    assert metin.index("Kablo türünü") < metin.index("aktif cihaz")


HIZLAR = ({"ad": "a", "hiz_gbps": 1}, {"ad": "b", "hiz_gbps": 10}, {"ad": "c", "hiz_gbps": 40})


def test_20_1_ornek_hiz_ayardan_ve_katalogdan_gelir():
    metin = AsiriAbonelik().ipucu(AgModeli([], [], [], kablolar=HIZLAR))
    assert "(ör. 10G → 40G)" in metin and "link aggregation" in metin and "tasarım varsayımı" in metin


def test_20_1_daha_hizli_kablo_yoksa_ornek_uydurulmaz():
    metin = AsiriAbonelik().ipucu(AgModeli([], [], [], ayar=KampusAyarlari(bina_hatti_gbps=40), kablolar=HIZLAR))
    assert "ör." not in metin and "(40 Gbps, K8)" in metin


# --- kuralın Türkçe adı (H3 P6b): Uyarılar ekranındaki grup başlığı backend'den ------------------------

@pytest.mark.parametrize("kural", VARSAYILAN_KURALLAR, ids=lambda k: k.kod)
def test_her_kuralin_turkce_adi_var(kural):
    assert kural.kural_adi.strip() and kural.kural_adi != kural.kod


def test_kural_adlari_benzersiz():
    assert len({k.kural_adi for k in VARSAYILAN_KURALLAR}) == len(VARSAYILAN_KURALLAR)


def test_denetle_bulguya_kural_adini_ekler_ve_esitlige_katmaz():
    model = AgModeli(BINALAR, CIHAZLAR, HATLAR)
    sonra = model.uygula([("cihaz", Degisiklik("ekle", "Z1", {"device_id": "Z1", "device_type": "ACCESS",
                                                               "building_id": "Y", "role": "access"}))])
    b = next(b for b in denetle(VARSAYILAN_KURALLAR, model, sonra, []) if b.kural == IzoleCihazYok.kod)
    assert b.kural_adi == "Bağlantısız cihaz"
    assert Bulgu("SPOF", Seviye.UYARI, "m", "X", kural_adi="a") == Bulgu("SPOF", Seviye.UYARI, "m", "X", kural_adi="b")
