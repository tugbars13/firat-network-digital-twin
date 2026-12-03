"""alan/kurallar.py, bina kuralları (H2 2b): her kural için bir "bozuk" ve bir "sağlam" örnek.

TekVeriMerkezi (CAKISMA → 409), K7 yedek hat eksik, K2 AP ve K5 switch önerinin altında (UYARI).
Küçük sentetik "tam" kampüs (ornek_ag.tam_kampus); Fırat'ta bu kuralların hiç bulgu üretmediği
test_firat_kurallari_bulgu_uretmez ile sınanır.
"""
from pathlib import Path

import pytest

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
    assert b[0].mesaj == "X: K7'ye göre birincil + yedek bina hattı gerekli (kullanıcı ≥ 1.500); yalnız birincil hat var"


def test_k7_yalniz_yedegi_kalan_bina_da_tek_hatlidir():
    liste = [("baglanti", Degisiklik("sil", "L6", None))]
    sonra = SAGLAM.uygula(liste)
    b = yeni_bulgular([YedekGerekenBinaYedeksiz()], SAGLAM, sonra, liste)
    assert [x.oge for x in b] == ["X"] and b[0].mesaj.endswith("; yalnız yedek hat var")


def test_k7_kritik_yapilan_tek_hatli_bina_uyari():
    liste = [("bina", Degisiklik("guncelle", "Y", {"kritik": "True"}))]
    b = yeni_bulgular([YedekGerekenBinaYedeksiz()], SAGLAM, SAGLAM.uygula(liste), liste)
    assert [x.oge for x in b] == ["Y"] and "kritik hizmet" in b[0].mesaj


def test_k7_yeni_buyuk_bina_hatsiz_uyari():
    b = bulgular(YedekGerekenBinaYedeksiz(), ekle_bina(kod="Z", kullanici=2000))
    assert b == [("Z", Seviye.UYARI)]
    # /docs bulgu 2 (3 Aralık): mesaj "hiç bina hattı var" diyordu
    liste = ekle_bina(kod="Z", kullanici=2000)
    m = yeni_bulgular([YedekGerekenBinaYedeksiz()], SAGLAM, SAGLAM.uygula(liste), liste)[0].mesaj
    assert m.endswith("; hiç bina hattı yok") and " var" not in m.split(";")[1]
    assert bulgular(YedekGerekenBinaYedeksiz(), ekle_bina(kod="Z", kullanici=100)) == []


# --- K2 / K5 ----------------------------------------------------------------------------------

def test_k2_k5_yeni_bos_bina_uyari_mesajda_sayilar():
    """3 katlı, 0 kullanıcılı bina: AP önerisi max(0, 3) = 3; port ⌈3 × 1,2⌉ = 4 → switch max(3, 1) = 3."""
    liste = ekle_bina(kod="Z", kat=3)
    sonra = SAGLAM.uygula(liste)
    ap = yeni_bulgular([ApOnerininAltinda()], SAGLAM, sonra, liste)
    sw = yeni_bulgular([SwitchOnerininAltinda()], SAGLAM, sonra, liste)
    assert [(b.oge, b.kural, b.mesaj) for b in ap] == [("Z", "K2-ap-eksik", "Z: 0 AP var, K2 kuralı 3 AP öneriyor")]
    assert [(b.oge, b.kural, b.mesaj) for b in sw] == [("Z", "K5-switch-eksik", "Z: 0 switch var, K5 kuralı 3 switch öneriyor")]


def test_k2_k5_oneri_kadar_cihazi_olan_bina_saglam():
    liste = ekle_bina(kod="Z") + [
        ("cihaz", Degisiklik("ekle", "Z-AS01", {"device_id": "Z-AS01", "device_type": "ACCESS", "building_id": "Z"})),
        ("cihaz", Degisiklik("ekle", "Z-AP01", {"device_id": "Z-AP01", "device_type": "AP", "building_id": "Z"}))]
    assert bulgular(ApOnerininAltinda(), liste) == [] and bulgular(SwitchOnerininAltinda(), liste) == []


def test_firat_kurallari_yalniz_rapordaki_spof_ve_20_1():
    """Fırat (ve Senaryo B) bina, cihaz, IP, port, kablo kurallarına uyar: bu kurallar mevcut veride hiç
    bulgu üretmez, böylece ilgisiz bir yazmanın yanıtı gürültüsüz kalır. Durum kuralları (4b) ise doğrulama
    raporundaki sorunları listeler: A'da 25 SPOF ve 20:1'i aşan 9 bina (docs/dogrulama_raporu.md ile aynı)."""
    from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, KABLO_TURLERI, kablo_kaydi, katalog_kaydi
    for klasor in (VERI, VERI / "senaryo_b"):
        d = CsvDeposu(klasor, bina_klasoru=VERI)
        m = AgModeli(d.binalar(), d.cihazlar(), d.baglantilar(), KampusAyarlari(),
                     {"BIDB": {"ap": 6, "kablolu": 60, "sw": 2}},
                     tuple(katalog_kaydi(k) for k in CIHAZ_KATALOGU), kablolar=tuple(kablo_kaydi(k) for k in KABLO_TURLERI))
        assert m.veri_merkezi == "BIDB"
        bulgular_ = denetle(VARSAYILAN_KURALLAR, m, m, [])
        assert {b.kural for b in bulgular_} == {"SPOF", "20:1-asimi"}
        if klasor == VERI:
            assert sum(b.kural == "SPOF" for b in bulgular_) == 25
            assert sum(b.kural == "20:1-asimi" for b in bulgular_) == 9


# --- T8 ve cihaz yerleşimi (H2 3a) -----------------------------------------------------------

from backend.app.alan.kurallar import CihazBinadaVeKatta, YonetimIpBenzersiz, YonetimIpGecerli  # noqa: E402


def yeni_cihaz(kod="X-AS03", bina="X", ip="10.1.4.3", kat="1"):
    return [("cihaz", Degisiklik("ekle", kod, {"device_id": kod, "device_type": "ACCESS", "building_id": bina,
                                                "management_ip": ip, "floor": kat}))]


def test_t8_ip_kurallari_saglam():
    for k in (YonetimIpGecerli(), YonetimIpBenzersiz(), CihazBinadaVeKatta()):
        assert k.denetle(SAGLAM, SAGLAM, []) == []
    assert bulgular(YonetimIpGecerli(), yeni_cihaz()) == [] and bulgular(YonetimIpBenzersiz(), yeni_cihaz()) == []


@pytest.mark.parametrize("ip, parca", [("8.8.8.8", "özel bir adres değil"), ("10.0.0.999", "geçerli bir IP")])
def test_t8_genel_ya_da_bozuk_ip_gecersiz(ip, parca):
    liste = yeni_cihaz(ip=ip)
    b = yeni_bulgular([YonetimIpGecerli()], SAGLAM, SAGLAM.uygula(liste), liste)
    assert [(x.oge, x.seviye) for x in b] == [("X-AS03", Seviye.GECERSIZ)] and parca in b[0].mesaj


def test_t8_ayni_ip_iki_cihazda_cakisma_deger_olarak_karsilastirilir():
    b = bulgular(YonetimIpBenzersiz(), yeni_cihaz(ip="10.1.4.1"))          # X-AS01'in adresi
    assert b == [("X-AS01", Seviye.CAKISMA), ("X-AS03", Seviye.CAKISMA)]
    liste = [("cihaz", Degisiklik("guncelle", "Y-AP1", {"management_ip": "10.1.5.1"}))]   # Y-AS01'in adresi
    assert {o for o, _ in bulgular(YonetimIpBenzersiz(), liste)} == {"Y-AS01", "Y-AP1"}


def test_cihaz_binasi_yok_ya_da_kat_disi_gecersiz():
    assert bulgular(CihazBinadaVeKatta(), yeni_cihaz(bina="YOK")) == [("X-AS03", Seviye.GECERSIZ)]
    assert bulgular(CihazBinadaVeKatta(), yeni_cihaz(kat="4")) == [("X-AS03", Seviye.GECERSIZ)]   # X 3 katlı
    assert bulgular(CihazBinadaVeKatta(), yeni_cihaz(kat="3")) == []
    assert bulgular(CihazBinadaVeKatta(), yeni_cihaz(kat="")) == []        # katsız cihaz (çekirdek gibi)


def test_bina_kati_cihazlarin_altina_indirilemez():
    liste = [("bina", Degisiklik("guncelle", "X", {"kat": "1"}))]
    sonra = SAGLAM.uygula(yeni_cihaz(kat="3"))
    b = yeni_bulgular([CihazBinadaVeKatta()], sonra, sonra.uygula(liste), liste)
    assert [x.oge for x in b] == ["X-AS03"] and "1 katlı" in b[0].mesaj


def test_t8_ip_siz_cihaz_bulgu_uretmez():
    """H2-K12: IP'siz cihaz (boş adres) ne 'geçersiz' ne 'çakışma'dır; iki IP'siz cihaz da çakışmaz."""
    liste = yeni_cihaz(kod="X-AS03", ip="") + yeni_cihaz(kod="X-AS04", ip="")
    for k in (YonetimIpGecerli(), YonetimIpBenzersiz()):
        assert bulgular(k, liste) == []


# --- port dolu (karar 6, H2-K6) ----------------------------------------------------------------

from backend.app.alan.kurallar import PortDolu  # noqa: E402
from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, katalog_kaydi  # noqa: E402

KATALOGLU = AgModeli(*tam_kampus(), KampusAyarlari(), {}, tuple(katalog_kaydi(k) for k in CIHAZ_KATALOGU))


def kablo_ekle(kod, a, b):
    return [("baglanti", Degisiklik("ekle", kod, {"link_id": kod, "source_device": a, "target_device": b,
                                                   "link_type": "AP_ACCESS", "primary_or_backup": "PRIMARY"}))]


def port_bulgulari(model, liste):
    return [(b.oge, b.seviye) for b in yeni_bulgular([PortDolu()], model, model.uygula(liste), liste)]


def test_port_dolu_saglam_bos_portlu_cihazlar():
    assert PortDolu().denetle(KATALOGLU, KATALOGLU, []) == []
    assert port_bulgulari(KATALOGLU, kablo_ekle("L99", "X-AS01", "Y-AS01")) == []


def test_tek_portlu_ap_ye_ikinci_kablo_cakisma():
    b = port_bulgulari(KATALOGLU, kablo_ekle("L99", "X-AP1", "X-AS02"))
    assert b == [("X-AP1", Seviye.CAKISMA)]
    sonra = KATALOGLU.uygula(kablo_ekle("L99", "X-AP1", "X-AS02"))
    assert "2 kablo, 1 port" in PortDolu().denetle(KATALOGLU, sonra, kablo_ekle("L99", "X-AP1", "X-AS02"))[0].mesaj


def test_onceden_asilmis_cihaz_ilgisiz_yazmayi_engellemez_yeni_kabloyu_engeller():
    """Karar 6: içe aktarılan aşım yazmayı durdurmaz; ama o cihaza YENİ kablo HATA'dır (aynı kimlik olsa da)."""
    asilmis = KATALOGLU.uygula(kablo_ekle("L98", "X-AP1", "X-AS02"))        # X-AP1: 2/1 (içe aktarılmış gibi)
    assert port_bulgulari(asilmis, kablo_ekle("L99", "X-AS01", "Y-AS01")) == []
    assert port_bulgulari(asilmis, kablo_ekle("L99", "X-AP1", "Y-AS01")) == [("X-AP1", Seviye.CAKISMA)]


def test_kucuk_modele_gecis_kapasiteyi_asarsa_cakisma():
    kucuk = {**katalog_kaydi(CIHAZ_KATALOGU[2]), "model": "Erişim 2 port", "port_sayisi": 2, "uplink_sayisi": 0}
    m = AgModeli(*tam_kampus(), KampusAyarlari(), {}, KATALOGLU.katalog + (kucuk,))
    liste = [("cihaz", Degisiklik("guncelle", "X-AS01", {"model": "Erişim 2 port"}))]   # X-AS01'de 3 kablo
    assert port_bulgulari(m, liste) == [("X-AS01", Seviye.CAKISMA)]


# --- T5 aynı kablo (H2-K5) ve üst hat sınırı (4a) ------------------------------------------------

from backend.app.alan.kurallar import AyniKabloTekrari, UstHatSiniri  # noqa: E402


def hat_ekle(kod, a, b, tur, rol="PRIMARY"):
    return [("baglanti", Degisiklik("ekle", kod, {"link_id": kod, "source_device": a, "target_device": b,
                                                   "link_type": tur, "primary_or_backup": rol,
                                                   "fiber_length_m": ""}))]


def test_t5_ve_ust_hat_saglam():
    for k in (AyniKabloTekrari(), UstHatSiniri()):
        assert k.denetle(SAGLAM, SAGLAM, []) == []


def test_t5_ayni_iki_cihaz_ayni_tur_ters_yon_de_cakisma():
    b = bulgular(AyniKabloTekrari(), hat_ekle("L99", "X-AS02", "X-AS01", "ACCESS_RING"))   # L8'in tersi
    assert b == [("L8", Seviye.CAKISMA), ("L99", Seviye.CAKISMA)]


def test_ust_hat_iki_birincil_cakisma_birincil_ve_yedek_saglam():
    assert bulgular(UstHatSiniri(), hat_ekle("L99", "Y-AS01", "D2", "BUILDING_UPLINK", "BACKUP")) == []
    assert bulgular(UstHatSiniri(), hat_ekle("L99", "Y-AS01", "D2", "BUILDING_UPLINK")) == [("Y", Seviye.CAKISMA)]
    assert bulgular(UstHatSiniri(), hat_ekle("L99", "D1", "C2", "DIST_CORE", "BACKUP")) == [("D1", Seviye.CAKISMA)]


# --- 4b: kablo–mesafe (ADR-022), port aşımı (karar 6), SPOF, 20:1 ------------------------------

from backend.app.alan.kurallar import AsiriAbonelik, KabloMesafeSiniri, PortAsimi, TekHataNoktasi  # noqa: E402
from backend.app.depo.aktarim_eslemesi import KABLO_TURLERI, kablo_kaydi  # noqa: E402

KABLOLAR = tuple(kablo_kaydi(k) for k in KABLO_TURLERI)


def test_kablo_mesafe_tohum_sinirlarinda_saglam_kisa_sinirda_uyari():
    m = AgModeli(*tam_kampus(), KampusAyarlari(), kablolar=KABLOLAR)
    assert KabloMesafeSiniri().denetle(m, m, []) == []
    kisa = tuple({**k, "azami_uzunluk_m": 100} if k["ad"].startswith("Tek modlu") else k for k in KABLOLAR)
    k = AgModeli(*tam_kampus(), KampusAyarlari(), kablolar=kisa)
    b = KabloMesafeSiniri().denetle(k, k, [])
    binalar_arasi = [l["link_id"] for l in k.baglantilar if l["fiber_length_m"]]
    assert [x.oge for x in b] == binalar_arasi and all(x.seviye is Seviye.UYARI for x in b)
    assert "azami 100 m (tasarım varsayımı)" in b[0].mesaj


def test_kablo_mesafe_sinir_ya_da_liste_yoksa_denetlenmez():
    sinirsiz = tuple({**k, "azami_uzunluk_m": None} for k in KABLOLAR)
    for m in (AgModeli(*tam_kampus(), KampusAyarlari(), kablolar=sinirsiz), AgModeli(*tam_kampus())):
        assert KabloMesafeSiniri().denetle(m, m, []) == []


def test_port_asimi_durum_uyarisi():
    asilmis = KATALOGLU.uygula(kablo_ekle("L98", "X-AP1", "X-AS02"))
    assert [(b.oge, b.seviye) for b in PortAsimi().denetle(asilmis, asilmis, [])] == [("X-AP1", Seviye.UYARI)]
    assert PortAsimi().denetle(KATALOGLU, KATALOGLU, []) == []


def test_spof_kurali_ozetle_ayni_ve_yeni_spof_uyari():
    b = TekHataNoktasi().denetle(SAGLAM, SAGLAM, [])
    assert len(b) == SAGLAM.ozet["spof"] and {x.oge for x in b} == {"Y-AS01", "L11", "D1"}
    liste = [("baglanti", Degisiklik("sil", "L7", None))]           # X'in yedek hattı: X-AS01, L6, D1 tek nokta olur
    yeni = yeni_bulgular([TekHataNoktasi()], SAGLAM, SAGLAM.uygula(liste), liste)
    assert {x.oge for x in yeni} == {"X-AS01", "L6"} and all(x.seviye is Seviye.UYARI for x in yeni)


def test_spof_mesaji_tek_binada_binasini_cok_binada_binalarini():
    """/docs bulgu 2 taraması (3 Aralık): "ILH, ECZ, MIM binasını" → "binalarını"."""
    def mesaj(eleman, binalar):
        sahte = type("M", (), {"spof_listesi": [{"eleman": eleman, "cevrimdisi_bina": binalar, "kaybedilen_ap": 5}]})
        return TekHataNoktasi().denetle(None, sahte, [])[0].mesaj
    assert mesaj("Y-AS01", ["Y"]) == "Y-AS01: tek başına arızası Y binasını çevrimdışı bırakır (5 AP)"
    assert mesaj("D1", ["X", "Y"]) == "D1: tek başına arızası X, Y binalarını çevrimdışı bırakır (5 AP)"


def test_20_1_yeni_asim_uyari():
    # X (2 AP + 240 kablolu uç → 24,2:1) başta da aşıyor; Y'nin kullanıcısı artınca YENİ bulgu yalnız Y
    assert [b.oge for b in AsiriAbonelik().denetle(SAGLAM, SAGLAM, [])] == ["X"]
    liste = [("bina", Degisiklik("guncelle", "Y", {"kullanici": "200000"}))]    # kablolu uç patlar
    assert bulgular(AsiriAbonelik(), liste) == [("Y", Seviye.UYARI)]
