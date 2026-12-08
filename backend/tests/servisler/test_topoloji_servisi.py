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
    # Y'de 1 AP vardı, öneri 12'ydi: K2 uyarısı ÖNCE de vardı → yeni bulgu değil, tekrar edilmez (H2-K9)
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


# --- cihaz ekle / düzenle / sil (H2 3a) --------------------------------------------------------

def test_cihaz_oneri_yazmaz(tam_servis, tam_depo):
    o = tam_servis.cihaz_oneri("ornek", "X", "AP")
    # X'te X-AP1 ve X-AP2 var → sıradaki numara 3 (üç haneyle); 10.2.4.1–2 dolu → .3
    assert (o["device_id"], o["management_ip"], o["model"]) == ("X-AP003", "10.2.4.3", "Kablosuz erişim noktası (çift bant)")
    assert tam_depo.uygulanan == []
    with pytest.raises(GecersizIstek):
        tam_servis.cihaz_oneri("ornek", "YOK", "AP")


def test_cihaz_ekle_verilmeyenler_onerilir_model_varsayilan(tam_servis, tam_depo):
    s = tam_servis.cihaz_ekle("ornek", {"building_id": "X", "device_type": "ACCESS", "floor": "2"})
    k = s.kayit
    assert (k["device_id"], k["management_ip"], k["layer"], k["role"], k["floor"], k["status"]) == \
           ("X-AS03", "10.1.4.3", "Erişim", "access", "2", "up")
    assert k["model"] == "Erişim switch 48×1G + 4×10G" and k["region"] == "Orta"
    assert [b.kural for b in s.uyarilar] == ["T6-izole-cihaz"]      # kablosu henüz yok
    assert tam_depo.model.bul("cihaz", "X-AS03") is not None and "model" not in tam_depo.model.bul("cihaz", "X-AS03")
    # depoya giden değişiklikte model var (SqlDeposu onu katalog_id'ye yazar)
    assert tam_depo.uygulanan[-1][0][1].veri["model"] == "Erişim switch 48×1G + 4×10G"


def test_cihaz_ekle_verilen_degerler_kullanilir(tam_servis):
    s = tam_servis.cihaz_ekle("ornek", {"building_id": "Y", "device_type": "AP", "device_id": "Y-AP050",
                                        "device_name": "Spor salonu AP", "management_ip": "10.2.5.50", "floor": "1"})
    assert (s.kayit["device_id"], s.kayit["device_name"], s.kayit["management_ip"]) == \
           ("Y-AP050", "Spor salonu AP", "10.2.5.50")


@pytest.mark.parametrize("istek, hata", [
    ({"building_id": "YOK", "device_type": "AP"}, GecersizIstek),                       # bina yok (ADR-014)
    ({"building_id": "X", "device_type": "AP", "model": "Yok model"}, GecersizIstek),  # model yok
    ({"building_id": "X", "device_type": "AP", "model": "Erişim switch 48×1G + 4×10G"}, GecersizIstek),  # tür farklı
    ({"building_id": "X", "device_type": "AP", "device_id": "Y-AP050"}, GecersizIstek),  # başka binanın öneki
    ({"building_id": "X", "device_type": "AP", "floor": "9"}, GecersizIstek),          # X 3 katlı
    ({"building_id": "X", "device_type": "AP", "management_ip": "8.8.8.8"}, GecersizIstek),   # T8 özel değil
    ({"building_id": "X", "device_type": "AP", "management_ip": "10.1.4.1"}, Cakisma),        # T8 X-AS01'in IP'si
    ({"building_id": "X", "device_type": "AP", "device_id": "X-AP1"}, Cakisma),              # kod var
])
def test_cihaz_ekle_hatalari_hicbir_sey_yazilmaz(tam_servis, tam_depo, istek, hata):
    with pytest.raises(hata):
        tam_servis.cihaz_ekle("ornek", istek)
    assert tam_depo.uygulanan == []


def test_cihaz_guncelle_ve_model_degisimi(tam_servis, tam_depo):
    s = tam_servis.cihaz_guncelle("ornek", "X-AS01", {"device_name": "Kat 1 dolabı", "management_ip": "10.1.4.10"})
    assert (s.kayit["device_name"], s.kayit["management_ip"]) == ("Kat 1 dolabı", "10.1.4.10")
    with pytest.raises(GecersizIstek):
        tam_servis.cihaz_guncelle("ornek", "X-AS01", {"model": "Kablosuz erişim noktası (çift bant)"})
    with pytest.raises(Cakisma):
        tam_servis.cihaz_guncelle("ornek", "X-AS01", {"management_ip": "10.1.4.2"})
    with pytest.raises(KayitBulunamadi):
        tam_servis.cihaz_guncelle("ornek", "YOK", {"device_name": "x"})
    assert len(tam_depo.uygulanan) == 1


def test_bagli_cihaz_once_409_sonra_zincirle(tam_servis, tam_depo):
    with pytest.raises(Cakisma) as h:
        tam_servis.cihaz_sil("ornek", "Y-AS01")
    assert h.value.ayrinti == {"baglantilar": ["L11", "L12"]} and tam_depo.uygulanan == []
    s = tam_servis.cihaz_sil("ornek", "Y-AS01", zincir=True)
    assert s.kayit == {"silinen": {"cihaz": "Y-AS01", "baglantilar": ["L11", "L12"]}}
    assert [(v, d.kod) for v, d in tam_depo.uygulanan[-1]] == [("baglanti", "L11"), ("baglanti", "L12"), ("cihaz", "Y-AS01")]
    assert ("T6-izole-cihaz", "Y-AP1") in {(b.kural, b.oge) for b in s.uyarilar}   # AP'nin switch'i gitti


def test_bagsiz_cihaz_zincirsiz_silinir(tam_servis, tam_depo):
    tam_servis.cihaz_ekle("ornek", {"building_id": "X", "device_type": "AP"})
    s = tam_servis.cihaz_sil("ornek", "X-AP003")
    assert s.kayit["silinen"] == {"cihaz": "X-AP003", "baglantilar": []}
    assert tam_depo.model.bul("cihaz", "X-AP003") is None and "X-AP003" not in tam_depo.model.cihaz_modelleri


# --- cihaz taşıma (H2 3a, ayrı commit) -------------------------------------------------------

def test_cihaz_tasima_tek_listede_cihaz_ve_hatlar(tam_servis, tam_depo):
    s = tam_servis.cihaz_guncelle("ornek", "X-AS02", {"building_id": "Y"})
    assert [(v, d.kod) for v, d in tam_depo.uygulanan[-1]] == [("cihaz", "X-AS02"), ("baglanti", "L7"),
                                                               ("baglanti", "L8"), ("baglanti", "L10")]
    assert (s.kayit["building_id"], s.kayit["device_id"]) == ("Y", "X-AS02")     # kod değişmez (H2-K11)
    assert tam_depo.model.bul("baglanti", "L8")["srlg"] == "SRLG-X-Y"


def test_cihaz_tasima_hatalari_ve_ayni_bina_yazmaz(tam_servis, tam_depo):
    with pytest.raises(GecersizIstek, match="YOK"):
        tam_servis.cihaz_guncelle("ornek", "X-AS02", {"building_id": "YOK"})
    with pytest.raises(GecersizIstek):                       # Y 2 katlı, X-AS02 kat 1 → kat 3 istenirse
        tam_servis.cihaz_guncelle("ornek", "X-AS02", {"building_id": "Y", "floor": "3"})
    s = tam_servis.cihaz_guncelle("ornek", "X-AS02", {"building_id": "X"})
    assert tam_depo.uygulanan == [] and tam_depo.surum == 1 and s.kayit["building_id"] == "X"


# --- port dolu (3b) ------------------------------------------------------------------------

def test_dolu_cihaza_kablo_409_hicbir_sey_yazilmaz(tam_servis, tam_depo):
    kablo = {"link_id": "L99", "source_device": "X-AP1", "target_device": "Y-AS01", "link_type": "AP_ACCESS",
             "primary_or_backup": "PRIMARY", "srlg": ""}
    with pytest.raises(Cakisma) as h:
        tam_servis.degisiklikleri_isle("ornek", [("baglanti", Degisiklik("ekle", "L99", kablo))])
    assert [(b.kural, b.oge) for b in h.value.hatalar] == [("port-dolu", "X-AP1")]
    assert tam_depo.uygulanan == []


def test_cihaz_detayi_ve_kayitta_port(tam_servis):
    d = tam_servis.cihaz_detayi("ornek", "X-AS01")
    assert d["port"] == {"kullanilan": 3, "kapasite": 52, "bos": 49} and d["model"] == "Erişim switch 48×1G + 4×10G"
    with pytest.raises(KayitBulunamadi):
        tam_servis.cihaz_detayi("ornek", "YOK")
    s = tam_servis.cihaz_ekle("ornek", {"building_id": "X", "device_type": "AP"})
    assert s.kayit["port"] == {"kullanilan": 0, "kapasite": 1, "bos": 1}


# --- bağlantı ekle / düzenle / sil (4a) -------------------------------------------------------

def test_baglanti_ekle_tur_yon_uzunluk_srlg_turetilir(tam_servis, tam_depo):
    tam_servis.cihaz_ekle("ornek", {"building_id": "X", "device_type": "AP", "floor": "1"})      # X-AP003
    s = tam_servis.baglanti_ekle("ornek", {"uclar": ["X-AS01", "X-AP003"]})                     # sıra ters
    k = s.kayit
    assert (k["link_id"], k["source_device"], k["target_device"], k["link_type"], k["bandwidth_gbps"]) == \
           ("L0013", "X-AP003", "X-AS01", "AP_ACCESS", "1")      # 'L####' biçimi (Fırat gibi)
    assert (k["fiber_length_m"], k["length_basis"], k["srlg"], k["primary_or_backup"]) == \
           ("", "bina içi bakır kablo – uzunluk tanımlanmadı", "SITE-X", "PRIMARY")
    assert s.uyarilar == []          # T6 (izole AP) ÖNCE vardı, şimdi giderildi; yeni uyarı yok


def test_binalar_arasi_ust_hat_k9_ve_eksik_rol(tam_servis, tam_depo):
    s = tam_servis.baglanti_ekle("ornek", {"uclar": ["Y-AS01", "D2"]})          # Y'nin yalnız PRIMARY'si var
    y, b2 = tam_depo.model.bul("bina", "Y"), tam_depo.model.bul("bina", "B2")
    from backend.app.alan.geo import mesafe
    assert (s.kayit["primary_or_backup"], s.kayit["fiber_length_m"], s.kayit["srlg"]) == \
           ("BACKUP", str(mesafe(y, b2)), "SRLG-Y-B2")
    with pytest.raises(Cakisma, match="en fazla iki üst hat"):
        tam_servis.baglanti_ekle("ornek", {"uclar": ["Y-AS01", "C1"]})          # ACCESS→CORE, ama grup dolu


def test_birincili_silinen_binaya_yeni_ust_hat_primary(tam_servis):
    tam_servis.baglanti_sil("ornek", "L6")                                     # X'in birincili; yalnız L7 (BACKUP)
    s = tam_servis.baglanti_ekle("ornek", {"uclar": ["X-AS01", "C1"]})          # collapsed core da olur
    assert (s.kayit["link_type"], s.kayit["primary_or_backup"]) == ("BUILDING_UPLINK", "PRIMARY")


@pytest.mark.parametrize("istek, hata", [
    ({"uclar": ["X-AS01", "YOK"]}, GecersizIstek),                          # uç yok
    ({"uclar": ["X-AS01", "Y-AS01"]}, GecersizIstek),                       # erişim katmanı transit (H2-K4)
    ({"uclar": ["D1", "D2"]}, GecersizIstek),                               # tanımsız tür
    ({"uclar": ["X-AS01", "X-AS01"]}, GecersizIstek),                       # T4 kendine
    ({"uclar": ["X-AS01", "X-AS02"]}, Cakisma),                             # T5: L8 zaten var
    ({"uclar": ["X-AP1", "X-AS02"]}, Cakisma),                              # dolu port (AP 1/1)
    ({"uclar": ["X-AS01", "X-AS02"], "link_id": "L1"}, Cakisma),            # kod var
    ({"uclar": ["Y-AS01", "D2"], "yedek": False}, Cakisma),                 # iki PRIMARY (üst hat sınırı)
    ({"uclar": ["C1", "C2"], "yedek": True}, GecersizIstek),                # çekirdek arası hatta yedek yok
])
def test_baglanti_ekle_hatalari_hicbir_sey_yazilmaz(tam_servis, tam_depo, istek, hata):
    with pytest.raises(hata):
        tam_servis.baglanti_ekle("ornek", istek)
    assert tam_depo.uygulanan == []


def test_yedek_birincil_yer_degistirme_tek_listede_ve_geri(tam_servis, tam_depo):
    once = [dict(l) for l in tam_depo.model.baglantilar]
    s = tam_servis.baglanti_guncelle("ornek", "L7", {"yedek": False})           # L7 BACKUP → PRIMARY
    assert [(d.kod, d.veri) for _, d in tam_depo.uygulanan[-1]] == \
           [("L7", {"primary_or_backup": "PRIMARY"}), ("L6", {"primary_or_backup": "BACKUP"})]
    assert s.uyarilar == [] and s.ozet["sonra"]["yedeksiz_bina"] == s.ozet["once"]["yedeksiz_bina"]
    tam_servis.baglanti_guncelle("ornek", "L7", {"yedek": True})
    assert tam_depo.model.baglantilar == once


def test_baglanti_guncelle_srlg_ve_hatalar(tam_servis, tam_depo):
    assert tam_servis.baglanti_guncelle("ornek", "L8", {"srlg": "KANAL-3"}).kayit["srlg"] == "KANAL-3"
    with pytest.raises(GecersizIstek, match="yalnız üst hatlarda"):
        tam_servis.baglanti_guncelle("ornek", "L8", {"yedek": True})
    with pytest.raises(KayitBulunamadi):
        tam_servis.baglanti_guncelle("ornek", "YOK", {"srlg": "x"})
    n = len(tam_depo.uygulanan)
    tam_servis.baglanti_guncelle("ornek", "L6", {"yedek": False})              # zaten PRIMARY: yazılmaz
    assert len(tam_depo.uygulanan) == n


def test_baglanti_sil_200_govdeli_uyari(tam_servis):
    s = tam_servis.baglanti_sil("ornek", "L11")                                 # Y'nin tek bina hattı
    assert s.kayit == {"silinen": {"baglanti": "L11"}} and s.ozet["sonra"]["cevrimdisi_bina"] == 1
    with pytest.raises(KayitBulunamadi):
        tam_servis.baglanti_sil("ornek", "L11")


# --- katalog (H3 P7a, ADR-033): Docker'sız servis yolu; SQL ile aynısı tests/firat/test_firat_katalog.py ---------

KATALOG_YENI = {"model": "48 port erişim switch'i, 10G uplink", "tur": "ACCESS", "port_sayisi": 48,
                "port_hizi_gbps": 1, "uplink_sayisi": 4, "uplink_hizi_gbps": 10, "birim_fiyat": 60000}


def test_katalog_modeli_ekle_onbellegi_temizler_surum_artmaz(servis, depo):
    onceki = servis.onbellek.getir("ornek")
    s = servis.katalog_modeli_ekle("ornek", KATALOG_YENI)
    assert s.kayit["model"] == KATALOG_YENI["model"] and s.kayit["kullanim"] == 0 and s.kayit["genel"] is False
    assert depo.surum == 1 and depo.uygulanan == []                       # katalog topoloji değil
    assert servis.onbellek.getir("ornek") is not onceki
    assert servis.onbellek.getir("ornek").ag.katalog[-1]["model"] == KATALOG_YENI["model"]


def test_katalog_hatalari_422_409_ve_hicbir_sey_yazilmaz(servis, depo):
    with pytest.raises(GecersizIstek) as h:
        servis.katalog_modeli_ekle("ornek", {**KATALOG_YENI, "birim_fiyat": -1})
    assert [(b.kural, b.alan) for b in h.value.hatalar] == [("katalog-fiyat", "birim_fiyat")]
    with pytest.raises(Cakisma):
        servis.katalog_modeli_ekle("ornek", {**KATALOG_YENI, "model": "erişim switch 48×1G + 4×10G"})
    assert len(depo.katalog()) == 5


def test_katalog_ekleme_csv_deposunda_405():
    s = TopolojiServisi(KampusOnbellegi(lambda kod: CsvDeposu(VERI)), CsvKampusDeposu("firat", "Fırat"))
    with pytest.raises(SaltOkunurDepo):
        s.katalog_modeli_ekle("firat", KATALOG_YENI)
