"""alan/graf.py: grafik kurma ve arıza etki analizi (Ctx.impact / service).

Testler Fırat verisine değil, elle kurulmuş küçük bir sentetik ağa dayanır; böylece
beklenen sonuç kâğıt üzerinde de doğrulanabilir:

    C1 ═ C2                (iki çekirdek, birbirine bağlı)
    ║ ╲╱ ║
    D1   D2                (iki dağıtım; ikisi de iki çekirdeğe bağlı)
    │ ╲   ╲
    │  Y    X-AS02         X binası: AS01 → D1 (birincil), AS02 → D2 (yedek), AS01–AS02 halka
    X-AS01                 Y binası: yalnız Y-AS01 → D1 (yedeksiz)
"""
from backend.app.alan.graf import Ctx, graph


def cihaz(id_, tur, bina):
    return {"device_id": id_, "device_type": tur, "building_id": bina}


def hat(id_, a, b):
    return {"link_id": id_, "source_device": a, "target_device": b}


CIHAZLAR = [
    cihaz("C1", "CORE", "DC"), cihaz("C2", "CORE", "DC"),
    cihaz("D1", "DISTRIBUTION", "DC"), cihaz("D2", "DISTRIBUTION", "DC"),
    cihaz("X-AS01", "ACCESS", "X"), cihaz("X-AS02", "ACCESS", "X"),
    cihaz("X-AP1", "AP", "X"), cihaz("X-AP2", "AP", "X"),
    cihaz("Y-AS01", "ACCESS", "Y"), cihaz("Y-AP1", "AP", "Y"),
]
HATLAR = [
    hat("L1", "C1", "C2"),
    hat("L2", "D1", "C1"), hat("L3", "D1", "C2"), hat("L4", "D2", "C1"), hat("L5", "D2", "C2"),
    hat("L6", "X-AS01", "D1"), hat("L7", "X-AS02", "D2"), hat("L8", "X-AS01", "X-AS02"),
    hat("L9", "X-AP1", "X-AS01"), hat("L10", "X-AP2", "X-AS02"),
    hat("L11", "Y-AS01", "D1"), hat("L12", "Y-AP1", "Y-AS01"),
]


def ctx():
    return Ctx([], CIHAZLAR, HATLAR)


def test_ariza_yokken_herkes_ayakta():
    e = ctx().impact()
    assert e["cevrimdisi"] == [] and e["kismi"] == [] and e["ap_kayip"] == 0 and e["cihaz_kayip"] == 0


def test_dagitim_arizasi_yedeksiz_binayi_dusurur():
    # D1 giderse: Y'nin tek yolu kopar; X yedek hattıyla (AS02 → D2) ayakta kalır
    e = ctx().impact(drop_nodes={"D1"})
    assert e["cevrimdisi"] == ["Y"]
    assert e["kismi"] == []
    assert e["ap_kayip"] == 1 and e["cihaz_kayip"] == 2       # Y-AS01 + Y-AP1


def test_hat_kopmasi_ayni_sonucu_verir():
    assert ctx().impact(drop_links={"L11"})["cevrimdisi"] == ["Y"]
    assert ctx().impact(drop_links={"L6"})["cevrimdisi"] == []  # X'in birincil hattı: yedek devreye girer


def test_erisim_switchi_arizasi_binayi_kismi_yapar():
    # X-AS01 giderse ona bağlı X-AP1 kopar, X-AP2 AS02 üzerinden ayakta → X kısmi
    e = ctx().impact(drop_nodes={"X-AS01"})
    assert e["kismi"] == ["X"] and e["cevrimdisi"] == []
    # cihaz_kayip = 2: arızalı X-AS01'in kendisi de kayıp sayılır (çekirdeğe ulaşamıyor) + X-AP1
    assert e["bina"]["X"] == {"ap_ok": 1, "ap_n": 2, "cihaz_kayip": 2}


def test_iki_cekirdek_birden_giderse_hepsi_cevrimdisi():
    assert ctx().impact(drop_nodes={"C1", "C2"})["cevrimdisi"] == ["X", "Y"]


def test_service_impact_ile_tutarli():
    s = ctx().service(drop_nodes={"D1"})
    assert s == {"X": (2, 2), "Y": (0, 1)}


def test_graph_bilinmeyen_uca_giden_hatti_atlar():
    g = graph(CIHAZLAR, HATLAR + [hat("L99", "X-AS01", "YOK")])
    assert not g.has_node("YOK") and g.number_of_edges() == len(HATLAR)


def test_graph_paralel_hatlari_ayri_tutar():
    # Aynı iki cihaz arasında iki hat: biri kopunca diğeri yolu taşımalı (MultiGraph)
    g = graph(CIHAZLAR, HATLAR + [hat("L13", "Y-AS01", "D1")])
    assert g.number_of_edges("Y-AS01", "D1") == 2
    c = Ctx([], CIHAZLAR, HATLAR + [hat("L13", "Y-AS01", "D1")])
    assert c.impact(drop_links={"L11"})["cevrimdisi"] == []
