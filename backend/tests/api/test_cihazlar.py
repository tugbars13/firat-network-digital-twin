"""api/cihazlar.py ve api/katalog.py: öneri, POST/PATCH/DELETE durum kodları, 422 sınırları, katalog.

Boş bir test kampüsünde (ornek-b, bir bina) veritabanına karşı koşar; Docker kapalıysa atlanır.
Fırat'ta ekle/sil gidiş-dönüşü tests/firat/test_firat_cihaz_yazma.py'de.
"""
import pytest
from sqlalchemy import select
from sqlmodel import Session

from backend.app.alan.fark import Degisiklik
from backend.app.depo.csv_deposu import CsvDeposu, CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.depo.sql_modelleri import Cihaz, CihazKatalogu
from backend.tests.conftest import KOK, api_istemcisi, tablolari_bosalt

ADRES = "/api/kampusler/ornek-b/cihazlar"
ERISIM = "Erişim switch 48×1G + 4×10G"


@pytest.fixture
def c(motor):
    tablolari_bosalt(motor)
    istemci = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    assert istemci.post("/api/kampusler", json={"kod": "ornek-b", "ad": "Örnek B (kurgusal)"}).status_code == 201
    assert istemci.post("/api/kampusler/ornek-b/binalar", json={
        "kod": "SPR", "ad": "Spor Salonu", "tur": "Destek binası", "kat": 2, "kullanici": 600,
        "enlem": 38.6745, "boylam": 39.196, "bolge": "Orta"}).status_code == 201
    yield istemci
    tablolari_bosalt(motor)


def test_oneri_yazmaz(c, motor):
    o = c.get(f"{ADRES}/oneri", params={"bina": "SPR", "tur": "ACCESS"}).json()
    assert (o["kod"], o["ad"], o["yonetim_ip"], o["model"], o["bolge"]) == \
           ("SPR-AS01", "Spor Salonu erişim switch'i 1", "10.1.1.1", ERISIM, "Orta")
    assert SqlDeposu(motor, "ornek-b").cihazlar() == []
    assert c.get(f"{ADRES}/oneri", params={"bina": "YOK", "tur": "AP"}).status_code == 422
    assert c.get(f"{ADRES}/oneri", params={"bina": "SPR", "tur": "ROUTER"}).status_code == 422


def test_ekle_onerilen_degerlerle_201_ve_listede(c, motor):
    r = c.post(ADRES, json={"bina": "SPR", "tur": "AP", "kat": 2})
    assert r.status_code == 201, r.text
    k = r.json()["kayit"]
    assert (k["kod"], k["yonetim_ip"], k["kat"], k["model"]) == \
           ("SPR-AP001", "10.2.1.1", 2, "Kablosuz erişim noktası (çift bant)")
    assert [u["kural"] for u in r.json()["uyarilar"]] == ["T6-izole-cihaz"]
    assert [d["kod"] for d in c.get(ADRES, params={"bina": "SPR"}).json()] == ["SPR-AP001"]
    # Bina sayımı kendiliğinden güncel (ADR-019): SPR'de artık 1 AP
    assert c.get("/api/kampusler/ornek-b/binalar").json()[0]["ap"] == 1
    # region/layer/synthetic_data "ek"te, model katalog_id'de (ek'e düşmedi)
    with Session(motor) as s:
        cihaz = s.scalars(select(Cihaz)).one()
        assert "model" not in (cihaz.ek or {}) and s.get(CihazKatalogu, cihaz.katalog_id).tur == "AP"


def test_ekle_verilen_model_kod_ip(c, motor):
    r = c.post(ADRES, json={"bina": "SPR", "tur": "ACCESS", "kod": "SPR-AS10", "ad": "Tribün dolabı",
                            "yonetim_ip": "10.1.1.10", "kat": 1, "rol": "uplink-primary", "model": ERISIM})
    assert r.status_code == 201
    k = r.json()["kayit"]
    assert (k["kod"], k["ad"], k["yonetim_ip"], k["rol"]) == \
           ("SPR-AS10", "Tribün dolabı", "10.1.1.10", "uplink-primary")
    assert SqlDeposu(motor, "ornek-b").cihaz_modelleri() == {"SPR-AS10": ERISIM}


@pytest.mark.parametrize("govde", [
    {"bina": "SPR", "tur": "ROUTER"}, {"tur": "AP"}, {"bina": "SPR"}, {"bina": "", "tur": "AP"},
    {"bina": "SPR", "tur": "AP", "kat": 0}, {"bina": "SPR", "tur": "AP", "kat": 3},          # SPR 2 katlı
    {"bina": "SPR", "tur": "AP", "yonetim_ip": "10.0.0.999"}, {"bina": "SPR", "tur": "AP", "yonetim_ip": "8.8.8.8"},
    {"bina": "SPR", "tur": "AP", "kod": "spr-ap1"}, {"bina": "SPR", "tur": "AP", "kod": "MUH-AP001"},
    {"bina": "SPR", "tur": "AP", "ad": "  "}, {"bina": "SPR", "tur": "AP", "model": ERISIM},
    {"bina": "SPR", "tur": "AP", "model": "Olmayan model"}, {"bina": "YOK", "tur": "AP"},
    {"bina": "SPR", "tur": "AP", "bilinmeyen": 1},
])
def test_ekle_gecersiz_422_hicbir_sey_yazilmaz(c, motor, govde):
    r = c.post(ADRES, json=govde)
    assert r.status_code == 422, r.text
    assert SqlDeposu(motor, "ornek-b").cihazlar() == []


def test_ayni_kod_ve_ayni_ip_409(c):
    c.post(ADRES, json={"bina": "SPR", "tur": "AP"})
    assert c.post(ADRES, json={"bina": "SPR", "tur": "AP", "kod": "SPR-AP001"}).status_code == 409
    r = c.post(ADRES, json={"bina": "SPR", "tur": "AP", "yonetim_ip": "10.2.1.1"})
    assert r.status_code == 409 and {h["kural"] for h in r.json()["hatalar"]} == {"T8-ip-cakisma"}


def test_duzenle(c, motor):
    c.post(ADRES, json={"bina": "SPR", "tur": "ACCESS"})
    c.post(ADRES, json={"bina": "SPR", "tur": "ACCESS"})
    r = c.patch(f"{ADRES}/SPR-AS01", json={"ad": "Kat 1", "kat": 2, "yonetim_ip": "10.1.1.50"})
    assert r.status_code == 200
    k = r.json()["kayit"]
    assert (k["ad"], k["kat"], k["yonetim_ip"]) == ("Kat 1", 2, "10.1.1.50")
    assert c.patch(f"{ADRES}/SPR-AS01", json={"yonetim_ip": "10.1.1.2"}).status_code == 409     # SPR-AS02'nin
    assert c.patch(f"{ADRES}/SPR-AS01", json={"model": "Kablosuz erişim noktası (çift bant)"}).status_code == 422
    assert c.patch(f"{ADRES}/YOK-AS01", json={"ad": "x"}).status_code == 404


@pytest.mark.parametrize("govde", [{}, {"ad": None}, {"kod": "SPR-AS09"}, {"tur": "AP"}, {"bina": "YOK"}, {"bina": None},
                                   {"kat": 0}, {"kat": 3}, {"yonetim_ip": "bozuk"}, {"yonetim_ip": "1.1.1.1"}])
def test_duzenle_gecersiz_422(c, motor, govde):
    c.post(ADRES, json={"bina": "SPR", "tur": "ACCESS"})
    assert c.patch(f"{ADRES}/SPR-AS01", json=govde).status_code == 422
    assert SqlDeposu(motor, "ornek-b").cihazlar()[0]["management_ip"] == "10.1.1.1"


def test_bagli_cihaz_silme_409_sonra_zincir(c, motor):
    c.post(ADRES, json={"bina": "SPR", "tur": "ACCESS"})
    c.post(ADRES, json={"bina": "SPR", "tur": "AP"})
    # Bağlantı uç noktası parça 4'te; şimdilik depo yazma yoluyla (aynı uygula) bir kablo eklenir
    SqlDeposu(motor, "ornek-b").uygula([("baglanti", Degisiklik("ekle", "L1", {
        "link_id": "L1", "source_device": "SPR-AP001", "target_device": "SPR-AS01", "link_type": "AP_ACCESS",
        "bandwidth_gbps": "1", "fiber_length_m": "", "primary_or_backup": "PRIMARY", "status": "up",
        "length_basis": "bina içi bakır kablo – uzunluk tanımlanmadı", "srlg": ""}))])
    r = c.delete(f"{ADRES}/SPR-AS01")
    assert r.status_code == 409 and r.json()["ayrinti"] == {"baglantilar": ["L1"]}
    r = c.delete(f"{ADRES}/SPR-AS01", params={"zincir": "true"})
    assert r.status_code == 200 and r.json()["kayit"]["silinen"] == {"cihaz": "SPR-AS01", "baglantilar": ["L1"]}
    d = SqlDeposu(motor, "ornek-b")
    assert [x["device_id"] for x in d.cihazlar()] == ["SPR-AP001"] and d.baglantilar() == []
    assert c.delete(f"{ADRES}/SPR-AP001").status_code == 200
    assert c.delete(f"{ADRES}/SPR-AP001").status_code == 404


def test_katalog_kampusun_altinda_genel_ve_kampuse_ozel(c, motor):
    """H2-K13: /api/kampusler/{k}/katalog/cihazlar = genel modeller + o kampüse özel modeller."""
    genel = c.get("/api/kampusler/ornek-b/katalog/cihazlar").json()
    assert [m["tur"] for m in genel] == ["CORE", "DISTRIBUTION", "ACCESS", "SERVER_SWITCH", "AP"]
    assert all(m["para_birimi"] == "TRY" and m["fiyat_kaynagi"] == "Kasım 2026 tasarım varsayımı" for m in genel)
    # Kampüse özel bir model: yalnız o kampüsün kataloğunda görünür
    c.post("/api/kampusler", json={"kod": "ornek-c", "ad": "Örnek C (kurgusal)"})
    # P7a'dan beri API'den eklenir (ADR-033). Önceden doğrudan veritabanına yazılıyordu; GET katalog artık önbelleği
    # doldurduğu için önbelleği atlayan yazma, bayat katalogla 422'ye düşerdi (servis yolu önbelleği temizler).
    r = c.post("/api/kampusler/ornek-b/katalog/cihazlar", json={
        "model": "Erişim switch 24×1G + 4×10G", "tur": "ACCESS", "port_sayisi": 24, "port_hizi_gbps": 1,
        "uplink_sayisi": 4, "uplink_hizi_gbps": 10, "birim_fiyat": 32000})
    assert r.status_code == 201, r.text
    b = c.get("/api/kampusler/ornek-b/katalog/cihazlar").json()
    assert [m["model"] for m in b] == [m["model"] for m in genel] + ["Erişim switch 24×1G + 4×10G"]
    assert c.get("/api/kampusler/ornek-c/katalog/cihazlar").json() == genel
    assert c.get("/api/kampusler/yok/katalog/cihazlar").status_code == 404
    assert c.get("/api/katalog/cihazlar").status_code == 404           # eski adres kaldırıldı (H2-K13)
    # Varsayılan model türün İLK kaydı kalır; kampüse özel model istekte seçilebilir
    r = c.post(ADRES, json={"bina": "SPR", "tur": "ACCESS", "model": "Erişim switch 24×1G + 4×10G"})
    assert r.status_code == 201 and r.json()["kayit"]["model"] == "Erişim switch 24×1G + 4×10G"
    assert c.post(ADRES, json={"bina": "SPR", "tur": "ACCESS"}).json()["kayit"]["model"] == ERISIM
    # Başka kampüsün özel modeli bu kampüste yok → 422 (ADR-014)
    c.post("/api/kampusler/ornek-c/binalar", json={"kod": "SPR", "ad": "Spor", "tur": "Fakülte", "kat": 1,
                                                    "kullanici": 0, "enlem": 38, "boylam": 39})
    assert c.post("/api/kampusler/ornek-c/cihazlar", json={"bina": "SPR", "tur": "ACCESS",
                                                           "model": "Erişim switch 24×1G + 4×10G"}).status_code == 422


# --- H2-K12: IP'siz cihaz -------------------------------------------------------------------------

def test_yonetim_ip_null_ip_siz_cihaz_gonderilmezse_oneri(c, motor):
    r = c.post(ADRES, json={"bina": "SPR", "tur": "AP", "yonetim_ip": None})
    assert r.status_code == 201 and r.json()["kayit"]["yonetim_ip"] is None     # yanıtta null = IP'siz
    assert c.post(ADRES, json={"bina": "SPR", "tur": "AP", "yonetim_ip": None}).status_code == 201   # ikinci IP'siz
    r = c.post(ADRES, json={"bina": "SPR", "tur": "AP"})
    assert r.json()["kayit"]["yonetim_ip"] == "10.2.1.1"                 # alan yok → öneri
    assert not {"T8-ip-gecersiz", "T8-ip-cakisma"} & {u["kural"] for u in r.json()["uyarilar"]}
    with Session(motor) as s:
        assert sorted(map(str, s.scalars(select(Cihaz.yonetim_ip)))) == ["10.2.1.1", "None", "None"]
    assert [d["management_ip"] for d in SqlDeposu(motor, "ornek-b").cihazlar()] == ["", "", "10.2.1.1"]


def test_patch_yonetim_ip_null_ip_kaldirir_digerleri_null_422(c, motor):
    c.post(ADRES, json={"bina": "SPR", "tur": "AP"})
    r = c.patch(f"{ADRES}/SPR-AP001", json={"yonetim_ip": None})
    assert r.status_code == 200 and r.json()["kayit"]["yonetim_ip"] is None
    assert c.patch(f"{ADRES}/SPR-AP001", json={"ad": None}).status_code == 422
    assert c.patch(f"{ADRES}/SPR-AP001", json={"yonetim_ip": "10.2.1.7"}).json()["kayit"]["yonetim_ip"] == "10.2.1.7"


def test_csv_deposunda_yazma_405_katalog_okunur():
    c = api_istemcisi(lambda kod: CsvDeposu(KOK / "data"), CsvKampusDeposu("firat", "Fırat (sentetik)"))
    a = "/api/kampusler/firat/cihazlar"
    assert c.post(a, json={"bina": "MUH", "tur": "AP"}).status_code == 405
    assert c.patch(f"{a}/MUH-AP001", json={"ad": "x"}).status_code == 405
    assert c.delete(f"{a}/MUH-AP001").status_code == 405
    assert len(c.get("/api/kampusler/firat/katalog/cihazlar").json()) == 5
    assert c.get("/api/kampusler/yok/katalog/cihazlar").status_code == 404
