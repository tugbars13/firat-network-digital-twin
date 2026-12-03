"""api/baglantilar.py ve GET .../katalog/kablolar: durum kodları, 422 sınırları (boş test kampüsünde).

Fırat'ta senaryolar (L0047, yer değiştirme, K9, dolu port) tests/firat/test_firat_baglanti_yazma.py'de.
Docker kapalıysa atlanır (CSV 405 testi hariç).
"""
import pytest

from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.tests.conftest import KOK, api_istemcisi, tablolari_bosalt

K = "/api/kampusler/ornek-b"


@pytest.fixture
def c(motor):
    tablolari_bosalt(motor)
    i = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    i.post("/api/kampusler", json={"kod": "ornek-b", "ad": "Örnek B (kurgusal)"})
    for kod, tur, kat, enlem in (("VM", "Veri merkezi", 1, 38.000), ("FAK", "Fakülte", 3, 38.004)):
        assert i.post(f"{K}/binalar", json={"kod": kod, "ad": kod, "tur": tur, "kat": kat, "kullanici": 800,
                                            "enlem": enlem, "boylam": 39.0, "bolge": "Orta"}).status_code == 201
    for bina, tur in (("VM", "CORE"), ("VM", "CORE"), ("FAK", "ACCESS"), ("FAK", "ACCESS"), ("FAK", "AP")):
        assert i.post(f"{K}/cihazlar", json={"bina": bina, "tur": tur}).status_code == 201
    yield i
    tablolari_bosalt(motor)


def test_collapsed_core_kampus_api_ile_kurulur(c, motor):
    """İkinci örnek kampüs biçimi (plan bölüm 9): dağıtım yok, erişim doğrudan iki çekirdeğe."""
    r = c.post(f"{K}/baglantilar", json={"uclar": ["VM-CS01", "VM-CS02"]})
    assert r.status_code == 201 and r.json()["kayit"]["link_type"] == "CORE_INTERCONNECT"
    r1 = c.post(f"{K}/baglantilar", json={"uclar": ["VM-CS01", "FAK-AS01"]})
    r2 = c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS02", "VM-CS02"]})
    assert [r.json()["kayit"]["primary_or_backup"] for r in (r1, r2)] == ["PRIMARY", "BACKUP"]
    k = r1.json()["kayit"]
    assert (k["source_device"], k["target_device"], k["link_type"], k["srlg"]) == \
           ("FAK-AS01", "VM-CS01", "BUILDING_UPLINK", "SRLG-FAK-VM")
    assert int(k["fiber_length_m"]) > 0 and k["length_basis"] == "K9 (bina koordinatlarından)"
    assert c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS01", "FAK-AS02"]}).json()["kayit"]["link_type"] == "ACCESS_RING"
    r = c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AP001", "FAK-AS01"]})
    assert r.status_code == 201
    # /docs bulgu 5 (3 Aralık): yazma yanıtında ve okumada kablo türü var, veritabanına yazılanla aynı
    assert r.json()["kayit"]["kablo_turu"] == "Bakır Cat6 1G"
    assert (r1.json()["kayit"]["kablo_turu"], r2.json()["kayit"]["kablo_turu"]) == (
        "Tek modlu fiber OS2 10G (binalar arası)",) * 2
    okunan = {l["link_id"]: l["kablo_turu"] for l in c.get(f"{K}/baglantilar?hepsi=true").json()}
    assert SqlDeposu(motor, "ornek-b").baglanti_kablo_turleri() == {
        "L0001": "Çok modlu fiber OM4 40G (bina içi)", "L0002": "Tek modlu fiber OS2 10G (binalar arası)",
        "L0003": "Tek modlu fiber OS2 10G (binalar arası)", "L0004": "Çok modlu fiber OM4 10G (bina içi)",
        "L0005": "Bakır Cat6 1G"} == okunan
    # FAK artık iki hatlı: yedek uyarısı yok; binalar listesinde yedek_hat True
    fak = next(b for b in c.get(f"{K}/binalar").json() if b["kod"] == "FAK")
    assert fak["yedek_hat"] is True and fak["ap"] == 1
    # Üçüncü üst hat: 409
    assert c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS02", "VM-CS01"]}).status_code == 409


@pytest.mark.parametrize("govde, kod", [
    ({"uclar": ["FAK-AS01"]}, 422), ({"uclar": ["FAK-AS01", "FAK-AS02", "VM-CS01"]}, 422), ({}, 422),
    ({"uclar": ["FAK-AS01", "YOK"]}, 422), ({"uclar": ["FAK-AP001", "VM-CS01"]}, 422),
    ({"uclar": ["FAK-AS01", "FAK-AS01"]}, 422), ({"uclar": ["FAK-AS01", "FAK-AS02"], "tur": "DIST_CORE"}, 422),
    ({"uclar": ["FAK-AS01", "FAK-AS02"], "kod": "l1"}, 422), ({"uclar": ["VM-CS01", "VM-CS02"], "yedek": True}, 422),
])
def test_ekle_gecersiz(c, motor, govde, kod):
    assert c.post(f"{K}/baglantilar", json=govde).status_code == kod
    assert SqlDeposu(motor, "ornek-b").baglantilar() == []


def test_baska_kampusun_cihazina_kablo_422(c, motor):
    """ADR-014: uçlar yalnız adresteki kampüste aranır; başka kampüsün cihazı "yok" sayılır → 422, hiçbir şey
    yazılmaz. Aynı kodlu cihaz iki kampüste de olsa (her kampüsün kendi VM-CS01'i) karışmaz."""
    c.post("/api/kampusler", json={"kod": "ornek-c", "ad": "Örnek C (kurgusal)"})
    c.post("/api/kampusler/ornek-c/binalar", json={"kod": "DIS", "ad": "Dış", "tur": "Fakülte", "kat": 1,
                                                    "kullanici": 0, "enlem": 38.01, "boylam": 39.0})
    assert c.post("/api/kampusler/ornek-c/cihazlar", json={"bina": "DIS", "tur": "ACCESS"}).status_code == 201
    r = c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS01", "DIS-AS01"]})
    assert r.status_code == 422 and "DIS-AS01" in r.json()["detail"]
    assert SqlDeposu(motor, "ornek-b").baglantilar() == [] and SqlDeposu(motor, "ornek-c").baglantilar() == []
    # ornek-c'nin adresinden ornek-b'nin cihazı da yok
    assert c.post("/api/kampusler/ornek-c/baglantilar", json={"uclar": ["DIS-AS01", "FAK-AS01"]}).status_code == 422


def test_ayni_kablo_409_dolu_port_409(c):
    c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS01", "FAK-AS02"]})
    r = c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS02", "FAK-AS01"]})
    assert r.status_code == 409 and {h["kural"] for h in r.json()["hatalar"]} == {"T5-ayni-kablo"}
    c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AP001", "FAK-AS01"]})
    r = c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AP001", "FAK-AS02"]})
    assert r.status_code == 409 and {h["kural"] for h in r.json()["hatalar"]} == {"port-dolu"}


def test_patch_ve_delete(c):
    c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS01", "VM-CS01"]})
    c.post(f"{K}/baglantilar", json={"uclar": ["FAK-AS02", "VM-CS02"]})
    r = c.patch(f"{K}/baglantilar/L0002", json={"yedek": False})
    assert r.status_code == 200 and r.json()["kayit"]["primary_or_backup"] == "PRIMARY"
    hepsi = {l["link_id"]: l["primary_or_backup"] for l in c.get(f"{K}/baglantilar", params={"hepsi": "true"}).json()}
    assert hepsi == {"L0001": "BACKUP", "L0002": "PRIMARY"}
    k = c.patch(f"{K}/baglantilar/L0001", json={"srlg": "KANAL-1"}).json()["kayit"]
    assert k["srlg"] == "KANAL-1" and k["kablo_turu"] == "Tek modlu fiber OS2 10G (binalar arası)"   # PATCH yanıtı da
    for govde in ({}, {"yedek": None}, {"uclar": ["A", "B"]}, {"fiber_length_m": "5"}):
        assert c.patch(f"{K}/baglantilar/L0001", json=govde).status_code == 422
    assert c.patch(f"{K}/baglantilar/YOK", json={"srlg": "x"}).status_code == 404
    r = c.delete(f"{K}/baglantilar/L0002")
    assert r.status_code == 200 and r.json()["kayit"] == {"silinen": {"baglanti": "L0002"}}
    assert "K7-yedek-hat-eksik" not in {u["kural"] for u in r.json()["uyarilar"]}     # 800 kullanıcı: K7 gerekmez
    assert c.delete(f"{K}/baglantilar/L0002").status_code == 404


def test_kablo_katalogu(c):
    k = c.get(f"{K}/katalog/kablolar").json()
    assert [x["ad"] for x in k] == ["Bakır Cat6 1G", "Çok modlu fiber OM4 10G (bina içi)",
                                    "Çok modlu fiber OM4 40G (bina içi)", "Tek modlu fiber OS2 10G (binalar arası)",
                                    "Tek modlu fiber OS2 40G (binalar arası)"]
    assert all(x["fiyat_kaynagi"] == "Kasım 2026 tasarım varsayımı" and x["para_birimi"] == "TRY" for x in k)
    assert c.get("/api/kampusler/yok/katalog/kablolar").status_code == 404


def test_csv_deposunda_405_ve_kablo_katalogu():
    c = api_istemcisi(lambda kod: CsvDeposu(KOK / "data"), CsvKampusDeposu("firat", "Fırat (sentetik)"))
    a = "/api/kampusler/firat/baglantilar"
    assert c.post(a, json={"uclar": ["MUH-AS01", "MUH-AS03"]}).status_code == 405
    assert c.patch(f"{a}/L0047", json={"srlg": "x"}).status_code == 405
    assert c.delete(f"{a}/L0047").status_code == 405
    assert len(c.get("/api/kampusler/firat/katalog/kablolar").json()) == 5
    # Okumada kablo türü CSV'de de dolu (tohum listesi; veritabanıyla aynı olduğu golden master'da): 617 AP = 617 bakır
    turler = [l["kablo_turu"] for l in c.get(f"{a}?hepsi=true").json()]
    assert len(turler) == 763 and None not in turler and turler.count("Bakır Cat6 1G") == 617


def test_uzun_hat_kaydedilir_kablo_mesafe_uyarisi(c):
    """ADR-022: ~30 km uzaktaki binaya hat 201 ile kaydedilir, yanıtta kablo-mesafe UYARI'sı (OS2 10.000 m)."""
    c.post(f"{K}/binalar", json={"kod": "UZK", "ad": "Uzak yerleşke", "tur": "Fakülte", "kat": 1, "kullanici": 50,
                                 "enlem": 38.2, "boylam": 39.0, "bolge": "Uzak"})
    c.post(f"{K}/cihazlar", json={"bina": "UZK", "tur": "ACCESS"})
    r = c.post(f"{K}/baglantilar", json={"uclar": ["UZK-AS01", "VM-CS01"]})
    assert r.status_code == 201 and int(r.json()["kayit"]["fiber_length_m"]) > 10000
    assert [(u["kural"], u["oge"]) for u in r.json()["uyarilar"] if u["kural"] == "kablo-mesafe"] == [("kablo-mesafe", "L0001")]
    assert ("kablo-mesafe", "L0001") in {(u["kural"], u["oge"]) for u in c.get(f"{K}/uyarilar").json()["uyarilar"]}
