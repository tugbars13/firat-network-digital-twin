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


# --- H3 P5a: bina detayı ve taşımada şekil kaydırma (ADR-029) -----------------------------------------------

def _sekiller(c) -> dict[str, dict]:
    return {f["properties"]["kod"]: f for f in c.get("/api/kampusler/firat/bina-sekilleri").json()["features"]}


def _koseler(sekil: dict) -> list[list[float]]:
    """Şeklin bütün köşeleri düz liste (geometri + 3B parçaları), karşılaştırma için."""
    def nokta(x):
        return isinstance(x, list) and len(x) in (2, 3) and all(isinstance(v, (int, float)) for v in x)

    def gez(x):
        if nokta(x):
            yield x
        elif isinstance(x, list):
            for a in x:
                yield from gez(a)
    parcalar = [(p["d_poligon"], p.get("delik")) for p in sekil["properties"]["parcalar"]]
    return list(gez(sekil["geometry"]["coordinates"])) + list(gez([list(p) for p in parcalar]))


def test_bina_detayi_yazma_kaydiyla_ayni_yoksa_404(firat):
    _, c = firat
    r = c.get(f"{ADRES}/MUH")
    assert r.status_code == 200
    k = r.json()
    liste = {b["kod"]: b for b in c.get(ADRES).json()}
    assert {a: k[a] for a in liste["MUH"]} == liste["MUH"]                 # GET /binalar ile aynı alanlar
    assert k["kritik"] is False and k["veri_merkezi"] is False and k["ap_onerilen"] > 0
    assert c.get(f"{ADRES}/REK").json()["kritik"] is True                 # topoloji.csv: kritik
    assert c.get(f"{ADRES}/BIDB").json()["veri_merkezi"] is True
    assert c.get(f"{ADRES}/YOK").status_code == 404


def test_osm_binasi_tasininca_sekli_aynen_kayar_geri_tasininca_yerine_doner(firat):
    """TEK'in şekli OpenStreetMap'ten: taşınınca her köşe Δ kadar kayar, kaynak (atıf) korunur; diğer binaların
    şekli değişmez. Geri taşınınca köşeler eski değerlere döner (float toplama; yaklaşık eşit)."""
    motor, c = firat
    once = _sekiller(c)
    tek = next(b for b in CSV.binalar() if b["kod"] == "TEK")
    d_enlem, d_boylam = 0.0015, -0.0020
    r = c.patch(f"{ADRES}/TEK", json={"enlem": float(tek["enlem"]) + d_enlem, "boylam": float(tek["boylam"]) + d_boylam})
    assert r.status_code == 200, r.text
    sonra = _sekiller(c)
    assert len(_koseler(sonra["TEK"])) == len(_koseler(once["TEK"])) > 4
    for (bx, ey), (yb, ye) in zip(_koseler(once["TEK"]), _koseler(sonra["TEK"])):
        assert yb == pytest.approx(bx + d_boylam, abs=1e-12) and ye == pytest.approx(ey + d_enlem, abs=1e-12)
    assert sonra["TEK"]["properties"] == {**once["TEK"]["properties"], "parcalar": sonra["TEK"]["properties"]["parcalar"]}
    assert sonra["TEK"]["properties"]["kaynak"] == "OpenStreetMap"
    assert {k: v for k, v in sonra.items() if k != "TEK"} == {k: v for k, v in once.items() if k != "TEK"}
    assert SqlDeposu(motor, "firat").surum() == 2                          # bina + K9 hatları + şekil: tek işlem

    assert c.patch(f"{ADRES}/TEK", json={"enlem": float(tek["enlem"]), "boylam": float(tek["boylam"])}).status_code == 200
    geri = _sekiller(c)
    assert [pytest.approx(p, abs=1e-12) for p in _koseler(once["TEK"])] == _koseler(geri["TEK"])


def test_konum_disi_duzenleme_sekle_dokunmaz(firat):
    _, c = firat
    once = _sekiller(c)
    assert c.patch(f"{ADRES}/KUT", json={"ad": "Merkezi Kütüphane", "kullanici": 500}).status_code == 200
    assert _sekiller(c) == once


def test_kat_degisince_yalniz_yukseklik_olceklenir(firat):
    """ADR-034 (13 Aralık): kat 4 → 5 olunca 3B yüksekliği 14 → 17,5 m; köşeler, kaynak ve diğer binalar aynı."""
    _, c = firat
    once = _sekiller(c)
    assert c.patch(f"{ADRES}/KUT", json={"ad": "Merkezi Kütüphane", "kat": 5}).status_code == 200
    sonra = _sekiller(c)
    assert _koseler(sonra["KUT"]) == _koseler(once["KUT"]) and sonra["KUT"]["geometry"] == once["KUT"]["geometry"]
    p0, p1 = once["KUT"]["properties"], sonra["KUT"]["properties"]
    assert (p0["kat"], p0["yukseklik_m"]) == (4, 14.0) and (p1["kat"], p1["yukseklik_m"]) == (5, 17.5)
    assert [x["yukseklik_m"] for x in p1["parcalar"]] == [17.5] * len(p0["parcalar"])
    assert p1["kaynak"] == "OpenStreetMap"
    assert {k: v for k, v in sonra.items() if k != "KUT"} == {k: v for k, v in once.items() if k != "KUT"}


def test_sekilsiz_bina_tasininca_yalniz_nokta_degisir(firat):
    motor, c = firat
    govde = {"kod": "YNI", "ad": "Yeni bina", "tur": "Destek binası", "kat": 2, "kullanici": 100,
             "enlem": 38.676, "boylam": 39.201}
    assert c.post(ADRES, json=govde).status_code == 201
    once = _sekiller(c)
    r = c.patch(f"{ADRES}/YNI", json={"enlem": 38.677, "boylam": 39.202})
    assert r.status_code == 200 and (r.json()["kayit"]["enlem"], r.json()["kayit"]["boylam"]) == (38.677, 39.202)
    assert _sekiller(c) == once and "YNI" not in once                       # şekil yok, olmadı da


def test_tasima_kablo_turunun_azami_uzunlugunu_asarsa_uyari_kayit_yapilir(firat):
    """Soru (P5a): uzunluk koordinattan (K9) türediği için uzak taşıma tek modlu fiberin 10.000 m sınırını
    aşabilir. Mevcut kural KabloMesafeSiniri UYARI'dır (ADR-022): kayıt yapılır (200), uyarı döner.
    MUH ~0,1° (≈ 11 km) kuzeye: MUH-DS01'in çekirdek hatları ve ona bağlı bina hatları sınırı aşar."""
    motor, c = firat
    muh = next(b for b in CSV.binalar() if b["kod"] == "MUH")
    r = c.patch(f"{ADRES}/MUH", json={"enlem": float(muh["enlem"]) + 0.1})
    assert r.status_code == 200, r.text
    mesafe_uyarilari = [u for u in r.json()["uyarilar"] if u["kural"] == "kablo-mesafe"]
    assert {u["oge"] for u in mesafe_uyarilari} == {"L0002", "L0003", "L0048", "L0118", "L0148", "L0168", "L0195", "L0226"}
    assert all(u["seviye"] == "UYARI" and "azami 10000 m" in u["mesaj"] for u in mesafe_uyarilari)
    assert SqlDeposu(motor, "firat").surum() == 2
