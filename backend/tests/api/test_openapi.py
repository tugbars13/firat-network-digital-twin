"""/docs (OpenAPI) jüriye gösterilir: her uç noktada Türkçe özet + açıklama, kampüs uçlarında 404 ve 503,
yazma uçlarında 403/405/409/422 belgeli; etiketler tanımlı ve bölünmemiş (H2 kapanışı, 2 Aralık).

Neden test? Belge, yeni bir uç eklenince kolayca eksik kalır; eski adreslerin etiketi bir hata yüzünden harf
harf bölünüyordu (tags = "Eski..." metni, liste değil) ve hiçbir test yakalamamıştı. Yalnız belge sınanır."""
from backend.app.main import uygulama_olustur

OPENAPI = uygulama_olustur().openapi()
UCLAR = [(y.upper(), yol, d) for yol, yy in OPENAPI["paths"].items() for y, d in yy.items()]


def test_her_ucta_ozet_ve_aciklama():
    eksik = [(y, yol) for y, yol, d in UCLAR if not d.get("summary") or not d.get("description")]
    assert eksik == []


def test_etiketler_tanimli_ve_bolunmemis():
    tanimli = {t["name"] for t in OPENAPI["tags"]}
    for y, yol, d in UCLAR:
        assert d["tags"] and set(d["tags"]) <= tanimli, (y, yol, d["tags"])


def test_kampus_uclarinda_404_ve_503():
    for y, yol, d in UCLAR:
        if yol.startswith("/api/kampusler/{kod}"):
            assert {"404", "503"} <= set(d["responses"]), (y, yol)


def test_yazma_uclarinda_hata_kodlari():
    for y, yol, d in UCLAR:
        if y in ("POST", "PATCH", "DELETE") and yol.startswith("/api/kampusler") and not yol.endswith("/senaryo"):
            assert {"405", "422"} <= set(d["responses"]), (y, yol)
            if yol.startswith("/api/kampusler/{kod}"):                # korunan kampüs (ADR-031)
                assert "403" in d["responses"], (y, yol)
            if y != "DELETE" or "baglantilar" not in yol:          # kablo silmede çakışma yok
                assert "409" in d["responses"], (y, yol)
