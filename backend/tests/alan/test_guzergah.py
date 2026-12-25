"""alan/guzergah.py ve OrtakGuzergah kuralı (ADR-040): uydurma yol ağı, elle hesaplanabilen güzergâhlar.

ornek_ag.tam_kampus binaları: DC (39.000, 38.000) · B1 (38.998, 38.002) · B2 (39.002, 38.002) · X (38.999, 38.004) · Y (39.003, 38.004)
"""
import pytest

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.bina_degisiklikleri import k9_degisiklikleri
from backend.app.alan.cihaz_tasima import K9_DAYANAGI, tasima_degisiklikleri
from backend.app.alan.geo import mesafe, nokta_mesafesi_m
from backend.app.alan.guzergah import (BINA_ICI_PAY_M, GUZERGAH_DAYANAGI, GUZERGAH_YOK_DAYANAGI, guzergah_degisiklikleri,
                                       guzergah_disi_m, guzergahli_uzunluk, hat_guzergahi, kampus_disi_m, metne, noktalar, ortak_yol_m, yol_agi, yol_uzunlugu_m)
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kurallar import OrtakGuzergah, Seviye
from backend.tests.alan.ornek_ag import tam_kampus


def yol(*noktalar_, sinif="yol"):
    return {"type": "Feature", "properties": {"sinif": sinif},
            "geometry": {"type": "LineString", "coordinates": [list(p) for p in noktalar_]}}


def zemin(*yollar):
    return {"type": "FeatureCollection", "features": list(yollar)}


def bina(kod, boylam, enlem):
    return {"kod": kod, "boylam": str(boylam), "enlem": str(enlem)}


# L biçimli yol: (0,0) → (0.002,0) → (0.002,0.002); ekvatorda 0.001° ≈ 111,2 m
L_YOL = yol((0.0, 0.0), (0.002, 0.0), (0.002, 0.002))
A, B = bina("A", 0.0005, 0.0003), bina("B", 0.0023, 0.0015)


def test_en_yakin_yola_dik_iner_ve_yolu_izler():
    g = yol_agi(zemin(L_YOL), [A, B])
    assert g.giris == {"A": (0.0005, 0.0), "B": (0.002, 0.0015)}           # köşeye değil, yolun ortasına
    assert g.guzergah("A", "B") == [(0.0005, 0.0003), (0.0005, 0.0), (0.002, 0.0), (0.002, 0.0015), (0.0023, 0.0015)]


def test_uzunluk_guzergah_arti_iki_uc_payi_ve_yontem():
    s = hat_guzergahi(yol_agi(zemin(L_YOL), [A, B]), A, B, 1.3)
    birim = nokta_mesafesi_m((0, 0), (0.001, 0))
    assert int(s["fiber_length_m"]) == round(birim * (0.3 + 1.5 + 1.5 + 0.3)) + 2 * BINA_ICI_PAY_M
    assert s["length_basis"] == GUZERGAH_DAYANAGI and noktalar(s["route"])[0] == (0.0005, 0.0003)


@pytest.mark.parametrize("z", [None, zemin(), zemin(yol((0.0, 0.0), (0.002, 0.0), sinif="su")),
                               zemin(yol((1.0, 1.0), (1.001, 1.0)))],
                         ids=["zemin yok", "boş", "yol değil", "yol çok uzakta"])
def test_guzergah_yoksa_k9_ve_isaret(z):
    s = hat_guzergahi(yol_agi(z, [A, B]), A, B, 1.3)
    assert s == {"fiber_length_m": str(mesafe(A, B, 1.3)), "length_basis": GUZERGAH_YOK_DAYANAGI, "route": ""}
    assert s["length_basis"].startswith("K9")                              # doğrulayıcı T14/T20 K9 hattı sayar


def test_kopuk_kucuk_yola_baglanmaz():
    kopuk = yol((0.0004, 0.0003), (0.0006, 0.0003))                        # A'nın dibinde ama ağdan kopuk
    assert yol_agi(zemin(L_YOL, kopuk), [A, B]).giris["A"] == (0.0005, 0.0)


def test_ayni_parcaya_inen_iki_bina_ve_ayni_nokta():
    C = bina("C", 0.0015, 0.0002)
    g = yol_agi(zemin(L_YOL), [A, C, bina("A2", 0.0005, -0.0001)])
    assert g.guzergah("A", "C")[1:-1] == [(0.0005, 0.0), (0.0015, 0.0)]
    assert g.guzergah("A", "A2") == [(0.0005, 0.0003), (0.0005, 0.0), (0.0005, -0.0001)]


def test_metin_gidis_donus():
    p = [(39.123456, 38.6), (39.2, 38.654321)]
    assert noktalar(metne(p)) == p and noktalar("") == noktalar(None) == []


def test_ortak_yol_girisi_saymaz_yone_bakmaz():
    b = {"route": metne([(0.001, 5), (0.001, 0), (0, 0), (0, 1)])}
    assert ortak_yol_m({"route": metne([(0, 1), (0, 0), (0.001, 0)])}, b) == 0      # ortak parça a'da giriş: sayılmaz
    a = {"route": metne([(0, 1), (0, 0), (0.001, 0), (0.002, 0), (0.002, 1)])}
    assert ortak_yol_m(a, b) == round(nokta_mesafesi_m((0, 0), (0.001, 0)))
    assert ortak_yol_m(a, {}) == 0


# --- model üzerinde: X'in birincil hattı D1'e (B1), yedeği D2'ye (B2) -------------------------------

X_ALT = (38.999, 38.003)        # X'ten çıkan ortak yolun sonu
ORTAK = zemin(yol((38.999, 38.0039), X_ALT), yol(X_ALT, (38.998, 38.0021)), yol(X_ALT, (39.002, 38.0021)),
              yol((38.998, 38.0021), (39.0, 38.0001), (39.002, 38.0021)), yol((39.002, 38.0021), (39.003, 38.0039)))
AYRI = zemin(yol((38.998, 38.0021), (38.9989, 38.004), (39.002, 38.0021)),
             yol((38.998, 38.0021), (39.0, 38.0001), (39.002, 38.0021)), yol((39.002, 38.0021), (39.003, 38.0039)))


def model(z):
    m = AgModeli(*tam_kampus(), KampusAyarlari())
    return m.uygula(guzergah_degisiklikleri(m, z, 1.3))


def test_yalniz_binalar_arasi_hatlar_ve_tekrari_bos():
    m = model(ORTAK)
    guzergahli = {l["link_id"] for l in m.baglantilar if l.get("route")}
    assert guzergahli == {"L2", "L3", "L4", "L5", "L6", "L7", "L11"}
    assert guzergah_degisiklikleri(m, ORTAK, 1.3) == []
    assert next(b for b in m.binalar if b["kod"] == "X")["birincil_m"] == m.bul("baglanti", "L6")["fiber_length_m"]


def test_kural_ortak_yolu_uyarir_ayri_yolu_uyarmaz():
    bulgular = {b.oge: b for b in OrtakGuzergah().denetle(model(ORTAK), model(ORTAK), [])}
    x = bulgular["X"]
    ortak = round(nokta_mesafesi_m((38.999, 38.0039), X_ALT))
    assert x.seviye is Seviye.UYARI and f"{ortak} m" in x.mesaj and "L6" in x.mesaj and "L7" in x.mesaj
    assert {"D1", "D2"} <= bulgular.keys()                                 # iki çekirdek hattı aynı yoldan
    assert "Y" not in bulgular                                             # yedeksiz bina bu kuralın işi değil
    assert "X" not in {b.oge for b in OrtakGuzergah().denetle(model(AYRI), model(AYRI), [])}


def test_guzergahsiz_kampuste_bulgu_yok():
    m = AgModeli(*tam_kampus(), KampusAyarlari())
    assert OrtakGuzergah().denetle(m, m, []) == []


def test_bina_ve_cihaz_tasininca_eski_guzergah_kalmaz():
    m = model(ORTAK)
    yeni = {**m.bul("bina", "X"), "enlem": "38.005"}
    d = {x.kod: x.veri for _, x in k9_degisiklikleri(m, "X", yeni, 1.3)}
    assert set(d) == {"L6", "L7"}
    assert all(v["route"] == "" and v["length_basis"] == K9_DAYANAGI for v in d.values())
    t = m.uygula(tasima_degisiklikleri(m, "D2", "Y", 1.3))
    assert t.bul("baglanti", "L7")["route"] == "" and t.bul("baglanti", "L7")["length_basis"] == K9_DAYANAGI
    assert t.bul("baglanti", "L6")["route"]                                # dokunulmayan hat aynı
    assert all("route" not in x.veri for _, x in k9_degisiklikleri(AgModeli(*tam_kampus(), KampusAyarlari()), "X", yeni, 1.3))


def test_yol_uzunlugu():
    assert yol_uzunlugu_m([(0, 0), (0.001, 0), (0, 0)]) == pytest.approx(2 * nokta_mesafesi_m((0, 0), (0.001, 0)))


# --- kampüs dışı cezası: doğrudan yol sınırın dışından, dolambaç içeriden ------------------------------

# Sınır: x 0–0.004, y 0–0.004 kare; dış yol y = -0.0005 (kısa), iç yol y = 0.003 (uzun)
SINIR = [([(0.0, 0.0), (0.004, 0.0), (0.004, 0.004), (0.0, 0.004)], [])]
DIS_YOL = yol((0.001, 0.0005), (0.001, -0.0005), (0.003, -0.0005), (0.003, 0.0005))
IC_YOL = yol((0.001, 0.0005), (0.001, 0.003), (0.003, 0.003), (0.003, 0.0005))
S1, S2 = bina("S1", 0.0011, 0.0005), bina("S2", 0.0029, 0.0005)


def test_kampus_ici_yol_uzun_olsa_da_yeglenir():
    z = zemin(DIS_YOL, IC_YOL)
    disaridan = hat_guzergahi(yol_agi(z, [S1, S2]), S1, S2, 1.3)                  # sınır bilinmiyor: en kısa yol
    iceriden = hat_guzergahi(yol_agi(z, [S1, S2], SINIR), S1, S2, 1.3)
    assert (0.001, -0.0005) in noktalar(disaridan["route"])
    assert (0.001, 0.003) in noktalar(iceriden["route"]) and iceriden["length_basis"] == GUZERGAH_DAYANAGI
    assert int(iceriden["fiber_length_m"]) > int(disaridan["fiber_length_m"])
    assert int(iceriden["fiber_length_m"]) == guzergahli_uzunluk(noktalar(iceriden["route"]))      # ceza uzunluğa girmez


def test_dis_yol_zorunluysa_kullanilir_ve_metresi_yazilir():
    s = hat_guzergahi(yol_agi(zemin(DIS_YOL), [S1, S2], SINIR), S1, S2, 1.3)
    dis = round(nokta_mesafesi_m((0, 0), (0.003, 0)))                             # 0.0005 + 0.002 + 0.0005
    assert s["length_basis"] == f"{GUZERGAH_DAYANAGI}; {dis} m kampüs dışında"
    assert guzergah_disi_m(noktalar(s["route"]), SINIR) == dis


def test_kampus_disi_uzunluk_sinirdan_kesilir():
    a, b = (0.002, 0.002), (0.002, -0.006)                                        # 0.002 içeride, 0.006 dışarıda
    assert kampus_disi_m(a, b, SINIR) == pytest.approx(0.75 * nokta_mesafesi_m(a, b))
    assert kampus_disi_m((0.001, 0.001), (0.003, 0.003), SINIR) == 0
    assert kampus_disi_m((-0.002, 0.002), (0.006, 0.002), SINIR) == pytest.approx(nokta_mesafesi_m((0, 0.002), (0.004, 0.002)))
    assert kampus_disi_m(a, b, []) == 0


def test_bina_disaridaki_yakin_yola_degil_icerideki_yola_iner():
    kenarda = bina("K", 0.002, 0.0001)                                            # dış yola 67 m, iç yola 100 m
    z = zemin(DIS_YOL, yol((0.001, 0.0005), (0.001, 0.001), (0.003, 0.001), (0.003, 0.0005)))
    assert yol_agi(z, [kenarda]).giris["K"] == (0.002, -0.0005)
    assert yol_agi(z, [kenarda], SINIR).giris["K"] == (0.002, 0.001)
