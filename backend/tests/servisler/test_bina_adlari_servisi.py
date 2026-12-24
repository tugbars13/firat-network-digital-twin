"""Bina adları dosyası (ADR-038 ek): adlar veritabanı silinse, Overture yeniden aktarılsa ve kodlar kaysa da kaybolmaz.
Uydurma Overture kampüsü, test veritabanı (Docker kapalıysa atlanır). Son iki test depodaki gerçek dosyanın biçimini denetler."""
import copy
from pathlib import Path

import pytest
from sqlalchemy import delete

from backend.app.alan.bina_adlari import BinaAdlariHatasi, satirlari_dogrula
from backend.app.alan.hatalar import KorunanKampus
from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.alan.osm_kampus import OsmKimligi
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.depo.sql_modelleri import Kampus
from backend.app.servisler.bina_adlari_servisi import _komut_satiri, dosyadan_oku, dosyadan_uygula, dosyaya_yaz
from backend.app.servisler.kampus_servisi import KampusOnbellegi
from backend.app.servisler.osm_aktarim_servisi import overture_kampus_aktar
from backend.app.servisler.topoloji_servisi import TopolojiServisi
from backend.tests.alan import osm_ornek as o
from backend.tests.alan import overture_ornek as ov
from backend.tests.conftest import api_istemcisi

GERCEK = Path(__file__).resolve().parents[3] / "data" / "firat_bina_adlari.csv"
# Yeni bir çizim en kuzeybatıya gelince bütün B kodları bir kayar
YENI_BINA = ov.bina("ov-yeni", ov.poligon(0.0001, 0.0098, 0.0004, 0.0099), "Microsoft ML Buildings", "m-yeni")


def aktar(oturum, binalar=ov.BINALAR, **ek):
    overture_kampus_aktar(oturum, "kurgu", "Kurgu", binalar, ov.YERLER, o.TAM, OsmKimligi("way", 100), "2026-11-18.0", **ek)


def servis(motor, koruma=KampusKorumasi()):
    return TopolojiServisi(KampusOnbellegi(lambda kod: SqlDeposu(motor, kod)), SqlKampusDeposu(motor), koruma=koruma)


def adlar(motor):
    """Overture kimliği → kalıcı olması gereken alanlar ve şekildeki kat. Sistem kodu (B…) bilerek dışarıda: kayabilir."""
    d = SqlDeposu(motor, "kurgu")
    sekil = {f["properties"]["kod"]: f["properties"] for f in d.bina_sekilleri()["features"]}
    return {sekil[b["kod"]]["overture"]: (
        "" if b["kod"][1:].isdigit() else b["kod"], sekil[b["kod"]]["kat"],
        *(b[a] for a in ("ad", "tur", "kat", "kullanici", "kritik", "ag_kapsaminda", "ad_kaynagi"))) for b in d.binalar()}


def kod_of(motor, kimlik):
    return next(f["properties"]["kod"] for f in SqlDeposu(motor, "kurgu").bina_sekilleri()["features"]
                if f["properties"]["overture"] == kimlik)


@pytest.fixture
def adlandirilmis(oturum, motor, tmp_path):
    """Üç elle ad (Düzenle: PATCH) + bir onaylı eşleşme (onay ekranı: POST eslesme), sonra 'disa'."""
    aktar(oturum)
    kd = SqlKampusDeposu(motor)
    kd.kampus_ekle("firat", "Örnek")
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), kd)
    assert c.post("/api/kampusler/firat/binalar", json=dict(kod="VET", ad="Veteriner Fakültesi", tur="Fakülte", kat=3,
                  kullanici=900, kritik=True, enlem=0.005, boylam=0.007)).status_code == 201
    for kimlik, veri in {"ov-dusuk-guven": {"ad": "Morg, A \"blok\"", "tur": "Diğer", "kat": 5},
                         "ov-avlulu": {"ad": "İnşaat mühendisliği", "ag_kapsaminda": True, "kullanici": 40},
                         "ov-google": {"ad": "30.Yıl Cafe"}}.items():
        r = c.patch(f"/api/kampusler/kurgu/binalar/{kod_of(motor, kimlik)}", json=veri)
        assert r.status_code == 200, r.text
    r = c.post("/api/kampusler/kurgu/eslesme", json={"kod": "VET", "karar": "evet", "bina": kod_of(motor, "ov-veteriner")})
    assert r.status_code == 200, r.text
    dosya = tmp_path / "adlar.csv"
    assert dosyaya_yaz(servis(motor), "kurgu", dosya) == 4
    return c, dosya


def test_veritabani_silinip_overture_yeniden_aktarilinca_adlar_geri_gelir(adlandirilmis, oturum, motor):
    """Asıl kanıt: kampüs silinir, yeni bir binalı Overture verisi aktarılır (kodlar kayar), 'uygula' her şeyi geri getirir."""
    c, dosya = adlandirilmis
    once, eski_kod = adlar(motor), kod_of(motor, "ov-dusuk-guven")
    oturum.execute(delete(Kampus).where(Kampus.kod == "kurgu"))
    oturum.commit()
    aktar(oturum, {**ov.BINALAR, "features": [*ov.BINALAR["features"], YENI_BINA]})
    assert kod_of(motor, "ov-dusuk-guven") != eski_kod                       # kod gerçekten kaydı
    assert "Morg, A \"blok\"" not in {b["ad"] for b in SqlDeposu(motor, "kurgu").binalar()}      # adlar gerçekten silindi

    plan = dosyadan_uygula(servis(motor), "kurgu", dosya)
    assert (len(plan.degisiklikler), plan.konumla, plan.bulunamayan) == (4, [], [])
    sonra = adlar(motor)
    assert sonra.pop("ov-yeni")[2] == "Adsız yapı"
    assert sonra == once
    assert SqlDeposu(motor, "kurgu").surum() == 2                             # içe aktarma 1 + tek işlem

    c2 = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))      # onay ekranı da eşleşmeyi tanır
    vet, = c2.get("/api/kampusler/kurgu/eslesme").json()["binalar"]
    assert vet["durum"] == "eslesti" and vet["geri_alinabilir"]
    assert c2.post("/api/kampusler/kurgu/eslesme", json={"kod": "VET", "karar": "geri_al"}).status_code == 200


def test_ikinci_kez_uygulamak_hicbir_sey_yazmaz(adlandirilmis, motor):
    _, dosya = adlandirilmis
    surum = SqlDeposu(motor, "kurgu").surum()
    plan = dosyadan_uygula(servis(motor), "kurgu", dosya)
    assert (plan.degisiklikler, plan.ayni) == ([], 4) and SqlDeposu(motor, "kurgu").surum() == surum


def test_kimlik_degisirse_osm_kimligi_sonra_konum_yoksa_bildirilir(adlandirilmis, oturum, motor, capsys):
    """Overture'ın yeni sürümü: bütün kimlikler değişmiş, bir bina (30.Yıl Cafe) da haritadan kalkmış."""
    _, dosya = adlandirilmis
    yeni = copy.deepcopy([f for f in ov.BINALAR["features"] if f["id"] != "ov-google"])
    for f in yeni:
        f["id"] = "yeni-" + f["id"]
    aktar(oturum, {**ov.BINALAR, "features": yeni}, yeniden=True)
    assert _komut_satiri(["uygula", "--kampus", "kurgu", "--dosya", str(dosya)], servis(motor)) == 1
    cikti = capsys.readouterr()
    assert "30.Yıl Cafe" in cikti.err and "3 bina güncellendi" in cikti.out
    assert cikti.out.count("konumuyla eşlendi") == 2                         # avlulu bina OSM kimliğiyle bulundu
    a = adlar(motor)
    assert a["yeni-ov-avlulu"][2] == "İnşaat mühendisliği" and a["yeni-ov-veteriner"][0] == "VET"


def test_korunan_kampuse_uygulanmaz_ve_bos_kampus_dosyayi_ezmez(adlandirilmis, oturum, motor):
    _, dosya = adlandirilmis
    with pytest.raises(KorunanKampus):
        dosyadan_uygula(servis(motor, KampusKorumasi(frozenset({"kurgu"}))), "kurgu", dosya)
    aktar(oturum, yeniden=True)
    icerik = dosya.read_bytes()
    with pytest.raises(BinaAdlariHatasi):
        dosyaya_yaz(servis(motor), "kurgu", dosya)
    assert dosya.read_bytes() == icerik


@pytest.mark.parametrize("bozuk,mesaj", [
    ({"tur": "Uzay üssü"}, "tür"), ({"ad": " "}, "ad boş"), ({"ad_kaynagi": "varsayılan"}, "ad kaynağı"),
    ({"veri_merkezi": "True"}, "çelişiyor"), ({"kat": None}, "eksik sütun")])
def test_bozuk_satir_reddedilir(bozuk, mesaj):
    satir = dosyadan_oku(GERCEK)[0]
    with pytest.raises(BinaAdlariHatasi, match=mesaj):
        satirlari_dogrula([{**satir, **bozuk}])
    with pytest.raises(BinaAdlariHatasi, match="iki kez"):
        satirlari_dogrula([satir, satir])


def test_depodaki_dosya_gecerli_kaynakli_ve_atifli():
    satirlar = dosyadan_oku(GERCEK)
    satirlari_dogrula(satirlar)
    assert satirlar and all(s["overture_kimlik"] for s in satirlar)
    notlar = GERCEK.read_text(encoding="utf-8").split("overture_kimlik")[0]
    assert "OpenStreetMap contributors" in notlar and "ODbL" in notlar and "Overture" in notlar
