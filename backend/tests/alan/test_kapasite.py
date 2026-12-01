"""alan/kapasite.py: teorik oran (20:1), aktif-pasif / aktif-aktif bölüşüm, dağıtım arızası (N-1).

Beklenen değerler ornek_ag.py başındaki el hesabından gelir (Fırat varsayılan ayarları).
"""
import pytest

from backend.app.alan.graf import Ctx
from backend.app.alan.kapasite import capacity_ext
from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR, ctx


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
    # 1 Aralık 2026 (H2, bilinçli değişiklik): D2'ye yalnız X'in yedek hattı bağlı. Önceden tablo yalnız
    # birincil hattı olan dağıtımları listelediği için D2 görünmüyordu; artık aktif-aktif yükü görünür.
    assert d["D2"]["ap_gbps"] == 0                         # aktif-pasif: yedek hat boşta bekler
    assert d["D2"]["aa_gbps"] == 0.08                      # aktif-aktif: X'in hat 2'si D2'den çıkar
    assert d["D1"]["aa_gbps"] + d["D2"]["aa_gbps"] == pytest.approx(k["kampus_toplam_gbps"])


def test_birincil_hatti_olmayan_bina_atlanir():
    """Yeni eklenmiş, henüz kablosu çekilmemiş bina kapasite hesabını çökertmez; tabloya da girmez."""
    yeni_bina = {"kod": "Z", "ap": "0", "kablolu": "15", "cihaz": "72"}
    yeni_switch = {"device_id": "Z-AS01", "device_type": "ACCESS", "building_id": "Z", "role": "access"}
    k = capacity_ext(Ctx(BINALAR + [yeni_bina], CIHAZLAR + [yeni_switch], HATLAR))
    assert [x["bina"] for x in k["binalar"]] == ["X", "Y"]
    assert k["kampus_toplam_gbps"] == capacity_ext(ctx())["kampus_toplam_gbps"]


def test_dagitim_arizasinda_yedeksiz_bina_servis_disi():
    s = [x for x in capacity_ext(ctx())["dagitim_arizasi"] if x["arizali"] == "D1"]
    assert len(s) == 1 and s[0]["kalan"] == "D2"
    assert s[0]["yuk_gbps"] == 0.25 and s[0]["servis_disi_bina"] == ["Y"]
