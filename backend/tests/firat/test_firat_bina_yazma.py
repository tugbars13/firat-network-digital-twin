"""REG: Fırat'ın veritabanı kopyasında bina düzenleme ve silme (H2 2b), API üzerinden.

- Bina taşınınca binalar arası hatların uzunluğu K9 ile yenilenir; geri taşınınca veri CSV ile birebir aynı
  (Fırat REG bozulmuyor). Diğer hatlar ve binalar değişmez.
- Cihazı olan bina önce 409 + liste; ?zincir=true ile cihaz ve bağlantılarıyla birlikte silinir.
Her test Fırat'ı yeniden içe aktarır (testler veriyi değiştirir); Docker kapalıysa atlanır.
"""
import pytest
from sqlmodel import Session

from backend.app.alan.geo import mesafe
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI

ADRES = "/api/kampusler/firat/binalar"
CSV = CsvDeposu(VERI)


@pytest.fixture
def firat(motor):
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor, api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    tablolari_bosalt(motor)


def _bina_of():
    return {d["device_id"]: d["building_id"] for d in CSV.cihazlar()}


def test_muh_tasininca_k9_uzunluklari_yenilenir_geri_tasininca_veri_ayni(firat):
    motor, c = firat
    muh = next(b for b in CSV.binalar() if b["kod"] == "MUH")
    r = c.patch(f"{ADRES}/MUH", json={"enlem": float(muh["enlem"]) + 0.002, "boylam": float(muh["boylam"]) + 0.003})
    assert r.status_code == 200, r.text
    d = SqlDeposu(motor, "firat")
    binalar = {b["kod"]: b for b in d.binalar()}
    bina_of, eski = _bina_of(), {l["link_id"]: l for l in CSV.baglantilar()}
    degisen = []
    for l in d.baglantilar():
        a, b = bina_of[l["source_device"]], bina_of[l["target_device"]]
        if "MUH" in (a, b) and a != b and l["fiber_length_m"]:
            assert l["fiber_length_m"] == str(mesafe(binalar[a], binalar[b])), l["link_id"]   # T14 ile aynı denetim
            degisen.append(l["link_id"])
        else:
            assert l == eski[l["link_id"]]               # MUH'a dokunmayan hat değişmedi
    # MUH-DS01'in 2 çekirdek hattı (L0002/3) + MUH-DS01'e bağlanan binaların 6 bina hattı (MUH'un kendisi bina içi)
    assert degisen == ["L0002", "L0003", "L0048", "L0118", "L0148", "L0168", "L0195", "L0226"]
    assert d.surum() == 2
    # Geri taşı: veri, asıl CSV ile birebir aynı (koordinat metni dahil; Fırat'ta sonu sıfırlı değer yok, ADR-016)
    assert c.patch(f"{ADRES}/MUH", json={"enlem": float(muh["enlem"]), "boylam": float(muh["boylam"])}).status_code == 200
    d = SqlDeposu(motor, "firat")
    assert d.binalar() == CSV.binalar() and d.baglantilar() == CSV.baglantilar() and d.cihazlar() == CSV.cihazlar()


def test_ilgisiz_alan_duzenlemesi_yalniz_o_alani_degistirir_uyarisiz(firat):
    motor, c = firat
    r = c.patch(f"{ADRES}/KUT", json={"ad": "Merkezi Kütüphane"})
    g = r.json()
    assert r.status_code == 200 and g["uyarilar"] == [] and g["ozet"]["once"] == g["ozet"]["sonra"]
    beklenen = [{**b, "ad": "Merkezi Kütüphane"} if b["kod"] == "KUT" else b for b in CSV.binalar()]
    assert SqlDeposu(motor, "firat").binalar() == beklenen


def test_cihazli_bina_once_409_liste_sonra_zincirle_silinir(firat):
    motor, c = firat
    r = c.delete(f"{ADRES}/MUH")
    assert r.status_code == 409
    a = r.json()["ayrinti"]
    bina_of = _bina_of()
    assert a["cihazlar"] == [d["device_id"] for d in CSV.cihazlar() if d["building_id"] == "MUH"]
    # Bağlantılar: MUH cihazlarına dokunan HER hat (Batı binalarının MUH-DS01'e giden bina hatları dahil)
    assert a["baglantilar"] == [l["link_id"] for l in CSV.baglantilar()
                                if "MUH" in (bina_of[l["source_device"]], bina_of[l["target_device"]])]
    assert SqlDeposu(motor, "firat").surum() == 1        # hiçbir şey yazılmadı

    r = c.delete(f"{ADRES}/MUH", params={"zincir": "true"})
    assert r.status_code == 200
    d = SqlDeposu(motor, "firat")
    assert "MUH" not in {b["kod"] for b in d.binalar()}
    assert len(d.cihazlar()) == 733 - len(a["cihazlar"]) and len(d.baglantilar()) == 763 - len(a["baglantilar"])
    g = r.json()
    # Batı dağıtım switch'i (MUH-DS01) gitti: birincil hattı ona bağlı binalar koptu
    assert g["ozet"]["sonra"]["cevrimdisi_bina"] > 0 and g["ozet"]["once"]["cevrimdisi_bina"] == 0
    assert g["kayit"]["silinen"]["bina"] == "MUH"


def test_firatta_ikinci_veri_merkezi_yazim_farkiyla_da_409(firat):
    """/docs bulgu 1'in Fırat'taki hâli (3 Aralık): "Veri Merkezi" önceden sıradan bina olarak eklenip K7 uyarısı
    veriyordu. Artık veri merkezi olarak tanınır; Fırat'ta BIDB zaten veri merkezi olduğu için 409 döner."""
    _, c = firat
    govde = {"kod": "VM2", "ad": "Yedek veri merkezi", "tur": "Veri Merkezi", "kat": 2, "kullanici": 100,
             "enlem": 38.676, "boylam": 39.201}
    r = c.post(ADRES, json=govde)
    assert r.status_code == 409 and [h["kural"] for h in r.json()["hatalar"]] == ["tek-veri-merkezi"] * 2
    assert c.post(ADRES, json={**govde, "tur": "Destek Binası"}).json()["kayit"]["tur"] == "Destek binası"
