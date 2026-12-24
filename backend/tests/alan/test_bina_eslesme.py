"""alan/bina_eslesme.py (ADR-038): ad karşılaştırma, aday önerisi, uygunluk ve karar → değişiklik. Uydurma küçük kampüs.

Koordinatlar 0,001° ≈ 111 m olacak biçimde ekvator yakınında; her bina ≈ 55 × 55 m (≈ 3.000 m²)."""
import pytest

from backend.app.alan.bina_eslesme import (AD_ONAYLI, ONCEKI_DEGER, ad_uyuyor_mu, adaylari_oner, eslesme_degisikligi,
                                           geri_alma_degisikligi, kampus_uygun_mu, sekle_mesafe_m)
from backend.app.alan.fark import farki_uygula


def kare(x, y, k=0.0005):
    return [([(x, y), (x + k, y), (x + k, y + k), (x, y + k)], [])]


def ref(kod, ad, enlem=0.0, boylam=0.0, tur="Fakülte"):
    return {"kod": kod, "ad": ad, "tur": tur, "kat": "3", "kullanici": "900", "kritik": "True",
            "enlem": str(enlem), "boylam": str(boylam)}


def hedef(kod, ad="Adsız yapı", tur="Belirsiz"):
    return {"kod": kod, "ad": ad, "tur": tur, "kat": "2", "kullanici": "0", "kritik": "False",
            "ad_kaynagi": "varsayılan" if ad == "Adsız yapı" else "Meta (Overture yerleri)", "enlem": "9", "boylam": "9"}


@pytest.mark.parametrize("kod,ad,harita_adi,beklenen", [
    ("VET", "Veteriner Fakültesi", "Fırat Üniversitesi Veteriner Fakültesi", True),
    ("IIBF", "İktisadi ve İdari Bilimler Fakültesi", "Firat Universitesi Idari ve Iktisadi Bilimler Fakultesi", True),
    ("REK", "Rektörlük", "Fırat Üniversitesi Rektörlüğü", True),                 # ek ve ünsüz yumuşaması
    ("AKM", "Atatürk Kültür Merkezi", "Fırat Üniversitesi AKM", True),           # kısaltma = kod
    ("EGT", "Eğitim Fakültesi", "Eğitim Fakültesi A Blok", True),
    ("MUH", "Mühendislik Fakültesi", "Mühendislik Fakültesi Havuzu", False),     # havuz bina adı değil
    ("AKM", "Atatürk Kültür Merkezi", "Fırat Üniversitesi Kültür Park", False),
    ("FEN", "Fen Fakültesi", "Fırat Üniversitesi Tıp Fakültesi", False),         # yalnız genel sözcükler ortak
])
def test_ad_uyumu(kod, ad, harita_adi, beklenen):
    assert ad_uyuyor_mu(ref(kod, ad), hedef("B01", harita_adi)) is beklenen


def test_ad_veren_tur_adsiz_binayi_da_bulur():
    assert ad_uyuyor_mu(ref("KUT", "Merkez Kütüphane"), hedef("B01", tur="Kütüphane"))
    assert not ad_uyuyor_mu(ref("TIP", "Tıp Fakültesi"), hedef("B01", tur="Fakülte"))


def test_mesafe_sekle_gore():
    assert sekle_mesafe_m(0.0002, 0.0002, kare(0, 0)) == 0
    assert sekle_mesafe_m(0.0002, 0.0015, kare(0, 0)) == pytest.approx(111.3, abs=0.5)     # kenara, merkeze değil


def test_once_ad_sonra_konum():
    """Ad 300 m uzakta olsa da kazanır; adı bulunamayan en yakın adsız binaya gider; bir bina iki kez önerilmez."""
    s = {"B01": kare(0, 0), "B02": kare(0.003, 0), "B03": kare(0.001, 0)}
    a = adaylari_oner([ref("VET", "Veteriner Fakültesi"), ref("ECZ", "Eczacılık Fakültesi", 0.0002, 0.0002),
                       ref("ILH", "İlahiyat Fakültesi", 0.0002, 0.0004)],
                      [hedef("B01"), hedef("B02", "Kurgu Veteriner Fakültesi"), hedef("B03")], s)
    assert {k: (v.kod, v.neden) for k, v in a.items()} == {
        "VET": ("B02", "ad"), "ECZ": ("B01", "konum"), "ILH": ("B03", "konum")}


def test_konumdan_oneri_sinirlari():
    r = [ref("ECZ", "Eczacılık Fakültesi", 0.0002, 0.0002)]
    assert adaylari_oner(r, [hedef("B01")], {"B01": kare(0, 0, 0.0001)}) == {}              # ≈ 124 m²: çok küçük
    assert adaylari_oner(r, [hedef("B01")], {"B01": kare(0.003, 0)}) == {}                  # çok uzak
    assert adaylari_oner(r, [hedef("B01")], {}) == {}                                       # şekilsiz
    adli = hedef("B01", "Kurgu Sağlık Bilimleri Fakültesi")
    assert adaylari_oner(r, [adli], {"B01": kare(0, 0)})["ECZ"].kod == "B01"                # nokta içinde: adı eski olabilir
    assert adaylari_oner(r, [adli], {"B01": kare(0.0004, 0)}) == {}                         # yanında: başka bina


def test_kampus_uygunlugu():
    icerde, disarida = ref("A", "A", 0.0002, 0.0002), ref("B", "B", 5, 5)
    assert kampus_uygun_mu([icerde, disarida], kare(0, 0))
    assert not kampus_uygun_mu([icerde, disarida, disarida], kare(0, 0))
    assert not kampus_uygun_mu([], kare(0, 0))


def test_eslesme_yazilir_ve_birebir_geri_alinir():
    eski = hedef("B01")
    d = eslesme_degisikligi(ref("BIDB", "Bilgi İşlem", 0, 0, "Veri merkezi"), eski)
    yeni, = farki_uygula([eski], [d], "kod")
    assert {k: yeni[k] for k in ("kod", "ad", "tur", "kat", "kullanici", "kritik", "ad_kaynagi")} == {
        "kod": "BIDB", "ad": "Bilgi İşlem", "tur": "Veri merkezi", "kat": "3", "kullanici": "900", "kritik": "True",
        "ad_kaynagi": AD_ONAYLI}
    assert (yeni["enlem"], yeni["boylam"]) == ("9", "9")                                    # konum haritanınki
    assert farki_uygula([yeni], [geri_alma_degisikligi("BIDB", yeni[ONCEKI_DEGER])], "kod") == [eski]
