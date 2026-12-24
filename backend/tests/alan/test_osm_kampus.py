"""alan/osm_kampus.py: Overpass yanıtı → kampüs sınırı + bina kayıtları + şekiller (ADR-034).

Uydurma, küçük bir yanıtla (osm_ornek.py) çalışır: ağ ve veritabanı yok. Gerçek Fırat verisiyle uçtan uca deneme
tests/servisler/test_osm_aktarim_servisi.py'de değil, elle yapılır (OSM verisi zamanla değişir; test sabit kalmalı).
"""
import pytest

from backend.app.alan.bina_turu import BinaTuru
from backend.app.alan.osm_kampus import (OSM_KAYNAGI, VARSAYILAN_KAT, OsmKampusHatasi, OsmKimligi, alan_merkezi,
                                         bina_turu_cikar, kat_cikar, osm_kampusu_donustur, osm_kimligi_coz,
                                         overpass_sorgusu)
from backend.tests.alan import osm_ornek as o

SINIR = OsmKimligi("way", 100)


@pytest.fixture(scope="module")
def k():
    return osm_kampusu_donustur(o.TAM, SINIR)


def bina(k, osm):
    return next(b for b in k.binalar if b["ek"]["osm"] == osm)


# --- kimlik ve sorgu ----------------------------------------------------------------------------

@pytest.mark.parametrize("metin, beklenen", [
    ("438269427", OsmKimligi("way", 438269427)), ("way/438269427", OsmKimligi("way", 438269427)),
    ("relation/12", OsmKimligi("relation", 12)), ("r/12", OsmKimligi("relation", 12)), (" way/5 ", OsmKimligi("way", 5))])
def test_kimlik_cozulur(metin, beklenen):
    assert osm_kimligi_coz(metin) == beklenen


@pytest.mark.parametrize("metin", ["", "node/5", "way/abc", "way/", "firat"])
def test_gecersiz_kimlik(metin):
    with pytest.raises(OsmKampusHatasi):
        osm_kimligi_coz(metin)


def test_sorgu_siniri_ve_alanindaki_binalari_ister():
    s = overpass_sorgusu(OsmKimligi("way", 438269427))
    assert "way(438269427)" in s and "map_to_area" in s and 'way["building"](area.k)' in s
    assert 'relation["building"](area.k)' in s and "out geom" in s
    assert "rel(12)" in overpass_sorgusu(OsmKimligi("relation", 12))


# --- dönüşüm ------------------------------------------------------------------------------------

def test_her_cizim_bir_bina_bozuk_cizim_atlanir(k):
    assert len(k.binalar) == 5                      # 6 bina öğesinden bozuk olan (204) atlandı
    assert "way/204" not in {b["ek"]["osm"] for b in k.binalar}
    assert set(k.sekiller) == {b["kod"] for b in k.binalar}


def test_kod_sirasi_kuzeyden_guneye_seritte_batidan_doguya(k):
    """KUZEY (enlem 0,0085) en üstte; avlulu (0,005) ortada; güney şeridinde batıdan doğuya 201, 202, 205."""
    assert [(b["kod"], b["ek"]["osm"]) for b in k.binalar] == [
        ("B01", "way/203"), ("B02", "relation/301"),
        ("B03", "way/201"), ("B04", "way/202"), ("B05", "way/205")]


def test_kod_genisligi_bina_sayisina_gore():
    """100'den çok binada üç hane: B001 … (sıralama bozulmasın, kod 10 karakteri geçmesin)."""
    ogeler = [{"type": "way", "id": 1000 + i, "tags": {"building": "yes"},
               "geometry": o.kare(0.00005 * i, 0.001, 0.00005 * i + 0.00003, 0.00103)} for i in range(120)]
    k = osm_kampusu_donustur(o.yanit(*ogeler), SINIR)
    assert k.binalar[0]["kod"] == "B001" and k.binalar[-1]["kod"] == "B120"


def test_ad_osm_adi_yoksa_adsiz_yapi(k):
    assert bina(k, "way/203")["ad"] == "Kurgu Mühendislik Fakültesi"
    assert bina(k, "way/201")["ad"] == "Adsız yapı"      # numara verilmez (ADR-038)


def test_konum_alan_merkezi(k):
    b = bina(k, "way/201")                          # 0,001–0,003 × 0,001–0,002 dikdörtgen
    assert (b["boylam"], b["enlem"]) == pytest.approx((0.002, 0.0015))
    assert b["konum_kaynagi"] == "OpenStreetMap şekil merkezi (way/201)"


def test_avlulu_binada_merkez_ve_delik(k):
    """Dış 0,002–0,006 × 0,004–0,006, avlu 0,003–0,004 × 0,0045–0,0055: avlu batıda olduğu için merkez doğuya kayar."""
    b = bina(k, "relation/301")
    assert b["enlem"] == pytest.approx(0.005)
    assert b["boylam"] > 0.004                       # dış karenin merkezi 0,004; avlu batıdan alan götürdü
    parca = k.sekiller[b["kod"]]["properties"]["parcalar"][0]
    assert parca["delik"] and len(parca["delik"]) == 1
    assert k.sekiller[b["kod"]]["geometry"]["type"] == "Polygon" and len(k.sekiller[b["kod"]]["geometry"]["coordinates"]) == 2


def test_alan_merkezi_kose_ortalamasi_degil():
    """Bir kenarı sık köşeli L: köşe ortalaması sık kenara kayardı; alan merkezi kaymaz."""
    kare = [(0.0, 0.0), (0.5, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]   # alt kenarda fazladan köşe
    enlem, boylam = alan_merkezi([(kare, [])])
    assert (enlem, boylam) == pytest.approx((0.5, 0.5))


@pytest.mark.parametrize("etiketler, tur", [
    ({"building": "yes"}, BinaTuru.BELIRSIZ),
    ({"building": "university"}, BinaTuru.BELIRSIZ),              # üniversite binası ≠ fakülte (rektörlük de olabilir)
    ({"building": "yes", "name": "FIRAT ÜNİVERSİTESİ MİMARLIK FAKÜLTESİ"}, BinaTuru.FAKULTE),
    ({"building": "yes", "amenity": "library"}, BinaTuru.KUTUPHANE),
    ({"building": "yes", "leisure": "fitness_centre"}, BinaTuru.SPOR_TESISI),
    ({"building": "hospital"}, BinaTuru.HASTANE),
    ({"building": "dormitory"}, BinaTuru.YURT),
    ({"building": "yes", "amenity": "canteen"}, BinaTuru.YEMEKHANE),
    ({"building": "apartments"}, BinaTuru.DIGER),
    ({"building": "mosque", "amenity": "place_of_worship"}, BinaTuru.DIGER),
    ({"building": "yes", "amenity": "place_of_worship"}, BinaTuru.DIGER),
])
def test_tur_yalniz_binanin_kendi_etiketlerinden(etiketler, tur):
    assert bina_turu_cikar(etiketler) == tur


@pytest.mark.parametrize("etiket, beklenen", [
    (None, (VARSAYILAN_KAT, False)), ("4", (4, True)), ("3;4", (3, True)), ("2.5", (2, True)), ("2,5", (2, True)),
    ("0", (VARSAYILAN_KAT, False)), ("çok", (VARSAYILAN_KAT, False)), ("", (VARSAYILAN_KAT, False))])
def test_kat_osmden_yoksa_tasarim_varsayimi(etiket, beklenen):
    etiketler = {"building": "yes"} | ({"building:levels": etiket} if etiket is not None else {})
    assert kat_cikar(etiketler) == beklenen


def test_varsayilan_kat_degistirilebilir_ve_sayilir():
    k = osm_kampusu_donustur(o.TAM, SINIR, varsayilan_kat=3)
    assert bina(k, "way/201")["kat"] == 3 and bina(k, "way/202")["kat"] == 4
    assert k.varsayilan_katli == 3                  # 201, 203, 301 (202 ve 205'te etiket var)


def test_bina_alanlari_bos_ve_bilinen_degerler(k):
    b = bina(k, "way/202")
    assert (b["tur"], b["kat"], b["kullanici"], b["kritik"]) == ("Kütüphane", 4, 0, False)
    assert b["ek"]["osm_etiketleri"]["amenity"] == "library" and b["ek"]["osm_kat_etiketi"] is True
    assert "bolge" not in b and "yerleske" not in b


def test_sekil_3b_bicimi_ve_atif(k):
    f = k.sekiller[bina(k, "way/202")["kod"]]
    p = f["properties"]
    assert (p["kaynak"], p["sablon"], p["osm"]) == (OSM_KAYNAGI, "OSM", "way/202")
    assert "OpenStreetMap" in p["atif"] and "ODbL" in p["atif"]
    assert p["kat"] == 4 and p["yukseklik_m"] == 14.0 and p["parcalar"][0]["yukseklik_m"] == 14.0
    halka = p["parcalar"][0]["d_poligon"]
    assert halka[0] == halka[-1] and halka[0] == [0.006, 0.001]    # kapalı, [boylam, enlem]


def test_sinir_ve_kaynak(k):
    assert k.sinir["type"] == "Polygon" and k.sinir["coordinates"][0][0] == [0.0, 0.0]
    assert k.osm_tarihi == "2026-12-12T20:18:20Z"
    assert k.kaynak_metni == ("OpenStreetMap way/100, veri tarihi 2026-12-12T20:18:20Z; "
                              "© OpenStreetMap katkıcıları (ODbL)")


def test_sinir_bina_olarak_sayilmaz():
    sinir = {**o.SINIR, "tags": {"building": "university"}}
    k = osm_kampusu_donustur(o.yanit(o.GUNEY_BATI, sinir=sinir), SINIR)
    assert [b["ek"]["osm"] for b in k.binalar] == ["way/201"]


def test_parcali_iliski_uyesi_atlanir_ve_sayilir():
    iliski = {"type": "relation", "id": 302, "tags": {"building": "yes"},
              "members": [{"type": "way", "role": "outer", "geometry": o.kare(0.001, 0.007, 0.002, 0.008)},
                          {"type": "way", "role": "outer", "geometry": o.kare(0.003, 0.007, 0.004, 0.008)[:3]}]}
    k = osm_kampusu_donustur(o.yanit(iliski), SINIR)
    assert k.atlanan_uye == 1 and len(k.sekiller["B01"]["properties"]["parcalar"]) == 1


def test_sinir_yoksa_hata():
    with pytest.raises(OsmKampusHatasi, match="sınırı way/100 yok"):
        osm_kampusu_donustur(o.yanit(o.GUNEY_BATI, sinir=None), SINIR)


def test_sinirda_bina_yoksa_hata():
    with pytest.raises(OsmKampusHatasi, match="building"):
        osm_kampusu_donustur(o.yanit(o.BOZUK), SINIR)


def test_ayni_yanit_ayni_sonuc():
    """Tekrarlanabilirlik: aynı veriden aynı kodlar (yeniden içe aktarmada numaralar kaymasın)."""
    a = osm_kampusu_donustur(o.TAM, SINIR)
    b = osm_kampusu_donustur(o.yanit(*reversed(o.TAM["elements"][1:])), SINIR)
    assert [x["ek"]["osm"] for x in a.binalar] == [x["ek"]["osm"] for x in b.binalar]
