"""alan/ag_profili.py (ADR-044): bina adı → ağ profili, sentetik kullanıcı, donanım; kurulumda kullanılışı."""
from pathlib import Path

import pytest

from backend.app.alan.ag_kurulumu import kurulum_degisiklikleri
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.ag_profili import KONUT_AGI, PROFILLER, ag_bolumu, etiket_onceligi, etiket_seviyesi, kullanici_tahmini, profil_bul
from backend.app.alan.cihaz_onerisi import cihaz_onerisi
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, denetle
from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, KUCUK_SWITCH, katalog_kaydi
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.servisler.kampus_servisi import KampusModeli, binalar_gorunumu
from backend.tests.alan.test_ag_kurulumu import BINALAR, ELLE, bina

KOK = Path(__file__).resolve().parents[3]
AYAR = KampusAyarlari()


@pytest.mark.parametrize("ad, profil", [
    ("Makine Mühendisliği", "akademik: bölüm, yüksekokul"), ("Teknik Bilimler MYO", "akademik: bölüm, yüksekokul"),
    ("Yabancı Diller Yüksekokulu", "akademik: bölüm, yüksekokul"), ("Biyomühendislik Bölümü", "akademik: bölüm, yüksekokul"),
    ("Spor Bilimleri Fakültesi", "akademik: fakülte"),
    ("FÜBAP", "akademik: birim, enstitü"), ("Fen Bilimleri Enstitüsü", "akademik: birim, enstitü"),
    ("Morg", "akademik: klinik, morg"), ("Hayvan Hastanesi Dölleme Kliniği", "akademik: klinik, morg"), ("Fırat üniversite hastanesi Acil servisi", "akademik: hastane"),
    ("30.Yıl Cafe", "sosyal: yeme-içme"), ("Murat Camii", "sosyal: spor, ibadet"), ("ÜNİVERSİTE EVİ", "sosyal: konaklama, bakım"),
    ("Mühendislik Kampüsü Yemekhanesi", "sosyal: yeme-içme"),                # 'mühendislik'ten önce
    ("Santral", "teknik"), ("Rektörlük Lojmanları", "konut"), ("Lojman", "konut"),
    ("Üniversite Mahallesi Lojmanları", "konut"), ("Rektörlük Konutu", "konut"),
    ("Fırat Üniversitesi Kültür Park", "kapsam dışı: açık alan"),
    ("Gönül İhsan Tangülü İlkokulu", "kapsam dışı: ayrı kurum"), ("Harput KYK Kız Yurdu", "kapsam dışı: ayrı kurum"),
    ("Adsız yapı", None), ("Rektörlük", None), ("Merkez Kütüphanesi", None)])     # "?": sessizce bağlanmaz
def test_addan_profil(ad, profil):
    p = profil_bul(ad)
    assert (p and p.ad) == profil
    if p:
        assert p.bagli != p.ad.startswith("kapsam dışı")


def test_kullanici_tahmini_ve_donanim():
    derslik, santral = profil_bul("Makine Mühendisliği"), profil_bul("Santral")
    assert kullanici_tahmini(derslik, 3472, 2) == 579 and kullanici_tahmini(santral, 257, 2) == 0
    assert derslik.donanim(579, 2, AYAR) == {}                                     # K1–K9 aynen
    assert santral.donanim(0, 2, AYAR) == {"ap": 0, "kablolu": 4, "sw": 1}
    assert profil_bul("Murat Camii").donanim(71, 2, AYAR) == {"ap": 3, "kablolu": 4, "sw": 1}
    assert profil_bul("Spor Salonu").donanim(302, 2, AYAR) == {"ap": 9, "kablolu": 16, "sw": 1}
    assert len({p.ad for p in PROFILLER}) == len(PROFILLER)


@pytest.mark.parametrize("seviye, adlar", [
    (1, ("Tıp Fakültesi", "Rektörlük", "Bilgi İşlem Daire Başkanlığı", "Merkez Kütüphanesi", "Fırat üniversite hastanesi Acil servisi")),
    (2, ("Makine Mühendisliği", "Teknik Bilimler MYO", "Yabancı Diller Yüksekokulu", "Fen Bilimleri Enstitüsü", "FÜBAP", "Morg",
         "Hayvan Hastanesi Dölleme Kliniği", "Kültür Merkezi (AKM)")),
    (3, ("Murat Camii", "Santral", "Rektörlük Konutu", "Mühendislik Kampüsü Yemekhanesi"))])
def test_etiket_seviyesi(seviye, adlar):
    """ADR-045. Ağ dışı bina hep 3 (adı fakülte olsa da), dağıtım switch'i olan bina hep 1."""
    assert {etiket_seviyesi(ad, True, False) for ad in adlar} == {seviye}
    assert {etiket_seviyesi(ad, False, False) for ad in adlar} == {3}
    assert {etiket_seviyesi(ad, True, True) for ad in adlar} == {1}


def test_etiket_onceligi_omurga_once():
    """Çekirdek < dağıtım < diğerleri; API'de Fırat örneğiyle: BIDB 0, dağıtım binaları 1, geri kalanı 2."""
    assert [etiket_onceligi(True, False), etiket_onceligi(False, True), etiket_onceligi(False, False)] == [0, 1, 2]
    m = KampusModeli.yukle("firat", CsvDeposu(KOK / "data"))
    oncelik = {b["kod"]: b["etiket_onceligi"] for b in binalar_gorunumu(m)}
    assert {k for k, v in oncelik.items() if v == 0} == {"BIDB"} and {k for k, v in oncelik.items() if v == 1} == {"MUH", "TEK", "REK"}


def test_konut_agi_ayri_blokta_kurulumda_ve_yeni_cihazda():
    """ADR-044 ek 1: konutun switch ve AP'leri 10.3 / 10.4 bloğunda; başka hiçbir bina orada değil; öneri de aynı bloktan."""
    ekler = [bina("K1", 0.003, 200) | {"ad": "Rektörlük Lojmanları"}, bina("K2", 0.004, 71) | {"ad": "Murat Camii"}]
    ag = AgModeli([*BINALAR, *ekler], [], [], AYAR, katalog=tuple(katalog_kaydi(k) for k in (*CIHAZ_KATALOGU, KUCUK_SWITCH)))
    ag = ag.uygula(kurulum_degisiklikleri(ag, ELLE))
    blok = lambda d: d["management_ip"].rsplit(".", 2)[0]
    assert {(d["device_type"], blok(d)) for d in ag.cihazlar if d["building_id"] == "K1"} == {("ACCESS", "10.3"), ("AP", "10.4")}
    assert not {blok(d) for d in ag.cihazlar if d["building_id"] != "K1"} & {"10.3", "10.4"}
    assert sum(l["link_type"] == "BUILDING_UPLINK" and l["source_device"].startswith("K1-") for l in ag.baglantilar) == 1  # yedek yok
    var = {d["management_ip"] for d in ag.cihazlar}
    for tur, onek in (("ACCESS", "10.3."), ("AP", "10.4.")):
        o = cihaz_onerisi(ag.binalar, ag.cihazlar, "K1", tur, AYAR)
        n = next(d["management_ip"].split(".")[2] for d in ag.cihazlar if d["building_id"] == "K1")
        assert o.yonetim_ip.startswith(f"{onek}{n}.") and o.yonetim_ip not in var
    assert cihaz_onerisi(ag.binalar, ag.cihazlar, "K2", "AP", AYAR).yonetim_ip.startswith("10.2.")
    assert ag_bolumu("Lojman") is KONUT_AGI and ag_bolumu("Murat Camii") is None and ag_bolumu("Adsız yapı") is None


def test_kurulumda_kucuk_switch_ve_yanlis_uyari_yok():
    ekler = [bina("B1", 0.003, 71) | {"ad": "Murat Camii"}, bina("B2", 0.004, 0) | {"ad": "Santral"},
             bina("B3", 0.005, 302) | {"ad": "Spor Salonu"}]
    katalog = tuple(katalog_kaydi(k) for k in (*CIHAZ_KATALOGU, KUCUK_SWITCH))
    ag = AgModeli([*BINALAR, *ekler], [], [], AYAR, katalog=katalog)
    ag = ag.uygula(kurulum_degisiklikleri(ag, ELLE))
    say = lambda b, t: sum(d["building_id"] == b and d["device_type"] == t for d in ag.cihazlar)
    assert [(say(b, "ACCESS"), say(b, "AP")) for b in ("B1", "B2", "B3")] == [(1, 3), (1, 0), (1, 9)]
    assert ag.cihaz_modelleri == {"B1-AS01": KUCUK_SWITCH["model"], "B2-AS01": KUCUK_SWITCH["model"]}    # B3: 30 port → 48'lik
    bulgular = denetle(VARSAYILAN_KURALLAR, ag, ag, [])
    assert {b.kural for b in bulgular} <= {"SPOF", "20:1-asimi"}                    # K2/K5 yanlış uyarısı yok
    assert any(b.oge == "B2-AS01" for b in bulgular if b.kural == "SPOF")          # AP'siz bina da görülür
    assert ag.elle_degerler["BIDB"] == ELLE["BIDB"]
