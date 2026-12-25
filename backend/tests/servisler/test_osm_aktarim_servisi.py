"""servisler/osm_aktarim_servisi.py: OSM yanıtı → yeni kampüs, tek işlem (ADR-034). Test veritabanında
(Docker kapalıysa atlanır); yanıt uydurmadır (tests/alan/osm_ornek.py), ağa çıkılmaz.

Ne sınanıyor? Kampüs + sınır + binalar + şekiller yazılır; cihaz/kablo yok; API'den okunur (binalar, şekiller, sınır,
uyarılar); tekrar çalıştırma reddedilir, --yeniden baştan yazar; geçersiz kod ya da bozuk yanıtta HİÇBİR şey yazılmaz;
'firat' kodu reddedilir; kat değişince 3B yüksekliği de değişir.
"""
import json

import pytest
from sqlalchemy import func, select

from backend.app.alan.osm_kampus import OsmKimligi
from backend.app.depo.aktarim_eslemesi import AktarimHatasi
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.depo.sql_modelleri import Bina, Kampus
from backend.app.servisler.osm_aktarim_servisi import (KampusZatenVar, _komut_satiri, osm_kampus_aktar,
                                                      overture_kampus_aktar)
from backend.tests.alan import osm_ornek as o
from backend.tests.alan import overture_ornek as ov
from backend.tests.conftest import api_istemcisi

SINIR = OsmKimligi("way", 100)
AD = "Kurgusal Üniversite (OSM'den içe aktarıldı, sentetik ağ)"


def aktar(oturum, kod="kurgu-osm", yanit=o.TAM, **kw):
    return osm_kampus_aktar(oturum, kod, AD, yanit, SINIR, **kw)


def kampus_sayisi(oturum):
    return oturum.scalar(select(func.count()).select_from(Kampus))


def test_kampus_binalar_sinir_yazilir(oturum, motor):
    ozet = aktar(oturum)
    assert (ozet.bina, ozet.varsayilan_katli, ozet.osm_tarihi) == (5, 3, "2026-12-12T20:18:20Z")
    assert ozet.turler == {"Fakülte": 1, "Spor tesisi": 1, "Belirsiz": 1, "Kütüphane": 1, "Diğer": 1}
    depo = SqlDeposu(motor, "kurgu-osm")
    assert [b["kod"] for b in depo.binalar()] == ["B01", "B02", "B03", "B04", "B05"]
    assert depo.cihazlar() == [] and depo.baglantilar() == []
    assert len(depo.bina_sekilleri()["features"]) == 5
    s = depo.sinir()
    assert s["geometry"]["type"] == "Polygon" and "© OpenStreetMap katkıcıları" in s["properties"]["kaynak"]
    k = oturum.scalars(select(Kampus).where(Kampus.kod == "kurgu-osm")).one()
    assert k.sentetik and "OpenStreetMap" in k.aciklama and k.ek["osm"]["sinir"] == "way/100"
    b = oturum.scalars(select(Bina).where(Bina.kod == "B04")).one()
    assert (b.sekil_kaynagi, b.veri_merkezi_mi, b.kullanici, b.ek["osm"]) == ("OpenStreetMap", False, 0, "way/202")


def test_api_den_okunur_yalniz_ag_kurulmadi_uyarilari(oturum, motor):
    aktar(oturum)
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    binalar = c.get("/api/kampusler/kurgu-osm/binalar").json()
    assert binalar[0] == {"kod": "B01", "ad": "Kurgu Mühendislik Fakültesi", "tur": "Fakülte", "kat": 2,
                          "kullanici": 0, "ap": 0, "switch": 0, "bolge": "", "yerleske": "", "yedek_hat": False,
                          "enlem": pytest.approx(0.0085), "boylam": pytest.approx(0.0045),
                          "ag_kapsaminda": False, "ad_kaynagi": "OpenStreetMap", "etiket_seviyesi": 3, "etiket_onceligi": 2, "ag_bolumu": None}
    assert c.get("/api/kampusler/kurgu-osm/bina-sekilleri").status_code == 200
    r = c.get("/api/kampusler/kurgu-osm/sinir")
    assert r.status_code == 200 and r.json()["type"] == "Feature"
    u = c.get("/api/kampusler/kurgu-osm/uyarilar").json()
    # ADR-035: bütün binalar ağ kapsamı DIŞINDA başlar → hiçbir analiz uyarısı yok (eskiden her binada K2 + K5 vardı).
    assert u["sayilar"] == {} and u["ozet"] == {"spof": 0, "yedeksiz_bina": 0, "asiri_abonelik_20_1": 0,
                                                 "cevrimdisi_bina": 0}
    assert c.get("/api/kampusler/kurgu-osm/analiz/kapasite").json()["hesaplanamayan"] == []
    assert c.get("/api/kampusler/kurgu-osm/ozet").json()["bina"] == 5


def test_kapsama_alinan_bina_uyari_alir_kapsam_disina_cihaz_eklenemez(oturum, motor):
    """ADR-035: kapsamı açılan bina (yalnız o) K2/K5 alır; kapsam dışı binaya cihaz 422; cihazlı bina kapsam dışına
    alınamaz (422)."""
    aktar(oturum)
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    r = c.patch("/api/kampusler/kurgu-osm/binalar/B03", json={"ag_kapsaminda": True})
    assert r.status_code == 200 and r.json()["kayit"]["ag_kapsaminda"] is True, r.text
    u = c.get("/api/kampusler/kurgu-osm/uyarilar").json()
    assert u["sayilar"] == {"K2-ap-eksik": 1, "K5-switch-eksik": 1}
    assert {b["oge"] for b in u["uyarilar"]} == {"B03"}

    r = c.post("/api/kampusler/kurgu-osm/cihazlar", json={"tur": "ACCESS", "bina": "B04", "kat": 1})
    assert r.status_code == 422 and r.json()["hatalar"][0]["kural"] == "kapsam-disi-cihaz", r.text
    r = c.post("/api/kampusler/kurgu-osm/cihazlar", json={"tur": "ACCESS", "bina": "B03", "kat": 1})
    assert r.status_code == 201, r.text
    r = c.patch("/api/kampusler/kurgu-osm/binalar/B03", json={"ag_kapsaminda": False})
    assert r.status_code == 422 and r.json()["hatalar"][0]["kural"] == "kapsam-disi-cihaz", r.text


def test_tekrar_reddedilir_yeniden_bastan_yazar(oturum, motor):
    aktar(oturum)
    with pytest.raises(KampusZatenVar):
        aktar(oturum, yanit=o.yanit(o.GUNEY_BATI))
    assert len(SqlDeposu(motor, "kurgu-osm").binalar()) == 5             # eski veri yerinde
    aktar(oturum, yanit=o.yanit(o.GUNEY_BATI), yeniden=True)
    assert [b["kod"] for b in SqlDeposu(motor, "kurgu-osm").binalar()] == ["B01"]
    assert kampus_sayisi(oturum) == 1


@pytest.mark.parametrize("kod, mesaj", [("Fırat OSM", "geçersiz"), ("a", "geçersiz"), ("firat", "asıl örnek kampüs")])
def test_gecersiz_kod_hicbir_sey_yazmaz(oturum, kod, mesaj):
    with pytest.raises(AktarimHatasi, match=mesaj):
        aktar(oturum, kod=kod)
    assert kampus_sayisi(oturum) == 0


def test_bozuk_yanit_hicbir_sey_yazmaz_yeniden_de_eskiyi_korur(oturum, motor):
    aktar(oturum)
    with pytest.raises(AktarimHatasi, match="sınırı way/100 yok"):
        aktar(oturum, yanit=o.yanit(o.GUNEY_BATI, sinir=None), yeniden=True)
    assert len(SqlDeposu(motor, "kurgu-osm").binalar()) == 5


def test_kat_degisince_3b_yuksekligi_de_degisir(oturum, motor):
    """Ağ yöneticisi varsayılan katı (2) gerçek değerle değiştirir: şekil aynı işlemde yükselir (ADR-034)."""
    aktar(oturum)
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    r = c.patch("/api/kampusler/kurgu-osm/binalar/B03", json={"kat": 5, "ad": "Rektörlük", "tur": "Rektörlük",
                                                              "kullanici": 300})
    assert r.status_code == 200, r.text
    f = next(x for x in c.get("/api/kampusler/kurgu-osm/bina-sekilleri").json()["features"]
             if x["properties"]["kod"] == "B03")
    assert f["properties"]["kat"] == 5 and f["properties"]["yukseklik_m"] == 17.5
    assert f["properties"]["parcalar"][0]["yukseklik_m"] == 17.5
    b = next(x for x in c.get("/api/kampusler/kurgu-osm/binalar").json() if x["kod"] == "B03")
    assert (b["ad"], b["tur"], b["kat"], b["kullanici"]) == ("Rektörlük", "Rektörlük", 5, 300)
    assert b["ad_kaynagi"] == "elle"                       # ADR-035: ad elle değişti ("varsayılan" idi)


def test_komut_satiri_dosyadan(oturum, motor, tmp_path, monkeypatch, capsys):
    """--dosya ile ağa çıkmadan; çıktıda özet ve atıf."""
    dosya = tmp_path / "yanit.json"
    dosya.write_text(json.dumps(o.TAM), encoding="utf-8")
    from backend.app.altyapi import veritabani
    monkeypatch.setattr(veritabani, "motor", lambda: motor)
    assert _komut_satiri(["--kampus", "kurgu-osm", "--ad", AD, "--osm-sinir", "way/100", "--dosya", str(dosya)]) == 0
    cikti = capsys.readouterr().out
    assert "5 bina" in cikti and "© OpenStreetMap katkıcıları" in cikti
    assert _komut_satiri(["--kampus", "kurgu-osm", "--ad", AD, "--osm-sinir", "way/100", "--dosya", str(dosya)]) == 1
    assert "zaten var" in capsys.readouterr().err


# --- Overture kaynağı (ADR-035; uydurma örnek: tests/alan/overture_ornek.py) ---------------------------------

def overture_aktar(oturum, kod="kurgu-ov", **kw):
    return overture_kampus_aktar(oturum, kod, "Kurgusal Üniversite (Overture)", ov.BINALAR, ov.YERLER,
                                 o.yanit(), SINIR, "2026-11-18.0", **kw)


def test_overture_kampusu_yazilir(oturum, motor):
    ozet = overture_aktar(oturum)
    assert (ozet.bina, ozet.kucuk_yapi, ozet.elenen_kucuk) == (9, 3, 0)          # eşik 0: hepsi; 3'ü 100 m² altı
    assert ozet.kaynaklar == {"OpenStreetMap": 3, "Microsoft ML Buildings": 5, "Google Open Buildings": 1}
    k = oturum.scalars(select(Kampus).where(Kampus.kod == "kurgu-ov")).one()
    assert k.ek["kaynak"] == "overture" and k.ek["overture"]["surum"] == "2026-11-18.0"
    assert "Overture Maps Foundation" in k.sinir_kaynagi and k.ek["csv_basliklari"]["topoloji"][-2:] == [
        "ag_kapsaminda", "ad_kaynagi"]
    vet = oturum.scalars(select(Bina).where(Bina.kampus_id == k.id, Bina.ad == "Kurgu Üniversitesi Veteriner Fakültesi")).one()
    assert (vet.sekil_kaynagi, vet.ad_kaynagi, vet.ag_kapsaminda) == ("Microsoft ML Buildings", "Meta (Overture yerleri)",
                                                                     False)
    c = api_istemcisi(lambda kod: SqlDeposu(motor, kod), SqlKampusDeposu(motor))
    assert c.get("/api/kampusler/kurgu-ov/uyarilar").json()["sayilar"] == {}
    sekil = next(f for f in c.get("/api/kampusler/kurgu-ov/bina-sekilleri").json()["features"]
                 if f["properties"]["kod"] == vet.kod)["properties"]
    assert sekil["gercek"] is True and "Overture Maps Foundation" in sekil["atif"]


def test_overture_esik_komut_satirindan(oturum, motor, tmp_path, monkeypatch, capsys):
    klasor = tmp_path / "ov"
    klasor.mkdir()
    (klasor / "binalar.geojson").write_text(json.dumps(ov.BINALAR), encoding="utf-8")
    (klasor / "yerler.geojson").write_text(json.dumps(ov.YERLER), encoding="utf-8")
    (klasor / "binalar.geojson.state").write_text(json.dumps({"last_release": "2026-11-18.0"}), encoding="utf-8")
    sinir = tmp_path / "sinir.json"
    sinir.write_text(json.dumps(o.yanit()), encoding="utf-8")
    from backend.app.altyapi import veritabani
    monkeypatch.setattr(veritabani, "motor", lambda: motor)
    arg = ["--kampus", "kurgu-ov", "--ad", AD, "--osm-sinir", "way/100", "--kaynak", "overture", "--dosya", str(klasor),
           "--sinir-dosyasi", str(sinir)]
    assert _komut_satiri(arg + ["--en-kucuk-alan", "100"]) == 0, capsys.readouterr().err
    cikti = capsys.readouterr().out
    assert "8 bina" in cikti and "alınmayan: 1" in cikti and "Overture Maps Foundation" in cikti
    assert _komut_satiri(arg + ["--yeniden"]) == 0
    assert "9 bina" in capsys.readouterr().out


def test_overture_surumsuz_klasor_reddedilir(oturum, tmp_path, capsys):
    (tmp_path / "binalar.geojson").write_text(json.dumps(ov.BINALAR), encoding="utf-8")
    sinir = tmp_path / "sinir.json"
    sinir.write_text(json.dumps(o.yanit()), encoding="utf-8")
    assert _komut_satiri(["--kampus", "kurgu-ov", "--ad", AD, "--osm-sinir", "way/100", "--kaynak", "overture",
                          "--dosya", str(tmp_path), "--sinir-dosyasi", str(sinir)]) == 1
    assert "--overture-surum" in capsys.readouterr().err and kampus_sayisi(oturum) == 0
