"""alan/kurallar.py, bina kuralları (H2 2b): her kural için bir "bozuk" ve bir "sağlam" örnek.

TekVeriMerkezi (CAKISMA → 409), K7 yedek hat eksik, K2 AP ve K5 switch önerinin altında (UYARI).
Küçük sentetik "tam" kampüs (ornek_ag.tam_kampus); Fırat'ta bu kuralların hiç bulgu üretmediği
test_firat_kurallari_bulgu_uretmez ile sınanır.
"""
from pathlib import Path

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.fark import Degisiklik
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kurallar import (VARSAYILAN_KURALLAR, ApOnerininAltinda, Seviye, SwitchOnerininAltinda,
                                       TekVeriMerkezi, YedekGerekenBinaYedeksiz, denetle, yeni_bulgular)
from backend.app.depo.csv_deposu import CsvDeposu
from backend.tests.alan.ornek_ag import tam_bina, tam_kampus

VERI = Path(__file__).resolve().parents[3] / "data"
SAGLAM = AgModeli(*tam_kampus(), KampusAyarlari())


def ekle_bina(**k):
    b = tam_bina(**k)
    return [("bina", Degisiklik("ekle", b["kod"], b))]


def bulgular(kural, liste):
    sonra = SAGLAM.uygula(liste)
    return [(b.oge, b.seviye) for b in yeni_bulgular([kural], SAGLAM, sonra, liste)]


# --- tek veri merkezi ------------------------------------------------------------------------

def test_tek_veri_merkezi_saglam():
    assert TekVeriMerkezi().denetle(SAGLAM, SAGLAM, []) == []
    assert bulgular(TekVeriMerkezi(), ekle_bina(kod="Z")) == []


def test_ikinci_veri_merkezi_cakisma():
    b = bulgular(TekVeriMerkezi(), ekle_bina(kod="DC2", tur="Veri merkezi"))
    assert b == [("DC", Seviye.CAKISMA), ("DC2", Seviye.CAKISMA)]


def test_turu_veri_merkezine_cevrilen_bina_da_cakisir():
    liste = [("bina", Degisiklik("guncelle", "Y", {"tur": "Veri merkezi"}))]
    assert {o for o, _ in bulgular(TekVeriMerkezi(), liste)} == {"DC", "Y"}


# --- K7 ---------------------------------------------------------------------------------------

def test_k7_saglam_iki_hatli_ve_gerekmeyen_bina():
    """X (1.600 kullanıcı) iki hatlı; Y (400, kritik değil) tek hatlı ama gerekmiyor; DC veri merkezi."""
    assert YedekGerekenBinaYedeksiz().denetle(SAGLAM, SAGLAM, []) == []


def test_k7_yedek_hatti_silinen_bina_uyari():
    liste = [("baglanti", Degisiklik("sil", "L7", None))]
    sonra = SAGLAM.uygula(liste)
    b = yeni_bulgular([YedekGerekenBinaYedeksiz()], SAGLAM, sonra, liste)
    assert [(x.oge, x.seviye) for x in b] == [("X", Seviye.UYARI)]
    assert "yalnız birincil" in b[0].mesaj and "1.500" in b[0].mesaj


def test_k7_yalniz_yedegi_kalan_bina_da_tek_hatlidir():
    liste = [("baglanti", Degisiklik("sil", "L6", None))]
    sonra = SAGLAM.uygula(liste)
    b = yeni_bulgular([YedekGerekenBinaYedeksiz()], SAGLAM, sonra, liste)
    assert [x.oge for x in b] == ["X"] and "yalnız yedek" in b[0].mesaj


def test_k7_kritik_yapilan_tek_hatli_bina_uyari():
    liste = [("bina", Degisiklik("guncelle", "Y", {"kritik": "True"}))]
    b = yeni_bulgular([YedekGerekenBinaYedeksiz()], SAGLAM, SAGLAM.uygula(liste), liste)
    assert [x.oge for x in b] == ["Y"] and "kritik hizmet" in b[0].mesaj


def test_k7_yeni_buyuk_bina_hatsiz_uyari():
    b = bulgular(YedekGerekenBinaYedeksiz(), ekle_bina(kod="Z", kullanici=2000))
    assert b == [("Z", Seviye.UYARI)]
    assert bulgular(YedekGerekenBinaYedeksiz(), ekle_bina(kod="Z", kullanici=100)) == []


# --- K2 / K5 ----------------------------------------------------------------------------------

def test_k2_k5_yeni_bos_bina_uyari_mesajda_sayilar():
    """3 katlı, 0 kullanıcılı bina: AP önerisi max(0, 3) = 3; port ⌈3 × 1,2⌉ = 4 → switch max(3, 1) = 3."""
    liste = ekle_bina(kod="Z", kat=3)
    sonra = SAGLAM.uygula(liste)
    ap = yeni_bulgular([ApOnerininAltinda()], SAGLAM, sonra, liste)
    sw = yeni_bulgular([SwitchOnerininAltinda()], SAGLAM, sonra, liste)
    assert [(b.oge, b.kural, b.mesaj) for b in ap] == [("Z", "K2-ap-eksik", "Z: 0 AP var, kural 3 öneriyor")]
    assert [(b.oge, b.kural, b.mesaj) for b in sw] == [("Z", "K5-switch-eksik", "Z: 0 switch var, kural 3 öneriyor")]


def test_k2_k5_oneri_kadar_cihazi_olan_bina_saglam():
    liste = ekle_bina(kod="Z") + [
        ("cihaz", Degisiklik("ekle", "Z-AS01", {"device_id": "Z-AS01", "device_type": "ACCESS", "building_id": "Z"})),
        ("cihaz", Degisiklik("ekle", "Z-AP01", {"device_id": "Z-AP01", "device_type": "AP", "building_id": "Z"}))]
    assert bulgular(ApOnerininAltinda(), liste) == [] and bulgular(SwitchOnerininAltinda(), liste) == []


def test_firat_kurallari_bulgu_uretmez():
    """Fırat (ve Senaryo B) bina kurallarına uyar: yeni kurallar mevcut veride hiç bulgu üretmez,
    böylece Fırat'taki ilgisiz bir yazmanın yanıtı da gürültüsüz kalır."""
    for klasor in (VERI, VERI / "senaryo_b"):
        d = CsvDeposu(klasor, bina_klasoru=VERI)
        m = AgModeli(d.binalar(), d.cihazlar(), d.baglantilar(), KampusAyarlari(),
                     {"BIDB": {"ap": 6, "kablolu": 60, "sw": 2}})
        assert m.veri_merkezi == "BIDB"
        assert denetle(VARSAYILAN_KURALLAR, m, m, []) == []
