"""servisler/ag_profili_servisi.py (ADR-044): adlar dosyasına kapsam ve kullanıcı yazma. Veritabanı gerekmez."""
import pytest

from backend.app.alan.bina_adlari import BinaAdlariHatasi
from backend.app.servisler.ag_profili_servisi import kapsami_doldur
from backend.app.servisler.bina_adlari_servisi import dosyadan_oku
from backend.tests.servisler.test_bina_adlari_servisi import GERCEK

HALKA = [[39.0, 38.0], [39.001, 38.0], [39.001, 38.0005], [39.0, 38.0005], [39.0, 38.0]]      # ~4.860 m²


def kur(kod, ad, kaynak="elle", **ek):
    b = dict(kod=kod, ad=ad, tur="Belirsiz", kat="2", kullanici="0", kritik="False", ag_kapsaminda="False", ad_kaynagi=kaynak,
             enlem="38.0", boylam="39.0") | ek
    sekil = {"properties": {"kod": kod, "overture": f"ov-{kod}", "osm": "", "kaynak": "OpenStreetMap"},
             "geometry": {"type": "Polygon", "coordinates": [HALKA]}}
    return b, sekil


def doldur(ciftler, **ek):
    from backend.app.alan.bina_adlari import dosya_satirlari
    binalar, sekiller = [c[0] for c in ciftler], {"features": [c[1] for c in ciftler]}
    yeni, belirsiz = kapsami_doldur(dosya_satirlari(binalar, sekiller), binalar, sekiller, **ek)
    return {s["kod"]: s for s in yeni}, [s["kod"] for s in belirsiz]


def test_kapsam_kullanici_ve_belirsiz():
    s, belirsiz = doldur([kur("B1", "Makine Mühendisliği"), kur("B2", "Lojman"), kur("B3", "Gizemli Bina"),
                          kur("B4", "Acil Servis Hastanesi", "Meta (Overture yerleri)"), kur("B5", "Kültür Park", "Meta (Overture yerleri)"),
                          kur("VET", "Veteriner Fakültesi", kullanici="900", ag_kapsaminda="True"),
                          kur("MUH", "Mühendislik Fakültesi", kullanici="2200", ag_kapsaminda="True")],
                         hesapla={"MUH"}, kritik={"MUH", "B4"})
    assert s["B1"]["ag_kapsaminda"] == "True" and 800 < int(s["B1"]["kullanici"]) < 820
    assert s["B2"]["ag_kapsaminda"] == "True" and 380 < int(s["B2"]["kullanici"]) < 395        # konut: 25 m²/kullanıcı
    assert belirsiz == ["B3"] and s["B3"]["ag_kapsaminda"] == "False"
    assert s["B4"]["ag_kapsaminda"] == s["B4"]["kritik"] == "True" and "B5" not in s      # açık veriden gelen ad
    assert s["VET"]["kullanici"] == "900" and s["MUH"]["kullanici"] == s["B1"]["kullanici"] and s["MUH"]["kritik"] == "True"


def test_bilinmeyen_kod_reddedilir():
    with pytest.raises(BinaAdlariHatasi, match="YOK"):
        doldur([kur("B1", "Lojman")], kritik={"YOK"})


def test_depodaki_dosyada_kararlar():
    """25 Aralık kararları: B122 ve B155'in adı doğrulanamadı (dosyadan çıktı); okul ve yurt (ayrı kurum) kapsam dışı, lojmanlar konut ağında; MUH ve Acil kritik."""
    s = {x["kod"]: x for x in dosyadan_oku(GERCEK)}
    assert not {"B122", "B155"} & s.keys() and len(s) == 47
    assert {k for k, x in s.items() if x["ag_kapsaminda"] == "False"} == {"B209", "B245", "B274"}
    assert {k for k, x in s.items() if x["kritik"] == "True"} == {"BIDB", "REK", "KUT", "TIP", "MUH", "B106"}
    assert all(s[k]["kritik"] == "False" and int(s[k]["kullanici"]) > 0 for k in ("B092", "B125", "B233", "B317"))
    assert s["MUH"]["kullanici"] == "159" and s["B202"]["kullanici"] == "0"
