"""servisler/topoloji_servisi.py: yazma boru hattı (kurallar → kayıt → önbellek) ve kampüs ekleme.

Bellek içi sahte depo ile (tests/sahte_depo.py); Docker gerekmez. Veritabanına gerçekten yazma
tests/depo/test_sql_deposu_yazma.py ve tests/api/test_kampusler.py'dedir.
"""
from pathlib import Path

import pytest

from backend.app.alan.fark import Degisiklik
from backend.app.alan.hatalar import Cakisma, GecersizIstek, KayitBulunamadi, SaltOkunurDepo
from backend.app.alan.kurallar import Seviye
from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.servisler.kampus_servisi import KampusOnbellegi
from backend.app.servisler.topoloji_servisi import TopolojiServisi
from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR
from backend.tests.sahte_depo import BellekDeposu, BellekKampusDeposu

VERI = Path(__file__).resolve().parents[3] / "data"


@pytest.fixture
def depo():
    return BellekDeposu(BINALAR, CIHAZLAR, HATLAR)


@pytest.fixture
def servis(depo):
    return TopolojiServisi(KampusOnbellegi(lambda kod: depo), BellekKampusDeposu())


def test_basarili_yazma_kaydeder_uyari_ve_ozet_dondurur(servis, depo):
    onceki_model = servis.onbellek.getir("ornek")
    s = servis.degisiklikleri_isle("ornek", [("baglanti", Degisiklik("sil", "L12", None))])
    assert depo.surum == 2 and depo.model.bul("baglanti", "L12") is None
    assert [(b.kural, b.oge, b.seviye) for b in s.uyarilar] == [("T6-izole-cihaz", "Y-AP1", Seviye.UYARI)]
    assert s.ozet["once"] == {"spof": 3, "yedeksiz_bina": 1, "asiri_abonelik_20_1": 1,
                                "cevrimdisi_bina": 0}
    # Y artık arızasız da çevrimdışı: onu düşüren eleman "SPOF" sayılmaz; X'in iki hattı var → 0
    assert s.ozet["sonra"]["spof"] == 0
    assert s.ozet["sonra"]["cevrimdisi_bina"] == 1     # ...ama Y koptu; özet bunu gösterir
    # Önbellek temizlendi: bir sonraki okuma yeni modeli kurar ve değişikliği görür
    yeni_model = servis.onbellek.getir("ornek")
    assert yeni_model is not onceki_model and "L12" not in yeni_model.baglanti_kodlari


def test_gecersiz_degisiklik_422_ve_hicbir_sey_yazilmaz(servis, depo):
    kendine = {"link_id": "L99", "source_device": "Y-AS01", "target_device": "Y-AS01",
               "link_type": "ACCESS_RING", "primary_or_backup": "PRIMARY", "srlg": ""}
    with pytest.raises(GecersizIstek) as h:
        servis.degisiklikleri_isle("ornek", [("baglanti", Degisiklik("ekle", "L99", kendine))])
    assert [b.kural for b in h.value.hatalar] == ["T4-kendine-baglanti"]
    assert depo.surum == 1 and depo.uygulanan == []


def test_var_olan_kod_409_olmayan_kod_404(servis, depo):
    with pytest.raises(Cakisma):
        servis.degisiklikleri_isle("ornek", [("cihaz", Degisiklik("ekle", "C1", {"device_id": "C1"}))])
    with pytest.raises(KayitBulunamadi):
        servis.degisiklikleri_isle("ornek", [("baglanti", Degisiklik("sil", "L99", None))])
    assert depo.uygulanan == []


def test_csv_deposu_salt_okunur_405():
    servis = TopolojiServisi(KampusOnbellegi(lambda kod: CsvDeposu(VERI)), CsvKampusDeposu("firat", "Fırat"))
    with pytest.raises(SaltOkunurDepo):
        servis.degisiklikleri_isle("firat", [("baglanti", Degisiklik("sil", "L0047", None))])
    with pytest.raises(SaltOkunurDepo):
        servis.kampus_ekle("ornek-b", "Örnek B")
    assert [k["kod"] for k in servis.kampusleri_listele()] == ["firat"]


def test_kampus_ekle_listede_gorunur_ayni_kod_409(servis):
    s = servis.kampus_ekle("ornek-b", "Örnek Kampüs B (kurgusal)")
    assert s.kayit["kod"] == "ornek-b" and s.uyarilar == []
    assert [k["kod"] for k in servis.kampusleri_listele()] == ["ornek-b"]
    with pytest.raises(Cakisma):
        servis.kampus_ekle("ornek-b", "Başka ad")
