"""Fırat örnek kampüsünün veritabanına aktarımı (REG: Fırat'a özel sayılar).

İlk test veritabanı gerektirmez (eşlemenin kayıpsızlığı). Diğerleri Docker kapalıysa atlanır.
"""
from collections import Counter
from pathlib import Path

import pytest
from sqlalchemy import func, select

from backend.app.alan.graf import veri_merkezi_bul
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu
from backend.app.depo.sql_modelleri import Baglanti, Bina, Cihaz, Kampus, Taslak, TaslakDegisiklik
from backend.app.depo.aktarim_eslemesi import (BAGLANTI_ESLEMI, BINA_ESLEMI, CIHAZ_ESLEMI,
                                               kayittan_satira, satirdan_kayda)
from backend.app.servisler.aktarim_servisi import KampusZatenVar, ice_aktar

KOK = Path(__file__).resolve().parents[3]
VERI = KOK / "data"
SENARYO_B = VERI / "senaryo_b"
DEPO = CsvDeposu(VERI)


def aktar(oturum, **k):
    return ice_aktar(oturum, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                     taslak_klasoru=SENARYO_B, taslak_ad="Senaryo B: CS02 Kütüphane'de (karşılaştırma)", **k)


@pytest.mark.parametrize("satirlar, eslem, dosya", [
    (DEPO.binalar(), BINA_ESLEMI, "topoloji.csv"),
    (DEPO.cihazlar(), CIHAZ_ESLEMI, "devices.csv"),
    (DEPO.baglantilar(), BAGLANTI_ESLEMI, "links.csv"),
])
def test_esleme_fırat_satirlarinin_hepsinde_kayipsiz(satirlar, eslem, dosya):
    basliklar = list(satirlar[0])
    for i, s in enumerate(satirlar, 2):
        assert kayittan_satira(satirdan_kayda(s, eslem, dosya, i), eslem, basliklar) == s, f"{dosya} satır {i}"


def test_sayilar_ve_tur_dagilimi(oturum):
    o = aktar(oturum)
    assert (o.bina, o.cihaz, o.baglanti, o.bina_sekli) == (20, 733, 763, 20)
    turler = Counter(oturum.scalars(select(Cihaz.tur)).all())
    assert [turler[t] for t in ("CORE", "DISTRIBUTION", "ACCESS", "SERVER_SWITCH", "AP")] == [2, 3, 109, 2, 617]
    # Her cihazın katalog modeli, her bağlantının kablo türü var (maliyet için)
    assert oturum.scalar(select(func.count()).where(Cihaz.katalog_id.is_(None))) == 0
    assert oturum.scalar(select(func.count()).where(Baglanti.kablo_turu_id.is_(None))) == 0


def test_tekrar_calistirinca_sayilar_ayni(oturum):
    aktar(oturum)
    with pytest.raises(KampusZatenVar):
        aktar(oturum)
    o = aktar(oturum, yeniden=True)
    assert (o.bina, o.cihaz, o.baglanti) == (20, 733, 763)
    assert oturum.scalar(select(func.count()).select_from(Kampus)) == 1
    assert oturum.scalar(select(func.count()).select_from(Cihaz)) == 733


def test_veri_merkezi_tek_ve_kuralla_ayni(oturum):
    aktar(oturum)
    isaretli = oturum.scalars(select(Bina.kod).where(Bina.veri_merkezi_mi)).all()
    assert isaretli == [veri_merkezi_bul(DEPO.cihazlar())] == ["BIDB"]


def test_kritik_binalar(oturum):
    aktar(oturum)
    assert sorted(oturum.scalars(select(Bina.kod).where(Bina.kritik)).all()) == ["BIDB", "KUT", "REK", "TIP"]


def test_senaryo_b_taslagi_yalniz_cs02_ve_ilgili_hatlar(oturum):
    """T23 ile aynı sözleşme: yalnız CS02'nin binası (ve bölgesi) ile ona dokunan hatların
    uzunluk, dayanak ve SRLG'si değişir; ekleme/silme yok."""
    aktar(oturum)
    t = oturum.scalars(select(Taslak)).one()
    assert t.salt_okunur and t.durum == "acik" and t.temel_surum == 1
    d = oturum.scalars(select(TaslakDegisiklik).order_by(TaslakDegisiklik.sira)).all()
    assert [(x.islem, x.varlik, x.kod) for x in d] == [("guncelle", "cihaz", "BIDB-CS02")] + [
        ("guncelle", "baglanti", k) for k in ("L0001", "L0003", "L0005", "L0007", "L0009", "L0011")]
    assert d[0].veri == {"building_id": "KUT", "region": "Orta"}
    assert all(set(x.veri) == {"fiber_length_m", "length_basis", "srlg"} for x in d[1:])


def test_veritabanindan_geri_okunan_satirlar_csv_ile_birebir_ayni(oturum, motor):
    """Kayıpsızlık, veritabanı üzerinden: kaydet → SqlDeposu ile oku (INET, NUMERIC, JSONB
    dönüşümleri ve kayittan_satira ile) → asıl CSV satırları. Sorgular 3 Aralık'ta bu testten
    depo/sql_deposu.py'ye taşındı; dosya düzeyindeki kanıtlar test_firat_kanitlar.py'de."""
    aktar(oturum)
    sql = SqlDeposu(motor, "firat")
    assert sql.binalar() == DEPO.binalar()
    assert sql.cihazlar() == DEPO.cihazlar()
    assert sql.baglantilar() == DEPO.baglantilar()
    # GeoJSON: JSONB anahtar sırasını korumaz; içerik (anlamsal) olarak aynı olmalı
    assert sql.bina_sekilleri() == DEPO.bina_sekilleri()


def test_hesaplanan_bina_sutunlari_saklanmaz_bidb_elle_degerleri(oturum):
    """H2-K3 (ADR-019): 12 hesaplanan sütun veritabanına yazılmaz (ek ve deger_turu boş); yalnız BIDB'nin
    elle belirlenen değerleri (deger_turu 'manuel: ap, kablolu, sw') elle_degerler'de saklanır.
    Okumada hesaplanıp CSV ile bayt bayt aynı çıktığı test_firat_kanitlar.py'de (Kanıt 1) sınanır."""
    aktar(oturum)
    binalar = oturum.scalars(select(Bina).order_by(Bina.id)).all()
    assert all(b.ek is None and b.deger_turu is None for b in binalar)
    assert {b.kod: b.elle_degerler for b in binalar if b.elle_degerler} == {"BIDB": {"ap": 6, "kablolu": 60, "sw": 2}}
