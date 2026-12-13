"""alan/ag_kapsami.py ve kapsamın kurallara/analize etkisi (ADR-035): KANIT testleri.

Karar (13 Aralık): cihazsız / ağ kapsamı dışındaki binalar SPOF, yedeksiz bina, K2, K5, K7, 20:1 ve özet sayaçlarına
GİRMEZ; kapsam dışı binada cihaz olamaz (KapsamDisiBinadaCihaz, 422). Küçük sentetik "tam" kampüsle (ornek_ag):
    Y binası tek hatlı → D1, Y-AS01, L11 SPOF; yedeksiz bina 1.  X binası 20:1'i aşıyor.  Her bina K2/K5 alıyor.
Aynı ağda bir binayı kapsam dışı yapınca o binanın bütün bulguları kaybolur, diğerlerininki aynen kalır.
"""
import pytest

from backend.app.alan.ag_kapsami import kapsam_disi_kodlar, kapsamda_mi
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.analiz import kapasite_tablosu
from backend.app.alan.fark import Degisiklik
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, KapsamDisiBinadaCihaz, Seviye, denetle, yeni_bulgular
from backend.tests.alan.ornek_ag import tam_bina, tam_kampus

BINALAR, CIHAZLAR, HATLAR = tam_kampus()


def model(kapsam_disi=(), ek_binalar=()):
    binalar = [{**b, "ag_kapsaminda": "False"} if b["kod"] in kapsam_disi else b for b in BINALAR]
    return AgModeli(binalar + list(ek_binalar), CIHAZLAR, HATLAR, KampusAyarlari())


def bulgu_kumesi(m):
    return {(b.kural, b.oge) for b in denetle(VARSAYILAN_KURALLAR, m, m, [])}


def kapsam_disi_bina(kod="Z"):
    """Cihazsız, büyük, kritik bina: kapsamda olsa K2 + K5 + K7 alırdı (2.000 kullanıcı, 4 kat)."""
    return {**tam_bina(kod, kat=4, kullanici=2000, kritik=True, enlem=38.006), "ag_kapsaminda": "False"}


# --- kapsamda_mi -------------------------------------------------------------------------------------

@pytest.mark.parametrize("deger, beklenen", [
    (None, True), ("", True), ("True", True), (True, True), ("False", False), (False, False), ("false", False),
    ("0", False)])
def test_kapsamda_mi(deger, beklenen):
    satir = {"kod": "A"} if deger is None else {"kod": "A", "ag_kapsaminda": deger}
    assert kapsamda_mi(satir) is beklenen


def test_sutun_yoksa_hepsi_kapsamda():
    """Fırat'ın topoloji.csv'sinde sütun yok: davranış değişmez (golden master)."""
    assert kapsam_disi_kodlar(BINALAR) == frozenset() and model().kapsam_disi == frozenset()


# --- kanıt: kapsam dışı bina hiçbir analiz uyarısına girmez ------------------------------------------

def test_cihazsiz_kapsam_disi_bina_hicbir_bulgu_uretmez():
    once = bulgu_kumesi(model())
    sonra = bulgu_kumesi(model(ek_binalar=[kapsam_disi_bina()]))
    assert sonra == once                                  # Z için K2, K5, K7 yok; diğer bulgular aynı
    assert not any(oge == "Z" for _, oge in sonra)


def test_ayni_bina_kapsamda_olsa_k2_k5_k7_alirdi():
    """Karşı örnek: süzgeç olmasaydı bulgu çıkacağını gösterir (test boşuna geçmiyor)."""
    z = {k: v for k, v in kapsam_disi_bina().items() if k != "ag_kapsaminda"}
    kurallar = {kural for kural, oge in bulgu_kumesi(model(ek_binalar=[z])) if oge == "Z"}
    assert kurallar == {"K2-ap-eksik", "K5-switch-eksik", "K7-yedek-hat-eksik"}


def test_kapsam_disi_binanin_spofu_ve_yedeksizligi_sayilmaz():
    m = model()
    assert m.ozet["spof"] == 3 and m.ozet["yedeksiz_bina"] == 1            # D1, Y-AS01, L11 → Y
    m = model(kapsam_disi={"Y"})
    assert m.spof_listesi == [] and m.ozet["spof"] == 0 and m.ozet["yedeksiz_bina"] == 0
    assert not any(k == "SPOF" for k, _ in bulgu_kumesi(m))
    assert not any(oge in ("D1", "Y-AS01", "L11", "Y") for k, oge in bulgu_kumesi(m) if k != "kapsam-disi-cihaz")


def test_kapsam_disi_binanin_20_1_asimi_sayilmaz():
    assert model().asiri_abonelik == ["X"]
    m = model(kapsam_disi={"X"})
    assert m.asiri_abonelik == [] and m.ozet["asiri_abonelik_20_1"] == 0
    assert ("20:1-asimi", "X") not in bulgu_kumesi(m)


def test_spof_yalniz_kapsamdaki_binayi_koparirsa_sayilir():
    """D1 hem X'in birincil hem Y'nin tek hattının ucu; Y kapsam dışıyken D1 SPOF değildir (X'in yedeği var)."""
    assert [x["eleman"] for x in model(kapsam_disi={"Y"}).spof_listesi] == []


def test_kapasite_tablosu_kapsam_disini_gostermez():
    m = model(ek_binalar=[kapsam_disi_bina()])
    tablo = kapasite_tablosu(m.ctx, kapsam_disi=m.kapsam_disi)
    assert "Z" not in {s["bina"] for s in tablo["binalar"]} | {s["bina"] for s in tablo["hesaplanamayan"]}
    tablo = kapasite_tablosu(m.ctx)                       # süzgeçsiz: Z "bina hattı yok" olarak görünürdü
    assert "Z" in {s["bina"] for s in tablo["hesaplanamayan"]}


# --- kapsam dışı binada cihaz: GECERSIZ ------------------------------------------------------------

def test_kapsam_disi_binada_cihaz_gecersiz():
    m = model(kapsam_disi={"Y"})
    b = KapsamDisiBinadaCihaz().denetle(m, m, [])
    assert {x.oge for x in b} == {"Y-AS01", "Y-AP1"} and all(x.seviye is Seviye.GECERSIZ for x in b)


def test_cihazli_binayi_kapsam_disina_almak_reddedilir():
    once = model()
    liste = [("bina", Degisiklik("guncelle", "Y", {"ag_kapsaminda": "False"}))]
    bulgular = yeni_bulgular(VARSAYILAN_KURALLAR, once, once.uygula(liste), liste)
    assert {b.kural for b in bulgular if b.seviye is Seviye.GECERSIZ} == {"kapsam-disi-cihaz"}


def test_kapsama_alinan_bos_bina_uyari_alir():
    once = model(ek_binalar=[kapsam_disi_bina()])
    liste = [("bina", Degisiklik("guncelle", "Z", {"ag_kapsaminda": "True"}))]
    yeni = {(b.kural, b.oge) for b in yeni_bulgular(VARSAYILAN_KURALLAR, once, once.uygula(liste), liste)}
    assert yeni == {("K2-ap-eksik", "Z"), ("K5-switch-eksik", "Z"), ("K7-yedek-hat-eksik", "Z")}
