"""alan/graf.py: grafik kurma, arıza etki analizi (Ctx.impact / service) ve veriden bulunan roller.

Testler Fırat verisine değil, elle kurulmuş küçük bir sentetik ağa dayanır
(backend/tests/alan/ornek_ag.py); beklenen sonuç kâğıt üzerinde de doğrulanabilir.
"""
from backend.app.alan.graf import Ctx, graph, kisa_ad, uplinks, veri_merkezi_bul
from backend.app.alan.senaryolar import spof
from backend.tests.alan.ornek_ag import CIHAZLAR, HATLAR, cihaz, ctx, hat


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


def test_apsiz_bina_switchlerinden_anlasilir():
    """Santral (ADR-044): AP'si yok, tek switch'i D1'e bağlı. Önceden hattı kopsa da kimse görmüyordu."""
    c = Ctx([], [*CIHAZLAR, cihaz("S-AS01", "ACCESS", "S")], [*HATLAR, hat("L98", "S-AS01", "D1", "BUILDING_UPLINK")])
    assert c.apsiz == {"S"} and c.impact()["cevrimdisi"] == []
    e = c.impact(drop_links={"L98"})
    assert e["cevrimdisi"] == ["S"] and e["kismi"] == [] and e["ap_kayip"] == 0
    assert c.impact(drop_nodes={"S-AS01"})["cevrimdisi"] == ["S"]
    ikili = Ctx([], [*c.devices, cihaz("S-AS02", "ACCESS", "S")], [*c.links, hat("L97", "S-AS02", "S-AS01", "ACCESS_RING")])
    assert ikili.impact(drop_nodes={"S-AS02"})["kismi"] == ["S"]
    s = {x["eleman"].split()[0]: x for x in spof(c)}
    assert s["L98"]["cevrimdisi_bina"] == ["S"] and s["L98"]["kaybedilen_ap"] == 0             # switch, AP diye sayılmaz
    assert "S" in s["S-AS01"]["cevrimdisi_bina"] and "S" in s["D1"]["cevrimdisi_bina"]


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


# --- Veriden bulunan roller (önceden "BIDB", "BIDB-CS01" gibi sabitlerdi) -----------------

def test_roller_veriden_bulunur():
    c = ctx()
    assert c.cores == ["C1", "C2"]
    assert c.dagitimlar == ["D1", "D2"]
    assert c.sunucu_switchleri == []
    assert c.veri_merkezi == "DC"


def test_veri_merkezi_sunucu_switchleriyle_netlesir():
    # Senaryo B benzeri: çekirdekler iki binaya bölünmüş (1–1); sunucu switch'leri A'da → A
    d = [cihaz("B-CS02", "CORE", "B"), cihaz("A-CS01", "CORE", "A"), cihaz("A-SS01", "SERVER_SWITCH", "A")]
    assert veri_merkezi_bul(d) == "A"


def test_veri_merkezi_esitlikte_veri_sirasinda_ilk():
    d = [cihaz("B-CS01", "CORE", "B"), cihaz("A-CS02", "CORE", "A")]
    assert veri_merkezi_bul(d) == "B"


def test_veri_merkezi_yoksa_none():
    assert veri_merkezi_bul([cihaz("X-AP1", "AP", "X")]) is None
    assert Ctx([], [], []).veri_merkezi is None


def test_kisa_ad():
    assert kisa_ad("BIDB-CS01") == "CS01"
    assert kisa_ad("C1") == "C1"            # önek yoksa kodun kendisi


def test_uplinks_birincil_ve_yedek():
    p, b = uplinks(ctx())
    assert {k: v["link_id"] for k, v in p.items()} == {"X": "L6", "Y": "L11"}
    assert {k: v["link_id"] for k, v in b.items()} == {"X": "L7"}
