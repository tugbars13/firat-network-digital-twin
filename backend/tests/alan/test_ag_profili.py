"""alan/ag_profili.py (ADR-044): bina adı → ağ profili, sentetik kullanıcı, donanım; kurulumda kullanılışı."""
import pytest

from backend.app.alan.ag_kurulumu import kurulum_degisiklikleri
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.ag_profili import PROFILLER, hizmet_binasi_mi, kullanici_tahmini, profil_bul
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, denetle
from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, KUCUK_SWITCH, katalog_kaydi
from backend.tests.alan.test_ag_kurulumu import BINALAR, ELLE, bina

AYAR = KampusAyarlari()


@pytest.mark.parametrize("ad, profil", [
    ("Makine Mühendisliği", "akademik: derslik, bölüm"), ("Teknik Bilimler MYO", "akademik: derslik, bölüm"),
    ("Yabancı Diller Yüksekokulu", "akademik: derslik, bölüm"), ("Biyomühendislik Bölümü", "akademik: derslik, bölüm"),
    ("Spor Bilimleri Fakültesi", "akademik: derslik, bölüm"),
    ("FÜBAP", "akademik: birim, enstitü"), ("Fen Bilimleri Enstitüsü", "akademik: birim, enstitü"),
    ("Morg", "akademik: sağlık"), ("Fırat üniversite hastanesi Acil servisi", "akademik: sağlık"),
    ("30.Yıl Cafe", "sosyal: yeme-içme"), ("Murat Camii", "sosyal: spor, ibadet"), ("ÜNİVERSİTE EVİ", "sosyal: konaklama, bakım"),
    ("Mühendislik Kampüsü Yemekhanesi", "sosyal: yeme-içme"),                # 'mühendislik'ten önce
    ("Santral", "teknik"), ("Rektörlük Lojmanları", "kapsam dışı: konut, park"),
    ("Fırat Üniversitesi Kültür Park", "kapsam dışı: konut, park"),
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


def test_hizmet_binasi_yalniz_kucuk_sosyal_ve_teknik():
    assert hizmet_binasi_mi("Santral", False, False) and hizmet_binasi_mi("30.Yıl Cafe", False, False)
    assert not hizmet_binasi_mi("Santral", True, False) and not hizmet_binasi_mi("Merkez Yemekhane", False, True)
    assert not any(hizmet_binasi_mi(ad, False, False) for ad in ("Makine Mühendisliği", "Lojman", "Rektörlük"))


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
