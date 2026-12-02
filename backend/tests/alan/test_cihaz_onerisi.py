"""alan/cihaz_onerisi.py: kod, ad ve yönetim IP'si önerisi.

Fırat verisinde öneri mevcut düzenin devamı olmalı (MUH'ta 10 erişim switch'i ve 64 AP var:
sıradaki MUH-AS11 / 10.1.3.11 ve MUH-AP065 / 10.2.3.65). Sınır durumları küçük ağla sınanır.
"""
from pathlib import Path

import pytest

from backend.app.alan.cihaz_onerisi import bina_ip_numarasi, cihaz_onerisi, sonraki_kod
from backend.app.alan.hatalar import Cakisma
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.depo.csv_deposu import CsvDeposu
from backend.tests.alan.ornek_ag import tam_bina, tam_kampus

VERI = Path(__file__).resolve().parents[3] / "data"
AYAR = KampusAyarlari()


@pytest.fixture(scope="module")
def firat():
    d = CsvDeposu(VERI)
    return d.binalar(), d.cihazlar()


@pytest.mark.parametrize("bina, tur, kod, ad, ip", [
    ("MUH", "ACCESS", "MUH-AS11", "Mühendislik Fakültesi erişim switch'i 11", "10.1.3.11"),
    ("MUH", "AP", "MUH-AP065", "Mühendislik Fakültesi erişim noktası 65", "10.2.3.65"),
    ("MUH", "DISTRIBUTION", "MUH-DS02", "Batı bölgesi dağıtım switch'i", "10.0.0.3"),
    ("BIDB", "CORE", "BIDB-CS03", "Çekirdek switch'i 3", "10.0.0.3"),
    ("BIDB", "SERVER_SWITCH", "BIDB-SS03", "Bilgi İşlem Daire Başkanlığı (veri merkezi) sunucu switch'i 3", "10.1.1.3"),
])
def test_firat_onerisi_mevcut_duzenin_devami(firat, bina, tur, kod, ad, ip):
    o = cihaz_onerisi(*firat, bina, tur, AYAR)
    assert (o.kod, o.ad, o.yonetim_ip) == (kod, ad, ip)


def test_firat_binalari_1_20_yeni_bina_21_alir(firat):
    binalar, cihazlar = firat
    assert [bina_ip_numarasi(cihazlar, b["kod"], AYAR) for b in binalar] == list(range(1, 21))
    yeni = binalar + [tam_bina("YENI", "Fakülte", 2)]
    o = cihaz_onerisi(yeni, cihazlar, "YENI", "AP", AYAR)
    assert (o.kod, o.yonetim_ip, o.katman, o.rol) == ("YENI-AP001", "10.2.21.1", "Kablosuz", "wireless")


def test_sira_en_buyuk_numaradan_devam_eder_bosluk_doldurulmaz():
    cihazlar = [{"device_id": "X-AS01", "building_id": "X"}, {"device_id": "X-AS07", "building_id": "X"},
                {"device_id": "Y-AS09", "building_id": "Y"}]
    assert sonraki_kod(cihazlar, "X", "ACCESS") == ("X-AS08", 8)
    assert sonraki_kod(cihazlar, "Z", "AP") == ("Z-AP001", 1)


def test_ip_bosluk_atlanir_kullanilan_adres_verilmez():
    b, c, _ = tam_kampus()
    # X'in erişim ağı 10.1.4.0/24: .1 ve .2 dolu → .3
    assert cihaz_onerisi(b, c, "X", "ACCESS", AYAR).yonetim_ip == "10.1.4.3"


def test_ag_dolu_ise_cakisma():
    b = [tam_bina("X")]
    c = [{"device_id": f"X-AP{i:03d}", "building_id": "X", "management_ip": f"10.2.1.{i}"} for i in range(1, 255)]
    with pytest.raises(Cakisma, match="dolu"):
        cihaz_onerisi(b, c, "X", "AP", AYAR)


def test_ip_istenmezse_dolu_agda_da_oneri_verilir():
    """H2-K12: IP'yi kullanıcı verdi ya da boş bıraktı → adres aranmaz, ağ dolu olsa da 409 yok."""
    b = [tam_bina("X")]
    c = [{"device_id": f"X-AP{i:03d}", "building_id": "X", "management_ip": f"10.2.1.{i}"} for i in range(1, 255)]
    o = cihaz_onerisi(b, c, "X", "AP", AYAR, ip_oner=False)
    assert (o.kod, o.yonetim_ip) == ("X-AP255", "")


def test_bilinmeyen_bina_ve_tur_valueerror():
    b, c, _ = tam_kampus()
    with pytest.raises(ValueError, match="Bina 'YOK'"):
        cihaz_onerisi(b, c, "YOK", "AP", AYAR)
    with pytest.raises(ValueError, match="bilinmeyen cihaz türü"):
        cihaz_onerisi(b, c, "X", "ROUTER", AYAR)


def test_sablon_ayardan():
    ayar = KampusAyarlari(yonetim_ap_sablonu="192.168.{b}.0/24")
    b, c, _ = tam_kampus()
    assert cihaz_onerisi(b, c, "X", "AP", ayar).yonetim_ip.startswith("192.168.")


@pytest.mark.parametrize("sablon", ["10.2.{x}.0/24", "8.8.{b}.0/24", "bozuk"])
def test_gecersiz_sablon_ayar_kurulurken_reddedilir(sablon):
    with pytest.raises(ValueError):
        KampusAyarlari(yonetim_ap_sablonu=sablon)
