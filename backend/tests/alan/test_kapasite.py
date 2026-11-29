"""alan/kapasite.py: teorik oran (20:1), aktif-pasif / aktif-aktif bölüşüm, dağıtım arızası (N-1).

Beklenen değerler ornek_ag.py başındaki el hesabından gelir (Fırat varsayılan ayarları).
"""
import pytest

from backend.app.alan.kapasite import capacity_ext
from backend.tests.alan.ornek_ag import ctx


def satir(k, bina):
    return next(x for x in k["binalar"] if x["bina"] == bina)


def test_veri_merkezi_kapasite_tablosuna_girmez():
    assert [x["bina"] for x in capacity_ext(ctx())["binalar"]] == ["X", "Y"]


def test_teorik_oran_aktif_pasif_ve_aktif_aktif():
    k = capacity_ext(ctx())
    x, y = satir(k, "X"), satir(k, "Y")
    assert (x["uc_port_gbps"], x["oran_aktif_pasif"], x["oran_aktif_aktif"]) == (12, 1.2, 0.6)   # yedekli: iki hat
    assert (y["uc_port_gbps"], y["oran_aktif_pasif"], y["oran_aktif_aktif"]) == (251, 25.1, 25.1)  # yedeksiz: aynı


def test_20_1_asimi_bulunur():
    k = capacity_ext(ctx())
    assert k["ihlal_20_1_aktif_pasif"] == ["Y"]
    assert k["ihlal_20_1_aktif_aktif"] == ["Y"]


def test_aktif_aktif_bolusum_ogrenci_payi():
    x = satir(capacity_ext(ctx()), "X")
    assert x["beklenen_gbps"] == 0.25
    assert (x["aa_hat1_gbps"], x["aa_hat2_gbps"]) == (0.17, 0.08)     # öğrenci kablosuz / personel + kablolu
    assert x["aa_hat1_gbps"] + x["aa_hat2_gbps"] == pytest.approx(x["beklenen_gbps"])


def test_yedeksiz_binada_aktif_aktif_alanlari_bos():
    y = satir(capacity_ext(ctx()), "Y")
    assert y["aa_hat1_gbps"] is None and y["n1_kullanim"] is None


def test_dagitim_yuku_ve_kampus_toplami():
    k = capacity_ext(ctx())
    d = {x["dagitim"]: x for x in k["dagitim"]}
    assert d["D1"]["ap_gbps"] == 1.6                       # aktif-pasif: X ve Y'nin tamamı D1'de
    assert d["D1"]["aa_gbps"] == 1.52                      # aktif-aktif: X'in hat 2'si (0,08) D1'den çıkar
    assert k["kampus_toplam_gbps"] == 1.6
    # Bilinen sınır (davranış bilerek korunuyor, golden master): tablo yalnız birincil hattı bağlanan
    # dağıtımları listeler. D2'ye yalnız yedek hat bağlı olduğu için D2 görünmez; aktif-aktifte D2'ye
    # düşen 0,08 Gbps raporlanmaz. Fırat'ta her dağıtımın birincil binası var; etkilenmez.
    assert "D2" not in d


def test_dagitim_arizasinda_yedeksiz_bina_servis_disi():
    s = [x for x in capacity_ext(ctx())["dagitim_arizasi"] if x["arizali"] == "D1"]
    assert len(s) == 1 and s[0]["kalan"] == "D2"
    assert s[0]["yuk_gbps"] == 0.25 and s[0]["servis_disi_bina"] == ["Y"]
