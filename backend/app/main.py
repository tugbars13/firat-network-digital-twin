"""Kampüs Ağı Dijital İkizi — API (ilk sürüm).

Hazır sentetik veriyi (data/*.csv) tarayıcıya sunar ve "şu cihaz ya da hat
bozulursa ne olur?" sorusunu cevaplar. Etki hesabı alan katmanındaki
(backend/app/alan/graf.py) Ctx.impact ile yapılır; doğrulama betiği
(scripts/topoloji_dogrula.py) de aynı fonksiyonu kullandığı için arayüzde
görülen sonuç doğrulama raporuyla birebir aynıdır.

Veri depo katmanından (CsvDeposu) gelir; H1'de veritabanı deposu (SqlDeposu)
geldiğinde yalnız aşağıdaki DEPO satırı değişecek.

Çalıştırma (depo kök klasöründe):
    uvicorn backend.app.main:app --reload
Belgeler: http://127.0.0.1:8000/docs
"""
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.alan.graf import Ctx
from backend.app.depo.csv_deposu import CsvDeposu

ROOT = Path(__file__).resolve().parents[2]

app = FastAPI(
    title="Kampüs Ağı Dijital İkizi API",
    version="0.1.0",
    description="Fırat Üniversitesi kampüs ağının sentetik dijital ikizi. Bütün veriler sentetiktir.",
)
# Geliştirme sırasında web arayüzü (Vite, 5173 portu) bu API'ye erişebilsin
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])

DEPO = CsvDeposu(ROOT / "data")
BLD, DEVICES, LINKS = DEPO.binalar(), DEPO.cihazlar(), DEPO.baglantilar()
CTX = Ctx(BLD, DEVICES, LINKS)
LINK_IDS = {l["link_id"] for l in LINKS}
BACKBONE = ("BUILDING_UPLINK", "DIST_CORE", "CORE_INTERCONNECT", "SERVER_UPLINK")


def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return x


@app.get("/api/saglik", tags=["Genel"], summary="API çalışıyor mu?")
def saglik():
    return {"durum": "ok", "sentetik_veri": True}


@app.get("/api/ozet", tags=["Genel"], summary="Envanter özeti")
def ozet():
    return {
        "bina": len(BLD),
        "cihaz": len(DEVICES),
        "baglanti": len(LINKS),
        "cihaz_turleri": dict(Counter(d["device_type"] for d in DEVICES)),
        "baglanti_turleri": dict(Counter(l["link_type"] for l in LINKS)),
    }


@app.get("/api/binalar", tags=["Topoloji"], summary="Binalar ve konumları")
def binalar():
    return [
        {
            "kod": b["kod"], "ad": b["ad"], "tur": b["tur"], "kat": _int(b["kat"]),
            "kullanici": _int(b["kullanici"]), "ap": _int(b["ap"]), "switch": _int(b["sw"]),
            "bolge": b["bolge"], "yerleske": b["yerleske"],
            "yedek_hat": b["yedek"] not in ("Yok", "—"),
            "enlem": float(b["enlem"]), "boylam": float(b["boylam"]),
        }
        for b in BLD
    ]


@app.get("/api/cihazlar", tags=["Topoloji"], summary="Cihazlar (bina ve türe göre süzülebilir)")
def cihazlar(bina: str | None = Query(None, description="Bina kodu, örn. MUH"),
             tur: str | None = Query(None, description="CORE, DISTRIBUTION, ACCESS, SERVER_SWITCH, AP")):
    out = DEVICES
    if bina:
        out = [d for d in out if d["building_id"] == bina]
    if tur:
        out = [d for d in out if d["device_type"] == tur]
    return out


@app.get("/api/baglantilar", tags=["Topoloji"], summary="Bağlantılar (varsayılan: yalnızca omurga)")
def baglantilar(hepsi: bool = Query(False, description="true: bina içi bağlantılar dahil 763 bağlantının tamamı")):
    return LINKS if hepsi else [l for l in LINKS if l["link_type"] in BACKBONE]


@app.get("/api/bina-sekilleri", tags=["Topoloji"], summary="Bina taban şekilleri (GeoJSON; 3B görünüm için)")
def bina_sekilleri():
    sekiller = DEPO.bina_sekilleri()
    if sekiller is None:
        raise HTTPException(404, detail="data/bina_sekilleri.geojson henüz üretilmedi (scripts/bina_sekilleri_birlestir.py çalıştırılmalı)")
    return sekiller


class Senaryo(BaseModel):
    arizali_cihazlar: list[str] = Field(default_factory=list, examples=[["TEK-DS01"]])
    kopan_baglantilar: list[str] = Field(default_factory=list, examples=[["L0047"]])


@app.post("/api/senaryo", tags=["Analiz"], summary="Arıza senaryosunun etkisini hesapla")
def senaryo(s: Senaryo):
    bad_d = [x for x in s.arizali_cihazlar if x not in CTX.dev]
    bad_l = [x for x in s.kopan_baglantilar if x not in LINK_IDS]
    if bad_d or bad_l:
        raise HTTPException(400, detail={"bilinmeyen_cihaz": bad_d, "bilinmeyen_baglanti": bad_l})
    imp = CTX.impact(drop_nodes=set(s.arizali_cihazlar), drop_links=set(s.kopan_baglantilar))
    durum = {}
    for b, v in imp["bina"].items():
        if v["ap_n"] and v["ap_ok"] == 0:
            durum[b] = "cevrimdisi"
        elif v["ap_ok"] < v["ap_n"] or v["cihaz_kayip"]:
            durum[b] = "kismi"
        else:
            durum[b] = "ayakta"
    return {
        "cevrimdisi_binalar": imp["cevrimdisi"],
        "kismi_binalar": sorted(b for b, d in durum.items() if d == "kismi"),
        "kaybedilen_ap": imp["ap_kayip"],
        "kaybedilen_uc_cihaz": imp["cihaz_kayip"],
        "bina_durumu": durum,
    }
