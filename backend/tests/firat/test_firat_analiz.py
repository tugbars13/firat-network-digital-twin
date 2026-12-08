"""Analiz panosu uçları Fırat'ta (H3 P8a): 20:1 tablosu /uyarilar ile, N-1 /senaryo ile aynı; CSV = SQL (golden master
gibi); korunan kampüste okuma çalışır, sürüm değişmez. SQL testleri Docker kapalıyken atlanır."""
import pytest

from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.altyapi.yapilandirma import Ayarlar
from backend.app.api.bagimliliklar import depo_fabrikasi
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.tests.conftest import api_istemcisi

K = "/api/kampusler/firat"
ASAN = ["MUH", "TIP", "IIBF", "TEK", "EGT", "YEM", "FEN", "ITB", "SAG"]


@pytest.fixture(scope="module")
def csv():
    return api_istemcisi(depo_fabrikasi(Ayarlar(depo_turu="csv")))


def test_kapasite_20_1_asan_binalar_uyarilarla_ayni(csv):
    k = csv.get(f"{K}/analiz/kapasite").json()
    asan = [s["bina"] for s in k["binalar"] if s["asim"]]
    uyari = {b["oge"] for b in csv.get(f"{K}/uyarilar").json()["uyarilar"] if b["kural"] == "20:1-asimi"}
    assert k["asan_sayisi"] == len(asan) == len(uyari) == 9 and set(asan) == uyari
    assert asan == ASAN                                                      # büyükten küçüğe: MUH 39,4 … SAG 21,5
    assert [s["oran"] for s in k["binalar"]] == sorted((s["oran"] for s in k["binalar"]), reverse=True)
    assert all(s["oran"] > k["esik"] for s in k["binalar"] if s["asim"])
    assert all(s["oran"] <= k["esik"] for s in k["binalar"] if not s["asim"])
    assert (k["esik"], k["hat_gbps"], len(k["binalar"])) == (20, 10, 19)
    assert [h["bina"] for h in k["hesaplanamayan"]] == ["BIDB"]              # veri merkezi


def test_n1_her_satir_senaryo_ile_ayni(csv):
    y = csv.get(f"{K}/analiz/yedeklilik").json()["satirlar"]
    # 3 dağıtım + 2 sunucu switch'i + 2 çekirdek; en kötüden iyiye (sunucu switch'i BIDB'yi kısmi etkiler: 3 cihaz)
    assert [(s["arizali"], s["tur"], s["tur_adi"]) for s in y] == [
        ("MUH-DS01", "DISTRIBUTION", "Dağıtım"), ("REK-DS01", "DISTRIBUTION", "Dağıtım"),
        ("TEK-DS01", "DISTRIBUTION", "Dağıtım"), ("BIDB-SS01", "SERVER_SWITCH", "Sunucu"),
        ("BIDB-SS02", "SERVER_SWITCH", "Sunucu"), ("BIDB-CS01", "CORE", "Çekirdek"), ("BIDB-CS02", "CORE", "Çekirdek")]
    assert [s["arizali"] for s in y if s["etkisiz"]] == ["BIDB-CS01", "BIDB-CS02"]      # yalnız çekirdekler etkisiz
    ss01 = next(s for s in y if s["arizali"] == "BIDB-SS01")
    assert (ss01["kopan_binalar"], ss01["kismi_binalar"], ss01["erisilemeyen_cihaz"]) == ([], ["BIDB"], 3)
    for s in y:
        e = csv.post(f"{K}/senaryo", json={"arizali_cihazlar": [s["arizali"]], "kopan_baglantilar": []}).json()
        assert s["kopan_binalar"] == e["cevrimdisi_binalar"]
        assert s["kismi_binalar"] == e["kismi_binalar"]
        assert s["yedege_gecen_binalar"] == e["yedege_gecen_binalar"]
        assert s["devreye_giren_yedekler"] == e["devreye_giren_yedekler"]
        assert s["erisilemeyen_cihaz"] == len(e["kopan_cihazlar"]) and s["kaybedilen_ap"] == e["kaybedilen_ap"]
    muh = y[0]
    assert (muh["kopan_binalar"], muh["yedege_gecen_binalar"], muh["erisilemeyen_cihaz"]) == (
        ["AKM", "ECZ", "ILH", "MIM", "MUZ"], ["MUH"], 116)                   # ADR-032 ile aynı


def test_sql_csv_ile_ayni_ve_korunan_kampuste_okunur(csv, firat_veritabaninda):
    motor = firat_veritabaninda
    sql = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor),
                        koruma=KampusKorumasi(frozenset({"firat"}), "firat-deneme"))
    surum = next(k for k in sql.get("/api/kampusler").json() if k["kod"] == "firat")["surum"]
    for uc in ("analiz/kapasite", "analiz/yedeklilik"):
        r = sql.get(f"{K}/{uc}")
        assert r.status_code == 200 and r.json() == csv.get(f"{K}/{uc}").json()
    assert next(k for k in sql.get("/api/kampusler").json() if k["kod"] == "firat")["surum"] == surum


def test_olmayan_kampus_404(csv):
    assert csv.get("/api/kampusler/yok/analiz/kapasite").status_code == 404
