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


# --- bina ekle / düzenle / sil (H2 2b) ---------------------------------------------------------

from backend.app.alan.geo import mesafe  # noqa: E402
from backend.tests.alan.ornek_ag import tam_bina, tam_kampus  # noqa: E402


@pytest.fixture
def tam_depo():
    return BellekDeposu(*tam_kampus())


@pytest.fixture
def tam_servis(tam_depo):
    return TopolojiServisi(KampusOnbellegi(lambda kod: tam_depo), BellekKampusDeposu())


def test_bina_ekle_kayit_oneri_ve_uyarilar(tam_servis, tam_depo):
    s = tam_servis.bina_ekle("ornek", tam_bina("Z", kat=3, kullanici=2000))
    assert tam_depo.model.bul("bina", "Z") is not None and tam_depo.surum == 2
    k = s.kayit
    assert (k["kod"], k["kat"], k["kullanici"], k["ap"], k["switch"], k["yedek_hat"]) == ("Z", 3, 2000, 0, 0, False)
    assert (k["kritik"], k["veri_merkezi"]) == (False, False)
    # K1 1.200 eşzamanlı → 1.440 cihaz → K2 ⌈1440/25⌉ = 58 AP; K3 300 kablolu; K4 ⌈358 × 1,2⌉ = 430 port → K5 ⌈430/48⌉ = 9
    assert (k["ap_onerilen"], k["sw_onerilen"]) == (58, 9)
    assert {b.kural for b in s.uyarilar} == {"K7-yedek-hat-eksik", "K2-ap-eksik", "K5-switch-eksik"}
    assert s.ozet["once"] == s.ozet["sonra"]       # boş bina ağın SPOF/20:1 sayılarını değiştirmez


def test_bina_ekle_ayni_kod_409_ikinci_veri_merkezi_409(tam_servis, tam_depo):
    with pytest.raises(Cakisma):
        tam_servis.bina_ekle("ornek", tam_bina("X"))
    with pytest.raises(Cakisma) as h:
        tam_servis.bina_ekle("ornek", tam_bina("DC2", "Veri merkezi"))
    assert {(b.kural, b.oge) for b in h.value.hatalar} == {("tek-veri-merkezi", "DC"), ("tek-veri-merkezi", "DC2")}
    assert tam_depo.uygulanan == []


def test_bina_tasininca_hatlar_ayni_listede_k9_ile_yenilenir(tam_servis, tam_depo):
    s = tam_servis.bina_guncelle("ornek", "X", {"enlem": "38.01", "boylam": "39.01"})
    liste = tam_depo.uygulanan[-1]
    assert [(v, d.kod) for v, d in liste] == [("bina", "X"), ("baglanti", "L6"), ("baglanti", "L7")]
    x, b1 = tam_depo.model.bul("bina", "X"), tam_depo.model.bul("bina", "B1")
    assert tam_depo.model.bul("baglanti", "L6")["fiber_length_m"] == str(mesafe(x, b1))
    assert (s.kayit["enlem"], s.kayit["boylam"]) == (38.01, 39.01)


def test_konum_degismeyen_duzenlemede_hat_degismez(tam_servis, tam_depo):
    s = tam_servis.bina_guncelle("ornek", "Y", {"ad": "Yeni ad", "kullanici": "600"})
    assert [(v, d.kod) for v, d in tam_depo.uygulanan[-1]] == [("bina", "Y")]
    assert s.kayit["ad"] == "Yeni ad" and s.kayit["ap_onerilen"] == 18     # ⌈⌈360 × 1,2⌉ / 25⌉
    # Y'de 1 AP vardı, öneri 12'ydi: K2 uyarısı ÖNCE de vardı → yeni bulgu değil, tekrar edilmez (K9)
    assert s.uyarilar == []


def test_olmayan_bina_404(tam_servis, tam_depo):
    with pytest.raises(KayitBulunamadi):
        tam_servis.bina_guncelle("ornek", "YOK", {"ad": "x"})
    with pytest.raises(KayitBulunamadi):
        tam_servis.bina_sil("ornek", "YOK")
    assert tam_depo.uygulanan == []


def test_cihazli_bina_silme_once_409_ve_liste_sonra_zincirle(tam_servis, tam_depo):
    with pytest.raises(Cakisma) as h:
        tam_servis.bina_sil("ornek", "Y")
    assert h.value.ayrinti == {"cihazlar": ["Y-AS01", "Y-AP1"], "baglantilar": ["L11", "L12"]}
    assert tam_depo.uygulanan == []
    s = tam_servis.bina_sil("ornek", "Y", zincir=True)
    assert s.kayit == {"silinen": {"bina": "Y", "cihazlar": ["Y-AS01", "Y-AP1"], "baglantilar": ["L11", "L12"]}}
    m = tam_depo.model
    assert m.bul("bina", "Y") is None and m.bul("cihaz", "Y-AP1") is None and m.bul("baglanti", "L11") is None


def test_dagitim_binasi_zincirle_silinince_uyari_doner(tam_servis):
    """B1 silinince D1 ve X'in birincil hattı (L6) gider: X yalnız yedekle kalır → K7 uyarısı."""
    s = tam_servis.bina_sil("ornek", "B1", zincir=True)
    assert ("K7-yedek-hat-eksik", "X") in {(b.kural, b.oge) for b in s.uyarilar}
    assert s.ozet["sonra"]["cevrimdisi_bina"] == 1          # Y'nin tek hattı D1'deydi


def test_bos_bina_zincirsiz_silinir(tam_servis, tam_depo):
    tam_servis.bina_ekle("ornek", tam_bina("Z"))
    s = tam_servis.bina_sil("ornek", "Z")
    assert s.kayit["silinen"] == {"bina": "Z", "cihazlar": [], "baglantilar": []}
    assert tam_depo.model.bul("bina", "Z") is None
