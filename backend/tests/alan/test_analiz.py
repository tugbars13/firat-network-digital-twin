"""alan/analiz.py (H3 P8a): küçük örnek ağda (tests/alan/ornek_ag.py, kâğıt üzerinde hesaplanabilir) 20:1 tablosu,
hesaplanamayan binalar ve N-1 sıralama ölçütü. Fırat'taki karşılıkları tests/firat/test_firat_analiz.py'de."""
from backend.app.alan.analiz import N1_TUR_ADI, kapasite_tablosu, n1_adaylari, n1_sirasi, n1_tablosu
from backend.app.alan.graf import Ctx
from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR, ctx


def test_kapasite_tablosu_ornek_ag():
    k = kapasite_tablosu(ctx(), {"Y": "Y binası"})
    assert (k["esik"], k["hat_gbps"], k["asan_sayisi"]) == (20, 10, 1)
    # Y: 1 AP + 250 kablolu = 251 Gbps / 10 = 25,1 (aşım); X: 12 / 10 = 1,2; büyükten küçüğe
    assert [(s["bina"], s["ad"], s["oran"], s["asim"], s["yedek_hat"]) for s in k["binalar"]] == [
        ("Y", "Y binası", 25.1, True, False), ("X", "X", 1.2, False, True)]
    assert k["hesaplanamayan"] == [{"bina": "DC", "ad": "DC", "neden": "veri merkezi; bina hattı yok"}]
    assert "tasarım varsayımı" in k["esik_dayanagi"]


def test_hatsiz_bina_hesaplanamayan_listesinde():
    binalar = [*BINALAR, {"kod": "Z", "ap": "0", "kablolu": "0", "cihaz": "0"}]
    k = kapasite_tablosu(Ctx(binalar, CIHAZLAR, HATLAR))
    assert {"bina": "Z", "ad": "Z", "neden": "bina hattı yok (omurgaya bağlı değil)"} in k["hesaplanamayan"]


def test_n1_adaylari_dagitim_cekirdek_sunucu():
    sunucu = {"device_id": "S1", "device_type": "SERVER_SWITCH", "building_id": "DC", "role": "server"}
    assert n1_adaylari(ctx()) == ["D1", "D2", "C1", "C2"]
    assert n1_adaylari(Ctx(BINALAR, [*CIHAZLAR, sunucu], HATLAR)) == ["D1", "D2", "C1", "C2", "S1"]
    assert N1_TUR_ADI == {"DISTRIBUTION": "Dağıtım", "CORE": "Çekirdek", "SERVER_SWITCH": "Sunucu"}


def test_n1_sirasi_en_koteden_iyiye():
    s = lambda kod, kopan=(), cihaz=0, kismi=(), yedek=(): {"arizali": kod, "kopan_binalar": list(kopan),
        "erisilemeyen_cihaz": cihaz, "kismi_binalar": list(kismi), "yedege_gecen_binalar": list(yedek)}
    satirlar = [s("A"), s("B", yedek=["X"]), s("C", kismi=["Y"]), s("D", cihaz=3), s("E", kopan=["Y"], cihaz=2),
                s("F", kopan=["Y", "Z"])]
    assert [x["arizali"] for x in n1_tablosu(satirlar)] == ["F", "E", "D", "C", "B", "A"]
    assert n1_sirasi(s("A")) < n1_sirasi(s("B"))           # eşitlikte koda göre
    # etkisiz: yalnız hiçbir etkisi olmayan satır; yedeğe geçen bina da etki sayılır
    assert {x["arizali"]: x["etkisiz"] for x in n1_tablosu(satirlar)} == {
        "F": False, "E": False, "D": False, "C": False, "B": False, "A": True}
