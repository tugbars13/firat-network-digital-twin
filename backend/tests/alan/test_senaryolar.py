"""alan/senaryolar.py: tek/ikili arıza senaryoları, SPOF ve fiziksel ortak arıza olayları.

Sentetik ağ (ornek_ag.py): X yedekli (AS02 → D2), Y yedeksiz (yalnız D1).
"""
from backend.app.alan.graf import Ctx
from backend.app.alan.senaryolar import physical_events, scenarios, spof, summarize
from backend.tests.alan.ornek_ag import cihaz, ctx


def test_summarize():
    off, part, lost = summarize({"X": (1, 2), "Y": (0, 1), "Z": (3, 3)})
    assert off == ["Y"] and part == ["X (1/2 AP)"] and lost == 2


def test_spof_yedeksiz_binanin_tek_noktalarini_bulur():
    sp = spof(ctx())
    cihazlar = {x["eleman"] for x in sp if x["tur"] == "cihaz"}
    assert cihazlar == {"D1", "Y-AS01"}
    hatlar = [x["eleman"] for x in sp if x["tur"] == "bağlantı"]
    assert hatlar == ["L11 Y-AS01–D1 (BUILDING_UPLINK)"]
    # Yedekli X hiçbir tek arızada tamamen çevrimdışı kalmaz
    assert all("X" not in x["cevrimdisi_bina"] for x in sp)


def test_spof_zaten_cevrimdisi_binayi_saymaz():
    """1 Aralık 2026: Y-AP1'in kablosu silinince Y arızasız da çevrimdışıdır. Eskiden bu yüzden
    her eleman SPOF görünüyordu (16); artık yalnız X'i düşürebilecek eleman kalmadığı için 0."""
    from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR
    sp = spof(Ctx(BINALAR, CIHAZLAR, [h for h in HATLAR if h["link_id"] != "L12"]))
    assert sp == []


def test_dagitim_arizasi_senaryosu():
    s3 = scenarios(ctx())["S3_dagitim_switchi"]
    assert [r["senaryo"] for r in s3] == ["D1 arızalı", "D2 arızalı"]
    assert s3[0]["cevrimdisi_bina"] == ["Y"] and s3[1]["cevrimdisi_bina"] == []


def test_ikili_arizada_tek_arizaya_dayanikli_bina():
    s6 = scenarios(ctx())["S6_ikili_ariza"]
    assert s6["tek_arizaya_dayanikli_binalar"] == ["X"]
    assert s6["bina_kaybettiren_cift"] > 0


def test_fiziksel_olaylar_veriden_uretilir():
    E = physical_events(ctx())
    assert [e[0] for e in E] == [
        "DC binası tümüyle devre dışı (enerji, yangın, su baskını)",
        "C1 ve C2 aynı anda arızalı (cihaz arızası)",
        "B1–DC fiber güzergâhı kazıda kesildi (SRLG-D1-DC, 2 hat)",
        "B2–DC fiber güzergâhı kazıda kesildi (SRLG-D2-DC, 2 hat)",
    ]
    assert E[0][1] == {"drop_nodes": {"C1", "C2"}}
    assert E[2][1] == {"drop_links": {"L2", "L3"}}


def test_srlg_kesintisi_bina_transitiyle_ayakta_kalir():
    # D1'in iki çekirdek hattı aynı güzergâhta: kazı ikisini birden keser. Y yine de düşmez, çünkü
    # D1 → X-AS01 → halka → X-AS02 → D2 → çekirdek yolu kalır (erişim katmanı transit olur).
    # Fırat raporundaki "bina üzerinden transit" durumunun küçük örneği (T19, Senaryo A).
    c = ctx()
    _, kw = physical_events(c)[2]
    assert kw == {"drop_links": {"L2", "L3"}}
    assert c.impact(**kw)["cevrimdisi"] == []
    assert c.impact(drop_links=kw["drop_links"] | {"L8"})["cevrimdisi"] == ["Y"]   # halka da koparsa Y düşer


def test_cekirdek_ve_veri_merkezi_yoksa_olay_yok():
    # Yeni, henüz omurgası kurulmamış kampüs: boş ya da anlamsız olay üretilmemeli
    E = physical_events(Ctx([], [cihaz("X-AP1", "AP", "X")], []))
    assert E == []
