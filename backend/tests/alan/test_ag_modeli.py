"""alan/ag_modeli.py: değişiklik listesini bellekteki modele uygulama ve tasarım özeti.

Fırat testleri data/ CSV'lerini okur (veritabanı gerekmez). Kanıt 4'ün bellek içi hâli:
Fırat + Senaryo B değişiklik listesi = data/senaryo_b/ (AgModeli.uygula üzerinden).
"""
from pathlib import Path

import pytest

from backend.app.alan.ag_modeli import VARLIK_ANAHTARI, AgModeli
from backend.app.alan.fark import Degisiklik, KodYok, KodZatenVar, satir_farki
from backend.app.depo.csv_deposu import CsvDeposu
from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR

VERI = Path(__file__).resolve().parents[3] / "data"


def ornek() -> AgModeli:
    return AgModeli(BINALAR, CIHAZLAR, HATLAR)


def test_uygula_yeni_model_dondurur_eskisi_degismez():
    once = ornek()
    sonra = once.uygula([("baglanti", Degisiklik("sil", "L12", None)),
                         ("cihaz", Degisiklik("guncelle", "Y-AP1", {"building_id": "X"}))])
    assert once.bul("baglanti", "L12") is not None and once.bul("cihaz", "Y-AP1")["building_id"] == "Y"
    assert sonra.bul("baglanti", "L12") is None and sonra.bul("cihaz", "Y-AP1")["building_id"] == "X"
    assert len(sonra.baglantilar) == len(once.baglantilar) - 1


def test_ayni_listede_once_ekle_sonra_guncelle():
    sonra = ornek().uygula([("cihaz", Degisiklik("ekle", "Z1", {"device_id": "Z1", "device_type": "AP"})),
                            ("cihaz", Degisiklik("guncelle", "Z1", {"building_id": "Y"}))])
    assert sonra.bul("cihaz", "Z1") == {"device_id": "Z1", "device_type": "AP", "building_id": "Y"}


def test_var_olan_kodu_eklemek_ve_olmayani_silmek_hata():
    with pytest.raises(KodZatenVar):
        ornek().uygula([("cihaz", Degisiklik("ekle", "C1", {"device_id": "C1"}))])
    with pytest.raises(KodYok):
        ornek().uygula([("baglanti", Degisiklik("sil", "L99", None))])
    with pytest.raises(ValueError):
        ornek().uygula([("kat", Degisiklik("sil", "X", None))])


def test_ozet_ornek_agda_elle_hesapla_ayni():
    # SPOF: Y'nin tek yolu Y-AS01 → L11 → D1; üçü de tek başına Y'yi düşürür. X'in iki hattı var.
    # Yedeksiz bina: Y (X'in yedek hattı var). 20:1: Y (25,1:1; ornek_ag.py başındaki hesap).
    assert ornek().ozet == {"spof": 3, "yedeksiz_bina": 1, "asiri_abonelik_20_1": 1,
                            "cevrimdisi_bina": 0}


def test_ozet_yedek_hat_silinince_degisir():
    sonra = ornek().uygula([("baglanti", Degisiklik("sil", "L7", None))])   # X'in yedek hattı
    assert sonra.ozet["yedeksiz_bina"] == 2
    assert sonra.ozet["spof"] > ornek().ozet["spof"]


def test_birincil_hatti_silinen_bina_da_yedeksiz_sayilir():
    """Yalnız yedek hattı kalan bina tek hatlıdır; 'yedeği yok' diye sayılmasa gözden kaçardı."""
    sonra = ornek().uygula([("baglanti", Degisiklik("sil", "L6", None))])   # X'in birincil hattı
    assert sonra.ozet["yedeksiz_bina"] == 2


def test_firat_ozeti_dogrulama_raporuyla_ayni():
    """Doğrulama raporu: 25 tek hata noktası; 8 bina yedek hatlı → 19 binadan 11'i yedeksiz."""
    m = AgModeli.depodan(CsvDeposu(VERI))
    assert m.ozet["spof"] == 25
    assert m.ozet["yedeksiz_bina"] == 11
    assert m.ozet["cevrimdisi_bina"] == 0


def test_firat_artı_senaryo_b_listesi_senaryo_b_klasorunu_verir():
    """Kanıt 4'ün bellek içi hâli: taslak (değişiklik listesi) uygulanınca data/senaryo_b/ çıkar."""
    a = CsvDeposu(VERI)
    b = CsvDeposu(VERI / "senaryo_b", bina_klasoru=VERI)
    once = AgModeli.depodan(a)
    hedef = AgModeli.depodan(b)
    liste = [(v, d) for v in VARLIK_ANAHTARI
             for d in satir_farki(once.satirlar(v), hedef.satirlar(v), VARLIK_ANAHTARI[v])]
    assert len(liste) == 7
    sonra = once.uygula(liste)
    assert (sonra.binalar, sonra.cihazlar, sonra.baglantilar) == (hedef.binalar, hedef.cihazlar, hedef.baglantilar)


# --- hesaplanan bina sütunlarının yenilenmesi (H2 2b) ---------------------------------------------

def test_ayarli_modelde_uygula_hesaplanan_bina_sutunlarini_yeniler():
    """Kullanıcı sayısı değişen binanın K1–K4 değerleri "sonra" modelinde yeni değerle olmalı;
    yoksa 20:1 özeti eski kullanıcı sayısıyla hesaplanırdı."""
    from backend.app.alan.kampus_ayarlari import KampusAyarlari
    from backend.tests.alan.ornek_ag import tam_kampus
    once = AgModeli(*tam_kampus(), KampusAyarlari())
    sonra = once.uygula([("bina", Degisiklik("guncelle", "Y", {"kullanici": "4000"}))])
    assert once.bul("bina", "Y")["eszamanli"] == "240"          # ⌈400 × 0,6⌉
    assert sonra.bul("bina", "Y")["eszamanli"] == "2400"        # ⌈4000 × 0,6⌉
    assert sonra.bul("bina", "Y")["kablolu"] == "600"           # ⌈4000 × 0,15⌉
    assert sonra.bina_hesabi["Y"]["ap_onerilen"] == 116          # ⌈2880 / 25⌉


def test_ayarsiz_modelde_satirlar_oldugu_gibi_kalir():
    sonra = AgModeli(BINALAR, CIHAZLAR, HATLAR).uygula([("baglanti", Degisiklik("sil", "L12", None))])
    assert sonra.binalar == BINALAR and sonra.bina_hesabi == {}


def test_veri_merkezi_once_turden_sonra_kuraldan():
    from backend.tests.alan.ornek_ag import tam_bina
    assert AgModeli([tam_bina("V", "Veri merkezi")], [], []).veri_merkezi == "V"   # cihazsız yeni kampüs
    assert AgModeli(BINALAR, CIHAZLAR, HATLAR).veri_merkezi == "DC"                  # tur yok → kural


def test_silinen_binanin_elle_degerleri_duser():
    from backend.app.alan.kampus_ayarlari import KampusAyarlari
    from backend.tests.alan.ornek_ag import tam_kampus
    b, c, l = tam_kampus()
    m = AgModeli(b, [d for d in c if d["building_id"] != "Y"], [h for h in l if h["link_id"] not in ("L11", "L12")],
                 KampusAyarlari(), {"Y": {"ap": 3}})
    assert m.uygula([("bina", Degisiklik("sil", "Y", None))]).elle_degerler == {}


def test_cihaz_modeli_satira_degil_haritaya_yazilir():
    """Değişiklikteki "model" anahtarı devices.csv satırına girmez (golden master), cihaz → model
    haritasına gider; silinen cihazın modeli düşer; varsayılan model türün ilk katalog kaydıdır."""
    from backend.app.alan.kampus_ayarlari import KampusAyarlari
    from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, katalog_kaydi
    from backend.tests.alan.ornek_ag import tam_kampus
    m = AgModeli(*tam_kampus(), KampusAyarlari(), {}, tuple(katalog_kaydi(k) for k in CIHAZ_KATALOGU))
    assert m.varsayilan_model("ACCESS") == "Erişim switch 48×1G + 4×10G" and m.varsayilan_model("ROUTER") is None
    veri = {"device_id": "X-AS03", "device_type": "ACCESS", "building_id": "X", "model": "M"}
    s = m.uygula([("cihaz", Degisiklik("ekle", "X-AS03", veri))])
    assert "model" not in s.bul("cihaz", "X-AS03") and s.cihaz_modelleri == {"X-AS03": "M"}
    s2 = s.uygula([("cihaz", Degisiklik("guncelle", "X-AS03", {"model": "N"}))])
    assert s2.cihaz_modelleri == {"X-AS03": "N"} and s.cihaz_modelleri == {"X-AS03": "M"}   # eski model değişmez
    assert s2.uygula([("cihaz", Degisiklik("sil", "X-AS03", None))]).cihaz_modelleri == {}
