"""alan/bina_degisiklikleri.py: taşımada K9 uzunlukları, zincirli silmede birlikte silinenler.

Küçük sentetik "tam" kampüs (ornek_ag.tam_kampus); Fırat'ta aynı davranış
tests/firat/test_firat_bina_yazma.py'de veritabanı üzerinden sınanır.
"""
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.bina_degisiklikleri import bina_baglilari, k9_degisiklikleri, silme_degisiklikleri
from backend.app.alan.fark import Degisiklik
from backend.app.alan.geo import mesafe
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.tests.alan.ornek_ag import tam_kampus

AYAR = KampusAyarlari()


def model():
    return AgModeli(*tam_kampus(), AYAR)


def test_tasinan_binanin_yalniz_binalar_arasi_hatlari_k9_ile_yenilenir():
    m = model()
    x = {**m.bul("bina", "X"), "enlem": "38.010", "boylam": "39.010"}
    liste = k9_degisiklikleri(m, "X", x, AYAR.guzergah_katsayisi)
    # X'in binalar arası hatları: L6 (X-AS01 → D1, B1) ve L7 (X-AS02 → D2, B2). Bina içi L8–L10 yok.
    assert [d.kod for _, d in liste] == ["L6", "L7"]
    assert all(v == "baglanti" and d.islem == "guncelle" for v, d in liste)
    assert liste[0][1].veri == {"fiber_length_m": str(mesafe(x, m.bul("bina", "B1")))}
    assert liste[1][1].veri == {"fiber_length_m": str(mesafe(x, m.bul("bina", "B2")))}


def test_yerinde_kalan_binada_degisiklik_yok():
    m = model()
    assert k9_degisiklikleri(m, "X", m.bul("bina", "X"), AYAR.guzergah_katsayisi) == []


def test_katsayi_kampus_ayarindan():
    m = model()
    x = {**m.bul("bina", "X"), "enlem": "38.010"}
    l6 = k9_degisiklikleri(m, "X", x, 1.5)[0][1].veri["fiber_length_m"]
    assert l6 == str(mesafe(x, m.bul("bina", "B1"), 1.5))


def test_bina_baglilari_baska_binadan_gelen_hatlari_da_kapsar():
    m = model()
    assert bina_baglilari(m, "Y") == (["Y-AS01", "Y-AP1"], ["L11", "L12"])
    # B1'de yalnız D1 var; ona bağlı çekirdek hatları ve X/Y'nin birincil hatları da silinmeli
    assert bina_baglilari(m, "B1") == (["D1"], ["L2", "L3", "L6", "L11"])
    assert bina_baglilari(m, "YOK") == ([], [])


def test_silme_sirasi_baglanti_cihaz_bina_ve_sonucta_sarkan_hat_yok():
    m = model()
    cihazlar, hatlar = bina_baglilari(m, "B1")
    liste = silme_degisiklikleri("B1", cihazlar, hatlar)
    assert [v for v, _ in liste] == ["baglanti"] * 4 + ["cihaz", "bina"]
    assert all(d.islem == "sil" for _, d in liste)
    sonra = m.uygula(liste)
    kalan = {d["device_id"] for d in sonra.cihazlar}
    assert all(l["source_device"] in kalan and l["target_device"] in kalan for l in sonra.baglantilar)
    assert sonra.bul("bina", "B1") is None


def test_uzunlugu_tanimsiz_binalar_arasi_hat_k9_disi_ise_dokunulmaz():
    """T20: uzunluk yalnız K9 hatlarında. K9 dışı (ör. elle girilmiş dayanak) ve uzunluğu boş hat atlanır."""
    b, c, l = tam_kampus()
    l = [{**h, "fiber_length_m": "", "length_basis": "elle"} if h["link_id"] == "L6" else h for h in l]
    m = AgModeli(b, c, l, AYAR)
    x = {**m.bul("bina", "X"), "enlem": "38.010"}
    assert [d.kod for _, d in k9_degisiklikleri(m, "X", x, AYAR.guzergah_katsayisi)] == ["L7"]
