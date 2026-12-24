"""alan/ad_eslesmesi.py (ADR-038 ek 2): yalnız ada bakarak kod atama; kararsızsa atamaz, sorar. Uydurma küçük listeler."""
import json

import pytest

from backend.app.alan.ad_eslesmesi import AD_ESLESMESI_EKI, ad_degisiklikleri, ad_plani
from backend.app.alan.bina_eslesme import ONCEKI_DEGER, geri_alma_degisikligi
from backend.app.alan.fark import farki_uygula


def ref(kod, ad, tur="Fakülte"):
    return {"kod": kod, "ad": ad, "tur": tur, "kat": "5", "kullanici": "900", "kritik": "True"}


def bina(kod, ad, kaynak="elle"):
    return {"kod": kod, "ad": ad, "tur": "Belirsiz", "kat": "2", "kullanici": "0", "kritik": "False",
            "ag_kapsaminda": "False", "ad_kaynagi": kaynak}


@pytest.mark.parametrize("kod,ad,harita,guven", [
    ("BIDB", "Bilgi İşlem Daire Başkanlığı (veri merkezi)", "Bilgi İşlem Daire Başkanlığı", "yüksek"),
    ("IIBF", "İktisadi ve İdari Bilimler Fakültesi", "Idari ve Iktisadi Bilimler Fakultesi", "yüksek"),
    ("MUH", "Mühendislik Fakültesi", "MÜHENDİSLİK FAKÜLTESİ DEKANLIĞI", "yüksek"),
    ("KUT", "Merkez Kütüphane", "Merkez Kütüphanesi", "yüksek"),
    ("EGT", "Eğitim Fakültesi", "Eğitim Fakültesi, B Blok", "yüksek"),
    ("AKM", "Atatürk Kültür Merkezi", "Fırat Üniversitesi AKM", "yüksek"),
    ("AKM", "Atatürk Kültür Merkezi", "Kültür Merkezi (AKM)", "yüksek"),
    ("FEN", "Fen Fakültesi", "Fen-edebiyat Fakültesi", "orta"),
    ("ITB", "İnsan ve Toplum Bilimleri Fakültesi", "Firat Universitesi Insani ve Sosyal Bilimler Fakultesi", "orta"),
])
def test_eslesen_adlar(kod, ad, harita, guven):
    plan = ad_plani([ref(kod, ad)], [bina("B001", harita)])
    assert [(e.kod, e.bina, e.guven) for e in plan.eslesen] == [(kod, "B001", guven)] and plan.sorulacak == {}


@pytest.mark.parametrize("kod,ad,harita,yakin", [
    ("SPB", "Spor Bilimleri Fakültesi", "Çok Amaçlı Spor Salonu", True),
    ("YEM", "Merkez Yemekhane", "Mühendislik Kampüsü Yemekhanesi", True),
    ("MUH", "Mühendislik Fakültesi", "Makine Mühendisliği", True),
    ("FEN", "Fen Fakültesi", "Fen Bilimleri Enstitüsü", True),
    ("SAG", "Sağlık Bilimleri Fakültesi", "Sağlık Hizmetleri Meslek Yüksekokulu", True),
    ("REK", "Rektörlük", "Üniversite Evi", False),
    ("ECZ", "Eczacılık Fakültesi", "Diş Hekimliği Fakültesi", False),
])
def test_eslesmeyen_sorulur(kod, ad, harita, yakin):
    plan = ad_plani([ref(kod, ad)], [bina("B001", harita)])
    assert plan.eslesen == [] and plan.sorulacak == {kod: ["B001"] if yakin else []}


def test_daha_iyi_ad_kazanir_esitlikte_sorulur_adsiz_aday_olmaz():
    b = [bina("B1", "bilgisayar mühendisliği fakültesi"), bina("B2", "Mühendislik Fakültesi Dekanlığı")]
    assert ad_plani([ref("MUH", "Mühendislik Fakültesi")], b).eslesen[0].bina == "B2"
    iki = [bina("B1", "Eğitim Fakültesi A Blok"), bina("B2", "Eğitim Fakültesi, B Blok")]
    assert ad_plani([ref("EGT", "Eğitim Fakültesi")], iki).sorulacak == {"EGT": ["B1", "B2"]}
    assert ad_plani([ref("EGT", "Eğitim Fakültesi")], [bina("B1", "Eğitim Fakültesi", "varsayılan")]).sorulacak == {"EGT": []}


def test_ayni_bina_iki_ag_binasina_uyarsa_sorulur_kodu_olan_atlanir():
    r = [ref("X", "Fen Fakültesi"), ref("Y", "Edebiyat Fakültesi")]
    assert ad_plani(r, [bina("B1", "Fen-Edebiyat Fakültesi")]).sorulacak == {"X": ["B1"], "Y": ["B1"]}
    plan = ad_plani([ref("X", "Fen Fakültesi")], [bina("X", "Fen Fakültesi"), bina("B2", "Fen Fakültesi")])
    assert (plan.eslesen, plan.sorulacak) == ([], {})


def test_degisiklik_adi_korur_ya_da_duzeltir_ve_geri_alinir():
    r = [ref("KUT", "Merkez Kütüphane", "Destek binası"), ref("TIP", "Tıp Fakültesi")]
    b = [bina("B1", "Merkez Kütüphanesi"), bina("B2", "Tıp Fakultesi", "Meta"), bina("B3", "lojman"), bina("B4", "Morg")]
    d = ad_degisiklikleri(r, b, ad_plani(r, b).eslesen, {"B2": "Tıp Fakültesi", "B3": "Lojman"})
    yeni = {x["kod"]: x for x in farki_uygula(b, d, "kod")}
    assert {k: yeni["KUT"][k] for k in ("ad", "tur", "kat", "kullanici", "kritik", "ag_kapsaminda", "ad_kaynagi")} == {
        "ad": "Merkez Kütüphanesi", "tur": "Destek binası", "kat": "5", "kullanici": "900", "kritik": "True",
        "ag_kapsaminda": "True", "ad_kaynagi": "elle" + AD_ESLESMESI_EKI}
    assert (yeni["TIP"]["ad"], yeni["TIP"]["ad_kaynagi"]) == ("Tıp Fakültesi", "elle + ad eşleşmesi")   # ad düzeltildi
    assert (yeni["B3"]["ad"], yeni["B3"]["ag_kapsaminda"]) == ("Lojman", "False") and yeni["B4"] == b[3]
    assert farki_uygula([yeni["KUT"]], [geri_alma_degisikligi("KUT", yeni["KUT"][ONCEKI_DEGER])], "kod") == [b[0]]
    assert json.loads(yeni["KUT"][ONCEKI_DEGER])["kod"] == "B1"
    with pytest.raises(ValueError, match="B9"):
        ad_degisiklikleri(r, b, [], {"B9": "Yok"})
