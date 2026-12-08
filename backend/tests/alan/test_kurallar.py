"""alan/kurallar.py: her kural için bir "bozuk" ve bir "sağlam" örnek; yeni bulgu farkı.

Kurallar küçük sentetik ağda (ornek_ag.py) sınanır; Fırat verisi gerekmez.
"""
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.fark import Degisiklik
from backend.app.alan.kurallar import (VARSAYILAN_KURALLAR, Bulgu, IzoleCihazYok, KendineBaglantiYok, Seviye,
                                       denetle, yeni_bulgular)
from backend.tests.alan.ornek_ag import BINALAR, CIHAZLAR, HATLAR

SAGLAM = AgModeli(BINALAR, CIHAZLAR, HATLAR)


def ekle(varlik, kod, veri):
    return [(varlik, Degisiklik("ekle", kod, veri))]


def kablo(kod, a, b):
    return {"link_id": kod, "source_device": a, "target_device": b, "link_type": "ACCESS_RING",
            "primary_or_backup": "PRIMARY", "srlg": ""}


def cihaz(kod, bina="Y"):
    return {"device_id": kod, "device_type": "ACCESS", "building_id": bina, "role": "access"}


# --- T4 kendine bağlantı ---------------------------------------------------------------------

def test_t4_saglam_agda_bulgu_yok():
    assert KendineBaglantiYok().denetle(SAGLAM, SAGLAM, []) == []


def test_t4_kendine_baglanti_gecersiz():
    liste = ekle("baglanti", "L99", kablo("L99", "Y-AS01", "Y-AS01"))
    b = KendineBaglantiYok().denetle(SAGLAM, SAGLAM.uygula(liste), liste)
    assert [(x.oge, x.seviye) for x in b] == [("L99", Seviye.GECERSIZ)]
    assert b[0].seviye.hata_mi


# --- T6 izole cihaz --------------------------------------------------------------------------

def test_t6_saglam_agda_bulgu_yok():
    assert IzoleCihazYok().denetle(SAGLAM, SAGLAM, []) == []


def test_t6_kablosuz_yeni_cihaz_uyari():
    liste = ekle("cihaz", "Y-AS02", cihaz("Y-AS02"))
    b = IzoleCihazYok().denetle(SAGLAM, SAGLAM.uygula(liste), liste)
    assert [(x.oge, x.seviye) for x in b] == [("Y-AS02", Seviye.UYARI)]
    assert not b[0].seviye.hata_mi


def test_t6_kablosu_silinen_ap_izole_kalir():
    liste = [("baglanti", Degisiklik("sil", "L12", None))]          # Y-AP1 — Y-AS01
    assert [x.oge for x in IzoleCihazYok().denetle(SAGLAM, SAGLAM.uygula(liste), liste)] == ["Y-AP1"]


# --- çalıştırma: yalnız yeni bulgular (H2-K9) -----------------------------------------------------

def test_once_var_olan_uyari_tekrar_edilmez():
    """Önce Z1 izole; Z2 eklenince yalnız Z2 bildirilir (Fırat'taki eski SPOF'lar gibi).
    Kurallar açıkça verilir: bu küçük analiz ağında cihazların IP'si ve B1/B2 bina satırları yok
    (yalnız grafik/kapasite için kurulmuş); T8 ve bina kuralları tests/alan/test_kurallar_bina.py'de
    "tam" kampüsle sınanır. (2 Aralık'a kadar burada VARSAYILAN_KURALLAR kullanılıyordu.)"""
    kurallar = (KendineBaglantiYok(), IzoleCihazYok())
    once = SAGLAM.uygula(ekle("cihaz", "Z1", cihaz("Z1")))
    liste = ekle("cihaz", "Z2", cihaz("Z2"))
    sonra = once.uygula(liste)
    assert [b.oge for b in denetle(kurallar, once, sonra, liste)] == ["Z1", "Z2"]
    assert [b.oge for b in yeni_bulgular(kurallar, once, sonra, liste)] == ["Z2"]


def test_sorun_giderilirse_yeni_bulgu_yok():
    once = SAGLAM.uygula(ekle("cihaz", "Z1", cihaz("Z1")))
    liste = ekle("baglanti", "L50", kablo("L50", "Z1", "Y-AS01"))
    assert yeni_bulgular(VARSAYILAN_KURALLAR, once, once.uygula(liste), liste) == []


# --- bulgu kimliği: (kural, öğe); mesaj karşılaştırılmaz ------------------------------------------

class OranKurali:
    """Teste özel 20:1 kuralı (gerçeği Parça 4'te): mesajında oran SAYISI geçer, öğesi bina kodudur."""
    kod = "test-20-1"
    kural_adi = "Test 20:1"
    seviye = Seviye.UYARI

    def denetle(self, once, sonra, degisiklikler):
        from backend.app.alan.kapasite import capacity_ext
        return [Bulgu(self.kod, self.seviye, f"{x['bina']}: {x['oran_aktif_pasif']}:1 (eşik 20:1)", x["bina"])
                for x in capacity_ext(sonra.ctx)["binalar"] if x["oran_aktif_pasif"] > 20]

    def ipucu(self, model):
        return "test ipucu"


def y_kablolu(model, kablolu):
    """Y: 1 AP + kablolu uç = uç port Gbps; bina hattı 10 Gbps → oran = (1 + kablolu) / 10."""
    liste = [("bina", Degisiklik("guncelle", "Y", {"kablolu": str(kablolu)}))]
    return model.uygula(liste), liste


def test_mesajdaki_sayi_degisse_de_ayni_bulgu_yeni_uyari_donmez():
    """20:1'i aşan Y'de oran 21:1'den 22:1'e çıkıyor: mesaj değişir, kimlik (kural, 'Y') aynı → yeni değil."""
    once, _ = y_kablolu(SAGLAM, 209)                  # (1 + 209) / 10 = 21,0
    sonra, liste = y_kablolu(once, 219)               # (1 + 219) / 10 = 22,0
    k = (OranKurali(),)
    assert [b.mesaj for b in denetle(k, once, once, [])] == ["Y: 21.0:1 (eşik 20:1)"]
    assert [b.mesaj for b in denetle(k, once, sonra, liste)] == ["Y: 22.0:1 (eşik 20:1)"]
    assert yeni_bulgular(k, once, sonra, liste) == []


def test_esigi_yeni_asan_bina_yeni_uyaridir():
    """Karşı örnek: oran 19:1'den 21:1'e çıkınca Y ilk kez eşiği aşar → yeni uyarı döner."""
    once, _ = y_kablolu(SAGLAM, 189)                  # 19,0:1 — eşiğin altında
    sonra, liste = y_kablolu(once, 209)               # 21,0:1
    assert [(b.oge, b.mesaj) for b in yeni_bulgular((OranKurali(),), once, sonra, liste)] == \
        [("Y", "Y: 21.0:1 (eşik 20:1)")]
