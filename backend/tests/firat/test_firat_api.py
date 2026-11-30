"""REG: API yanıtlarının Fırat örnek kampüsündeki beklenen değerleri (20 bina, 733 cihaz, 763 bağlantı ...).

Her test dört kez koşar: {CSV deposu, veritabanı (SqlDeposu)} × {eski adres /api, yeni adres
/api/kampusler/firat}. Veritabanı sürümleri Docker kapalıysa atlanır.

Sonda API golden master: aynı istek listesi bütün depo/adres birleşimlerine gönderilir,
yanıtlar BİREBİR aynı olmalı (3 Aralık; CSV'den veritabanına geçişte API davranışı değişmedi).
"""
import json

import pytest

ONEKLER = ["/api", "/api/kampusler/firat"]


@pytest.fixture(params=["csv", "sql"])
def c(request):
    return request.getfixturevalue(f"{request.param}_istemci")


@pytest.mark.parametrize("onek", ONEKLER)
def test_ozet_envanter(c, onek):
    o = c.get(f"{onek}/ozet").json()
    assert (o["bina"], o["cihaz"], o["baglanti"]) == (20, 733, 763)
    assert o["cihaz_turleri"] == {"CORE": 2, "DISTRIBUTION": 3, "ACCESS": 109, "SERVER_SWITCH": 2, "AP": 617}


@pytest.mark.parametrize("onek", ONEKLER)
def test_binalar_konumlu(c, onek):
    b = c.get(f"{onek}/binalar").json()
    assert len(b) == 20 and all(38.6 < x["enlem"] < 38.7 and 39.1 < x["boylam"] < 39.3 for x in b)
    assert sum(x["yedek_hat"] for x in b) == 8


@pytest.mark.parametrize("onek", ONEKLER)
def test_omurga_baglantilari(c, onek):
    assert len(c.get(f"{onek}/baglantilar").json()) == 38          # 27 + 6 + 1 + 4
    assert len(c.get(f"{onek}/baglantilar?hepsi=true").json()) == 763


@pytest.mark.parametrize("onek", ONEKLER)
def test_senaryo_dogrulama_raporuyla_ayni(c, onek):
    # Doğrulama raporu: TEK-DS01 arızasında yedeksiz Orta bölge binaları çevrimdışı kalır
    r = c.post(f"{onek}/senaryo", json={"arizali_cihazlar": ["TEK-DS01"]}).json()
    assert "TEK" not in r["cevrimdisi_binalar"] and r["cevrimdisi_binalar"]
    # İki çekirdek birden giderse bütün kampüs düşer
    r = c.post(f"{onek}/senaryo", json={"arizali_cihazlar": ["BIDB-CS01", "BIDB-CS02"]}).json()
    assert len(r["cevrimdisi_binalar"]) == 20


# --- API golden master ---------------------------------------------------------------------------

GET_ISTEKLERI = ["/ozet", "/binalar", "/cihazlar", "/cihazlar?bina=MUH", "/cihazlar?tur=AP",
                 "/cihazlar?bina=MUH&tur=ACCESS", "/baglantilar", "/baglantilar?hepsi=true", "/bina-sekilleri"]
SENARYOLAR = [{}, {"arizali_cihazlar": ["TEK-DS01"]}, {"arizali_cihazlar": ["BIDB-CS01", "BIDB-CS02"]},
              {"kopan_baglantilar": ["L0047"]}, {"arizali_cihazlar": ["YOK-01"]},
              {"arizali_cihazlar": ["MUH-DS01"], "kopan_baglantilar": ["L0002"]}]


def yanitlar(istemci, onek: str) -> dict[str, list]:
    """Bütün isteklerin (durum kodu, gövde) çiftleri. Gövdeler JSON olarak karşılaştırılır:
    bina-sekilleri'nde anahtar SIRASI farklı olabilir (JSONB), içerik aynı olmalıdır."""
    out = {}
    for u in GET_ISTEKLERI:
        r = istemci.get(onek + u)
        out["GET " + u] = [r.status_code, r.json()]
    for p in SENARYOLAR:
        r = istemci.post(onek + "/senaryo", json=p)
        out["POST /senaryo " + json.dumps(p)] = [r.status_code, r.json()]
    return out


def test_golden_master_csv_ve_veritabani_eski_ve_yeni_adres_ayni(csv_istemci, sql_istemci):
    temel = yanitlar(csv_istemci, "/api")                      # bugünkü (CSV'li) API'nin eski adresi
    assert temel["GET /bina-sekilleri"][0] == 200 and temel['POST /senaryo {"arizali_cihazlar": ["YOK-01"]}'][0] == 400
    for istemci in (csv_istemci, sql_istemci):
        for onek in ONEKLER:
            assert yanitlar(istemci, onek) == temel, f"{onek} farklı"
