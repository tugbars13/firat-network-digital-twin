"""alan/overture_kampus.py ve ortak alan/harita_kaynakli_kampus.py (ADR-035).

YALNIZ uydurma örnekle (overture_ornek.py; 13 Aralık kararı: gerçek Fırat verisi test klasörüne girmez). Ağ ve
veritabanı yok. Ne sınanıyor? Sınır içindeki bütün binalar alınır (eşik 0), eşik verilirse adsız/yersiz/sınıfsız küçük
yapı elenir; ad önceliği (kendi adı → bina kategorili, güvenilir yer → "Adsız yapı") ve adın kaynağı; tür ve kat; şekil
gerçek ölçek ve atıf; her bina ağ kapsamı dışında; ortak modülün OSM ile aynı davranışı.
"""
import pytest

from backend.app.alan.bina_turu import BinaTuru
from backend.app.alan.harita_kaynakli_kampus import AD_ELLE, AD_VARSAYILAN, ad_kaynagi_guncellemesi, parcalarda_mi
from backend.app.alan.osm_kampus import OsmKampusHatasi, OsmKimligi, osm_kampusu_donustur, sinir_cikar, sinir_sorgusu
from backend.app.alan.overture_kampus import (OVERTURE_ATIF, OvertureKampusHatasi, ad_veren_yerler, geojson_parcalari,
                                              overture_kampusu_donustur)
from backend.tests.alan import osm_ornek as o
from backend.tests.alan import overture_ornek as ov

SINIR = OsmKimligi("way", 100)
SURUM = "2026-11-18.0"


def donustur(binalar=ov.BINALAR, yerler=ov.YERLER, **kw):
    return overture_kampusu_donustur(binalar, yerler, ov.sinir_geometrisi(), SINIR, "2026-12-12T20:18:20Z", SURUM, **kw)


@pytest.fixture(scope="module")
def k():
    return donustur()


def bina(k, overture_id):
    return next(b for b in k.binalar if b["ek"]["overture"]["id"] == overture_id)


# --- hangi binalar alınır ------------------------------------------------------------------------

def test_sinir_icindeki_butun_binalar_alinir(k):
    """Varsayılan eşik 0: 9 bina; dışarıdaki 1 sayılır; nokta geometrili kayıt atlanır."""
    assert len(k.binalar) == 9 and k.disarida == 1 and k.elenen_kucuk == 0
    assert k.kucuk_yapi == 3                              # 100 m² altı: yalnız bilgi, hepsi alındı
    assert k.kaynak_sayilari == {"OpenStreetMap": 3, "Microsoft ML Buildings": 5, "Google Open Buildings": 1}


def test_esik_adsiz_kucuk_yapiyi_eler_adli_ya_da_sinifliyi_tutar():
    k = donustur(en_kucuk_alan_m2=100)
    ids = {b["ek"]["overture"]["id"] for b in k.binalar}
    assert k.elenen_kucuk == 1 and "ov-kucuk-adsiz" not in ids
    assert {"ov-kucuk-yerli", "ov-kucuk-sinifli"} <= ids and k.kucuk_yapi == 2


def test_kaynak_suzgeci():
    k = donustur(kaynaklar={"OpenStreetMap"})
    assert len(k.binalar) == 3 and k.elenen_kaynak == 6


def test_sinirda_bina_yoksa_ve_bozuk_dosya_hata():
    with pytest.raises(OvertureKampusHatasi, match="bina yok"):
        donustur(binalar={"type": "FeatureCollection", "features": [ov.DISARIDA]})
    with pytest.raises(OvertureKampusHatasi, match="FeatureCollection"):
        donustur(binalar=[])


# --- ad, tür, kat ---------------------------------------------------------------------------------

@pytest.mark.parametrize("kimlik, ad, kaynak", [
    ("ov-osm-adli", "Kurgu Mühendislik Fakültesi", "OpenStreetMap"),                  # kendi adı
    ("ov-veteriner", "Kurgu Üniversitesi Veteriner Fakültesi", "Meta (Overture yerleri)"),  # ATM ve düşük güven değil
    ("ov-kitaplik", "Kurgu Merkez Kitaplığı", "AllThePlaces (Overture yerleri)"),
    ("ov-dusuk-guven", None, AD_VARSAYILAN),                                         # güven 0,6 < 0,7
    ("ov-google", None, AD_VARSAYILAN),                                              # names "null" metni
])
def test_ad_onceligi_ve_kaynagi(k, kimlik, ad, kaynak):
    b = bina(k, kimlik)
    assert b["ad_kaynagi"] == kaynak
    assert b["ad"] == (ad or "Adsız yapı")


def test_kampus_disindaki_yer_ad_vermez():
    yerler = ad_veren_yerler(ov.YERLER)
    assert {y.ad for y in yerler} == {"Kurgu Üniversitesi Veteriner Fakültesi", "Kurgu Merkez Kitaplığı",
                                      "Kurgu Isı Merkezi", "Kurgu Dış Kampüs Fakültesi"}   # süzgeç: kategori + güven
    assert "y-disari" not in {b["ek"].get("ad_yeri", {}).get("id") for b in donustur().binalar}


@pytest.mark.parametrize("kimlik, tur", [
    ("ov-osm-adli", BinaTuru.FAKULTE), ("ov-veteriner", BinaTuru.FAKULTE), ("ov-kitaplik", BinaTuru.KUTUPHANE),
    ("ov-dusuk-guven", BinaTuru.BELIRSIZ), ("ov-kucuk-sinifli", BinaTuru.DIGER)])
def test_tur(k, kimlik, tur):
    assert bina(k, kimlik)["tur"] == tur


def test_kat_kaynaktan_yoksa_varsayim(k):
    assert (bina(k, "ov-avlulu")["kat"], bina(k, "ov-avlulu")["ek"]["kat_kaynaktan"]) == (4, True)
    assert (bina(k, "ov-kitaplik")["kat"], bina(k, "ov-kitaplik")["ek"]["kat_kaynaktan"]) == (2, False)
    assert k.varsayilan_katli == 8
    assert bina(donustur(varsayilan_kat=3), "ov-kitaplik")["kat"] == 3


# --- kayıt, şekil, atıf, ağ kapsamı -----------------------------------------------------------------

def test_her_bina_ag_kapsami_disinda_ve_bos(k):
    assert all(b["ag_kapsaminda"] is False and b["kullanici"] == 0 and b["kritik"] is False for b in k.binalar)


def test_kodlar_benzersiz_ve_sirali(k):
    kodlar = [b["kod"] for b in k.binalar]
    assert kodlar == [f"B{i:02d}" for i in range(1, 10)]


def test_ek_alanlari_kaynak_izi(k):
    e = bina(k, "ov-osm-adli")["ek"]
    assert e["overture"] == {"id": "ov-osm-adli", "surum": SURUM, "kaynak": "OpenStreetMap", "kayit": "w501@2",
                             "lisans": "ODbL-1.0", "sinif": "university"}
    assert e["osm"] == "way/501" and e["alan_m2"] > 10000
    assert bina(k, "ov-veteriner")["ek"]["ad_yeri"]["id"] == "y-vet"


def test_sekil_gercek_olcek_ve_atif(k):
    b = bina(k, "ov-avlulu")
    p = k.sekiller[b["kod"]]["properties"]
    assert p["gercek"] is True and p["sablon"] == "GERCEK" and p["kaynak"] == "OpenStreetMap"
    assert p["atif"].startswith(OVERTURE_ATIF) and SURUM in p["atif"] and "ODbL-1.0" in p["atif"]
    assert p["parcalar"][0]["delik"] is not None and p["yukseklik_m"] == 14.0     # 4 kat × 3,5 m


def test_konum_avlunun_icinde_degil_alan_merkezi(k):
    b = bina(k, "ov-avlulu")
    parcalar = geojson_parcalari(ov.AVLULU["geometry"])
    assert len(parcalar) == 1 and len(parcalar[0][1]) == 1
    assert 0.002 < b["boylam"] < 0.0035 and 0.004 < b["enlem"] < 0.006


def test_kaynak_metni_aciklama_ek(k):
    assert "Overture Maps 2026-11-18.0" in k.kaynak_metni and "way/100" in k.kaynak_metni
    assert "ağ kapsamı dışında" in k.aciklama and "sentetik" in k.aciklama
    assert k.ek["kaynak"] == "overture" and k.ek["overture"]["kucuk_yapi_100_m2_alti"] == 3


def test_ayni_girdi_ayni_sonuc():
    assert donustur().binalar == donustur().binalar


# --- ortak modül ve OSM ---------------------------------------------------------------------------

def test_osm_kayitlari_da_ad_kaynagi_ve_kapsam_tasir():
    k = osm_kampusu_donustur(o.TAM, SINIR)
    adli = next(b for b in k.binalar if b["ek"]["osm"] == "way/203")
    adsiz = next(b for b in k.binalar if b["ek"]["osm"] == "way/201")
    assert (adli["ad_kaynagi"], adsiz["ad_kaynagi"]) == ("OpenStreetMap", AD_VARSAYILAN)
    assert all(b["ag_kapsaminda"] is False for b in k.binalar)


def test_sinir_cikar_ve_sorgusu():
    geo, tarih = sinir_cikar(o.yanit(), SINIR)
    assert geo["type"] == "Polygon" and tarih == "2026-12-12T20:18:20Z"
    with pytest.raises(OsmKampusHatasi, match="sınırı way/100 yok"):
        sinir_cikar(o.yanit(sinir=None), SINIR)
    s = sinir_sorgusu(OsmKimligi("way", 438269427))
    assert "way(438269427)" in s and "building" not in s


def test_parcalarda_mi_avluyu_disarida_sayar():
    parcalar = geojson_parcalari(ov.AVLULU["geometry"])
    assert parcalarda_mi((0.0022, 0.005), parcalar) and not parcalarda_mi((0.00275, 0.005), parcalar)


@pytest.mark.parametrize("eski, alanlar, beklenen", [
    ({"ad": "Adsız yapı", "ad_kaynagi": "varsayılan"}, {"ad": "Kütüphane"}, {"ad_kaynagi": AD_ELLE}),
    ({"ad": "Adsız yapı", "ad_kaynagi": "varsayılan"}, {"ad": "Adsız yapı"}, {}),          # ad aynı
    ({"ad": "Adsız yapı", "ad_kaynagi": "varsayılan"}, {"kat": "4"}, {}),              # ad yok
    ({"ad": "Mühendislik"}, {"ad": "Yeni ad"}, {}),                                # Fırat CSV: sütun yok
])
def test_ad_elle_degisince_kaynak_elle(eski, alanlar, beklenen):
    assert ad_kaynagi_guncellemesi(eski, alanlar) == beklenen
