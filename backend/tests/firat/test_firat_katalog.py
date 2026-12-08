"""Katalog (H3 P7a, ADR-033): GET kullanım sayısı, POST yeni model, hatalar, korunan kampüs. Docker kapalıysa
SQL testleri atlanır. Testler test veritabanındaki Fırat kopyasına yazar (asıl veritabanına değil).

Kanıtlananlar:
- Kullanım sayısı = Fırat'ın cihaz dağılımı (733), CSV = SQL.
- Yeni model bu kampüse ÖZEL eklenir: GET'te görünür (kullanim 0, genel değil); başka kampüs görmez.
- Aynı ad (büyük/küçük harf farkıyla) 409; geçersiz değer 422; her bulguda kural adı, ipucu ve form alanı.
- Kampüsün topolojisi, sürümü ve uyarıları değişmez. Korunan kampüse 403; CSV deposuna 405.
"""
import pytest
from sqlmodel import Session

from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.altyapi.yapilandirma import Ayarlar
from backend.app.api.bagimliliklar import depo_fabrikasi
from backend.app.depo.csv_deposu import CsvKampusDeposu
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI

K = "/api/kampusler/firat"
FIRAT_KULLANIM = {"Çekirdek switch 32×40G": 2, "Dağıtım switch 24×10G + 4×40G": 3, "Erişim switch 48×1G + 4×10G": 109,
                  "Sunucu switch 48×10G + 6×40G": 2, "Kablosuz erişim noktası (çift bant)": 617}
def csv_istemci():
    ayar = Ayarlar(depo_turu="csv")
    return api_istemcisi(depo_fabrikasi(ayar), CsvKampusDeposu(ayar.csv_kampus_kodu, ayar.csv_kampus_adi))


YENI = {"model": "48 port erişim switch'i, 10G uplink", "tur": "ACCESS", "port_sayisi": 48, "port_hizi_gbps": 1,
        "uplink_sayisi": 4, "uplink_hizi_gbps": 10, "birim_fiyat": 60000}


@pytest.fixture
def firat(motor):
    """Her test temiz Fırat kopyasıyla başlar (testler kataloğa yazar)."""
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor, api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    tablolari_bosalt(motor)


def kullanim(c, kampus="firat"):
    return {m["model"]: m["kullanim"] for m in c.get(f"/api/kampusler/{kampus}/katalog/cihazlar").json()}


def test_csv_kullanim_sayisi_firat_dagilimi():
    c = csv_istemci()
    katalog = c.get(f"{K}/katalog/cihazlar").json()
    assert {m["model"]: m["kullanim"] for m in katalog} == FIRAT_KULLANIM
    assert sum(FIRAT_KULLANIM.values()) == 733
    assert all(m["genel"] and m["fiyat_kaynagi"] == "Kasım 2026 tasarım varsayımı" for m in katalog)


def test_csv_deposuna_ekleme_405():
    c = csv_istemci()
    assert c.post(f"{K}/katalog/cihazlar", json=YENI).status_code == 405


def test_sql_kullanim_sayisi_csv_ile_ayni(firat):
    _, c = firat
    csv = csv_istemci().get(f"{K}/katalog/cihazlar").json()
    assert c.get(f"{K}/katalog/cihazlar").json() == csv


def test_yeni_model_eklenir_topoloji_ve_surum_degismez(firat):
    _, c = firat
    once = {u: c.get(f"{K}/{u}").json() for u in ("ozet", "binalar", "cihazlar", "baglantilar?hepsi=true", "uyarilar")}
    surum = next(k for k in c.get("/api/kampusler").json() if k["kod"] == "firat")["surum"]

    r = c.post(f"{K}/katalog/cihazlar", json=YENI)
    assert r.status_code == 201, r.text
    kayit = r.json()["kayit"]
    assert kayit | {"kullanim": 0} == kayit and kayit["genel"] is False
    assert kayit["fiyat_kaynagi"] == "Kasım 2026 tasarım varsayımı" and kayit["birim_fiyat"] == 60000
    assert r.json()["hatalar"] == [] and r.json()["uyarilar"] == []

    assert kullanim(c) == {**FIRAT_KULLANIM, YENI["model"]: 0}            # sonda, kullanım 0
    assert {u: c.get(f"{K}/{u}").json() for u in once} == once            # topoloji, özet, uyarılar aynı
    assert next(k for k in c.get("/api/kampusler").json() if k["kod"] == "firat")["surum"] == surum


def test_yeni_model_kampuse_ozel_baska_kampus_gormez(firat):
    _, c = firat
    assert c.post("/api/kampusler", json={"kod": "baska", "ad": "Başka kampüs (sentetik)"}).status_code == 201
    assert c.post(f"{K}/katalog/cihazlar", json=YENI).status_code == 201
    assert YENI["model"] not in kullanim(c, "baska")
    assert len(kullanim(c, "baska")) == 5                                 # yalnız genel tohum


def test_ayni_ad_409_buyuk_kucuk_harf_farkiyla(firat):
    _, c = firat
    r = c.post(f"{K}/katalog/cihazlar", json={**YENI, "model": "ERİŞİM SWITCH 48×1G + 4×10G"})
    assert r.status_code == 409
    (h,) = r.json()["hatalar"]
    assert (h["kural"], h["alan"], h["kural_adi"]) == ("katalog-model-tekrari", "model", "Aynı adda model var")
    assert h["ipucu"]
    assert len(kullanim(c)) == 5                                           # hiçbir şey eklenmedi


def test_gecersiz_degerler_422_her_biri_alan_ve_ipucuyla(firat):
    _, c = firat
    r = c.post(f"{K}/katalog/cihazlar", json={**YENI, "tur": "ROUTER", "port_hizi_gbps": 0, "birim_fiyat": -5})
    assert r.status_code == 422
    hatalar = {h["kural"]: h for h in r.json()["hatalar"]}
    assert {k: h["alan"] for k, h in hatalar.items()} == {
        "katalog-tur": "tur", "katalog-hiz": "port_hizi_gbps", "katalog-fiyat": "birim_fiyat"}
    assert all(h["ipucu"] and h["kural_adi"] and h["seviye"] == "GECERSIZ" for h in hatalar.values())
    assert len(kullanim(c)) == 5


def test_tip_hatasi_ve_fazla_alan_fastapi_422(firat):
    _, c = firat
    assert c.post(f"{K}/katalog/cihazlar", json={**YENI, "port_sayisi": "çok"}).status_code == 422
    assert c.post(f"{K}/katalog/cihazlar", json={**YENI, "fiyat_kaynagi": "liste"}).status_code == 422


def test_korunan_kampuse_ekleme_403_ve_hicbir_sey_yazilmaz(firat):
    motor, _ = firat
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor),
                      koruma=KampusKorumasi(frozenset({"firat"}), "firat-deneme"))
    r = c.post(f"{K}/katalog/cihazlar", json=YENI)
    assert r.status_code == 403
    assert len(kullanim(c)) == 5
