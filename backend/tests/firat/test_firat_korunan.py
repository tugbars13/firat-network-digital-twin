"""Korunan kampüs (ADR-031, H3 P3c): korunan Fırat'a API'den hiçbir yazma geçmez, okuma ve içe aktarma çalışır.

Neden bu test? 8 Aralık'ta asıl firat kampüsünde arayüzden yanlışlıkla bir kablo silindi. Koruma servis
katmanında olduğu için her yazma ucu (bina, cihaz, bağlantı: ekle / düzenle / sil) aynı 403'ü vermeli;
depo bu kuralı bilmediği için ice --yeniden (örnek kampüsü bilerek yenilemenin yolu) etkilenmemeli.

Testin kendi Fırat kopyası test veritabanındadır; koruma burada AÇIKÇA verilir (api_istemcisi'nin
varsayılanı boş korumadır, böylece diğer Fırat yazma testleri .env'deki KORUNAN_KAMPUSLER'den etkilenmez).
"""
import pytest
from sqlmodel import Session

from backend.app.alan.depo_arayuzu import YazilabilirDepo
from backend.app.alan.fark import Degisiklik
from backend.app.alan.hatalar import KorunanKampus
from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.app.servisler.kampus_servisi import KampusOnbellegi
from backend.app.servisler.topoloji_servisi import TopolojiServisi
from backend.tests.conftest import api_istemcisi, tablolari_bosalt
from backend.tests.firat.conftest import TASLAK_AD, VERI

KORUMA = KampusKorumasi(frozenset({"firat"}), "firat-deneme")
MESAJ = "Bu örnek kampüs salt okunur; denemeler için firat-deneme kullanın."
K = "/api/kampusler/firat"

# Her yazma ucu, geçerli bir gövdeyle (gövde geçersiz olsaydı 403'ten önce 422 dönerdi)
YAZMALAR = [
    ("post", f"{K}/binalar", {"kod": "YNI", "ad": "Yeni bina", "tur": "Destek binası", "kat": 2, "kullanici": 100,
                              "enlem": 38.676, "boylam": 39.201}),
    ("patch", f"{K}/binalar/KUT", {"ad": "Merkezi Kütüphane"}),
    ("patch", f"{K}/binalar/TEK", {"enlem": 38.68, "boylam": 39.2}),          # taşıma (P5a; şekil de kayardı)
    ("delete", f"{K}/binalar/MUH?zincir=true", None),
    ("post", f"{K}/cihazlar", {"bina": "MUH", "tur": "AP", "kat": 5}),
    ("patch", f"{K}/cihazlar/MUH-AS01", {"ad": "Yeni ad"}),
    ("delete", f"{K}/cihazlar/MUH-AP001", None),
    ("post", f"{K}/baglantilar", {"uclar": ["MUH-AS01", "TEK-DS01"]}),
    ("patch", f"{K}/baglantilar/L0048", {"yedek": False}),
    ("delete", f"{K}/baglantilar/L0047", None),
]


@pytest.fixture(scope="module")
def korunan(motor):
    """Test veritabanında firat (korunan) + firat-deneme (boş, korunmayan) ve korumalı API istemcisi."""
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    kd = SqlKampusDeposu(motor)
    kd.kampus_ekle("firat-deneme", "Fırat (deneme kopyası)")
    yield motor, api_istemcisi(lambda kod: SqlDeposu(motor, kod), kd, koruma=KORUMA)
    tablolari_bosalt(motor)


@pytest.mark.parametrize("yontem, adres, govde", YAZMALAR, ids=[f"{y} {a.split('/')[4]}" for y, a, _ in YAZMALAR])
def test_her_yazma_ucu_403(korunan, yontem, adres, govde):
    motor, c = korunan
    r = c.request(yontem.upper(), adres, json=govde)
    assert r.status_code == 403, r.text
    assert r.json()["detail"] == MESAJ
    assert SqlDeposu(motor, "firat").surum() == 1                 # hiçbir şey yazılmadı


def test_tasima_403_sekle_ve_noktaya_dokunmaz(korunan):
    """P5a: korunan kampüste taşıma reddedilir; bina noktası da şekli de (ADR-029) yerinde kalır."""
    motor, c = korunan
    once_sekil = c.get(f"{K}/bina-sekilleri").json()
    once_bina = c.get(f"{K}/binalar/TEK").json()
    assert c.patch(f"{K}/binalar/TEK", json={"enlem": 38.68, "boylam": 39.2}).status_code == 403
    assert c.get(f"{K}/bina-sekilleri").json() == once_sekil
    assert c.get(f"{K}/binalar/TEK").json() == once_bina
    assert SqlDeposu(motor, "firat").surum() == 1


def test_servisin_degisiklik_listesi_yolu_da_403(korunan):
    """API'siz yol (degisiklikleri_isle; H4 taslak onayı da buradan geçecek) de korunur."""
    motor, _ = korunan
    servis = TopolojiServisi(KampusOnbellegi(lambda kod: SqlDeposu(motor, kod)), SqlKampusDeposu(motor), koruma=KORUMA)
    with pytest.raises(KorunanKampus):
        servis.degisiklikleri_isle("firat", [("baglanti", Degisiklik("sil", "L0047", None))])
    assert SqlDeposu(motor, "firat").surum() == 1


def test_okuma_uclari_etkilenmez(korunan):
    _, c = korunan
    for adres in ["ozet", "binalar", "cihazlar", "baglantilar?hepsi=true", "uyarilar", "katalog/cihazlar",
                  "katalog/kablolar", "cihazlar/MUH-AS01", "binalar/MUH", "cihazlar/oneri?bina=MUH&tur=ACCESS",
                  "baglantilar/adaylar?kaynak=MUH-DS01"]:
        assert c.get(f"{K}/{adres}").status_code == 200, adres
    assert c.post(f"{K}/senaryo", json={"arizali_cihazlar": ["MUH-DS01"]}).status_code == 200   # hesaplar, yazmaz


def test_korunmayan_kampuse_yazilir(korunan):
    """Koruma kampüse özeldir: firat-deneme'ye aynı istemciyle yazılır (yeni kampüs ekleme de serbest)."""
    motor, c = korunan
    r = c.post("/api/kampusler/firat-deneme/binalar", json=YAZMALAR[0][2])
    assert r.status_code == 201 and SqlDeposu(motor, "firat-deneme").surum() == 2
    assert c.post("/api/kampusler", json={"kod": "baska", "ad": "Başka kampüs"}).status_code == 201


def test_kampus_listesinde_salt_okunur(korunan):
    _, c = korunan
    k = {x["kod"]: x for x in c.get("/api/kampusler").json()}
    assert k["firat"]["salt_okunur"] is True and k["firat"]["deneme_kampusu"] == "firat-deneme"
    assert k["firat-deneme"]["salt_okunur"] is False and k["firat-deneme"]["deneme_kampusu"] is None


def test_ice_aktarma_korunan_kampusu_yeniler(korunan):
    """ice --yeniden depoya doğrudan yazar, koruma servis katmanında olduğu için etkilenmez (ADR-031)."""
    motor, c = korunan
    assert c.delete(f"{K}/baglantilar/L0047").status_code == 403
    with Session(motor) as s:
        o = ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                      taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD, yeniden=True)
    d = SqlDeposu(motor, "firat")
    assert isinstance(d, YazilabilirDepo) and d.surum() == 1
    assert (len(d.cihazlar()), len(d.baglantilar())) == (733, 763), o
    assert c.delete(f"{K}/baglantilar/L0047").status_code == 403           # yenilendikten sonra da korunur
