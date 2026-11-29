"""alan/kampus_ayarlari.py: varsayılanlar Fırat değerleri, geçersiz değer reddi, değiştirilemezlik."""
import pytest
from pydantic import ValidationError

from backend.app.alan.kampus_ayarlari import KampusAyarlari


def test_varsayilanlar_firat_degerleri():
    """REG: varsayılanlar refactor öncesi doğrulayıcıdaki sabitlerle aynı olmalı."""
    a = KampusAyarlari()
    assert (a.eszamanli_oran, a.cihaz_carpani, a.ap_basina_cihaz,
            a.kablolu_oran, a.buyume_payi, a.switch_port) == (0.6, 1.2, 25, 0.15, 1.2, 48)
    assert a.guzergah_katsayisi == 1.3
    assert (a.asiri_abonelik_hedefi, a.uc_port_gbps, a.kablosuz_cihaz_mbps, a.kablolu_uc_mbps,
            a.bina_hatti_gbps, a.dagitim_cekirdek_gbps, a.ogrenci_payi) == (20, 1, 2, 5, 10, 40, 0.85)


def test_tamsayi_alanlar_tamsayi_kalir():
    # Rapor metninde "25" yerine "25.0" çıkmasın diye türler korunmalı
    a = KampusAyarlari()
    assert isinstance(a.ap_basina_cihaz, int) and isinstance(a.switch_port, int) and isinstance(a.asiri_abonelik_hedefi, int)


def test_baska_kampus_farkli_deger_alabilir():
    assert KampusAyarlari(switch_port=24).switch_port == 24


@pytest.mark.parametrize("alan,deger", [("ogrenci_payi", 1.5), ("eszamanli_oran", 0), ("switch_port", 0),
                                        ("guzergah_katsayisi", 0.9), ("bina_hatti_gbps", -10)])
def test_gecersiz_deger_reddedilir(alan, deger):
    with pytest.raises(ValidationError):
        KampusAyarlari(**{alan: deger})


def test_bilinmeyen_alan_reddedilir():
    with pytest.raises(ValidationError):
        KampusAyarlari(ogrenci_pay=0.5)   # yazım hatası sessizce yok sayılmamalı


def test_degistirilemez():
    a = KampusAyarlari()
    with pytest.raises(ValidationError):
        a.switch_port = 24
