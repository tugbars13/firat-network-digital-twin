"""Yanıt çevirisinin kayıpsızlığı (Bekleyen bulgu 4): cihaz ve bağlantı kayıtları API'de Türkçe ad ve tipli
değerle döner (api/semalar.py: cihaz_yaniti, baglanti_yaniti); iç satırlar CSV biçiminde kalır.

Kanıt: API'nin verdiği her kayıt, aynı tablodan geri çevrilince deponun satırını BİREBİR verir (değer dönüşümleri
dahil: "40" → 40 → "40", "" → null → "", "BACKUP" → true → "BACKUP"). 733 cihaz + 763 bağlantı, iki depoda
(CSV ve veritabanı) ve iki adreste (eski /api ve /api/kampusler/firat). Veritabanı sürümleri Docker kapalıysa atlanır.
"""
import pytest

from backend.app.api.semalar import baglanti_satirina, baglanti_yaniti, cihaz_satirina, cihaz_yaniti
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.tests.conftest import api_istemcisi
from backend.tests.firat.conftest import VERI

ONEKLER = ["/api", "/api/kampusler/firat"]


@pytest.fixture(params=["csv", "sql"])
def depo_ve_istemci(request):
    """(depo, API istemcisi): ikisi de aynı kaynaktan okur."""
    if request.param == "csv":
        return CsvDeposu(VERI), request.getfixturevalue("csv_istemci")
    istemci = request.getfixturevalue("sql_istemci")
    return SqlDeposu(request.getfixturevalue("firat_veritabaninda"), "firat"), istemci


def test_depo_satirlari_gidip_gelince_ayni(depo_ve_istemci):
    """Saf çeviri: satır → kayıt → satır (API'siz)."""
    depo, _ = depo_ve_istemci
    cihazlar, baglantilar = depo.cihazlar(), depo.baglantilar()
    assert (len(cihazlar), len(baglantilar)) == (733, 763)
    assert [cihaz_satirina(cihaz_yaniti(d)) for d in cihazlar] == cihazlar
    assert [baglanti_satirina(baglanti_yaniti(l)) for l in baglantilar] == baglantilar


@pytest.mark.parametrize("onek", ONEKLER)
def test_api_kayitlari_geri_cevrilince_depo_satiri(depo_ve_istemci, onek):
    """Uçtan uca: GET yanıtı (JSON'dan geçmiş) geri çevrilince deponun satırı. Satırda olmayan, yanıta eklenmiş
    alan (bağlantıda kablo_turu) karşılaştırmadan önce çıkarılır."""
    depo, c = depo_ve_istemci
    cihazlar = c.get(f"{onek}/cihazlar").json()
    assert [cihaz_satirina(k) for k in cihazlar] == depo.cihazlar()
    baglantilar = c.get(f"{onek}/baglantilar", params={"hepsi": "true"}).json()
    assert [baglanti_satirina({a: v for a, v in k.items() if a != "kablo_turu"}) for k in baglantilar] \
        == depo.baglantilar()


@pytest.mark.parametrize("onek", ONEKLER)
def test_kayit_adlari_turkce_degerler_tipli(depo_ve_istemci, onek):
    """Ad kümesi tam olarak onaylanan tablo; değerler bina kaydındaki gibi tipli."""
    _, c = depo_ve_istemci
    cihazlar = c.get(f"{onek}/cihazlar").json()
    assert set(cihazlar[0]) == {"kod", "ad", "tur", "bina", "bolge", "katman", "yonetim_ip", "durum", "sentetik",
                                "rol", "kat"}
    assert all(d["sentetik"] is True for d in cihazlar)
    assert {type(d["kat"]) for d in cihazlar} == {int, type(None)}          # 5 cihazın katı yok (çekirdek vb.)
    assert sum(d["kat"] is None for d in cihazlar) == 5

    baglantilar = c.get(f"{onek}/baglantilar", params={"hepsi": "true"}).json()
    assert set(baglantilar[0]) == {"kod", "kaynak", "hedef", "tur", "hiz_gbps", "uzunluk_m", "yedek", "durum",
                                   "sentetik", "uzunluk_dayanagi", "srlg", "kablo_turu"}
    assert sorted({l["hiz_gbps"] for l in baglantilar}) == [1, 10, 40]
    assert sum(l["yedek"] for l in baglantilar) == 13 and all(type(l["yedek"]) is bool for l in baglantilar)
    assert sum(l["uzunluk_m"] is None for l in baglantilar) == 733                    # bina içi: null
    assert all(type(l["uzunluk_m"]) is int for l in baglantilar if l["uzunluk_m"] is not None)
    # tür değerleri teknik kod olarak aynı kalır
    assert {l["tur"] for l in baglantilar} >= {"BUILDING_UPLINK", "DIST_CORE", "AP_ACCESS", "ACCESS_RING"}


def test_cihaz_detayi_ve_oneri_ayni_bicimde(firat_veritabaninda):
    """Tek cihaz detayı = liste kaydı + model + port; öneri de aynı adlarla (ikisi de yazma servisinden geçer,
    bu yüzden veritabanı istemcisi; test_firat_port.py ile aynı kurulum)."""
    c = api_istemcisi(lambda kod: SqlDeposu(firat_veritabaninda, kod), SqlKampusDeposu(firat_veritabaninda))
    liste = {d["kod"]: d for d in c.get("/api/kampusler/firat/cihazlar", params={"bina": "MUH"}).json()}
    detay = c.get("/api/kampusler/firat/cihazlar/MUH-AS01").json()
    assert {a: v for a, v in detay.items() if a not in ("model", "port")} == liste["MUH-AS01"]
    o = c.get("/api/kampusler/firat/cihazlar/oneri", params={"bina": "MUH", "tur": "AP"}).json()
    assert (o["kod"], o["bina"], o["tur"], o["bolge"], o["katman"]) == ("MUH-AP065", "MUH", "AP", "Batı", "Kablosuz")
