"""Fırat örnek kampüsünün veritabanına aktarımı (REG: Fırat'a özel sayılar).

İlk test veritabanı gerektirmez (eşlemenin kayıpsızlığı). Diğerleri Docker kapalıysa atlanır.
"""
from collections import Counter
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from backend.app.alan.graf import veri_merkezi_bul
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_modelleri import Baglanti, Bina, Cihaz, Kampus, Taslak, TaslakDegisiklik
from backend.app.servisler.aktarim_eslemesi import (BAGLANTI_ESLEMI, BINA_ESLEMI, CIHAZ_ESLEMI,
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


def test_veritabanindan_geri_okunan_satirlar_csv_ile_birebir_ayni(oturum):
    """Kayıpsızlık, veritabanı üzerinden: kaydet → oku (INET, NUMERIC, JSONB dönüşümleriyle) →
    asıl CSV satırları. Dosyaya yazan dışa aktarma komutu 3 Aralık'ta bu ters eşlemeyi kullanacak."""
    aktar(oturum)
    k = oturum.scalars(select(Kampus)).one()
    b = k.ek["csv_basliklari"]

    binalar = [kayittan_satira(x.model_dump(), BINA_ESLEMI, b["topoloji"])
               for x in oturum.scalars(select(Bina).order_by(Bina.id))]
    assert binalar == DEPO.binalar()

    cihazlar = [kayittan_satira(c.model_dump() | {"bina_kod": kod}, CIHAZ_ESLEMI, b["devices"])
                for c, kod in oturum.execute(select(Cihaz, Bina.kod).join(Bina).order_by(Cihaz.id))]
    assert cihazlar == DEPO.cihazlar()

    ka, ha = aliased(Cihaz), aliased(Cihaz)
    baglantilar = [kayittan_satira(l.model_dump() | {"kaynak_kod": s, "hedef_kod": h}, BAGLANTI_ESLEMI, b["links"])
                   for l, s, h in oturum.execute(select(Baglanti, ka.kod, ha.kod)
                                                 .join(ka, Baglanti.kaynak_cihaz_id == ka.id)
                                                 .join(ha, Baglanti.hedef_cihaz_id == ha.id).order_by(Baglanti.id))]
    assert baglantilar == DEPO.baglantilar()

    # GeoJSON: JSONB anahtar sırasını korumaz; içerik (anlamsal) olarak aynı olmalı
    sekiller = [x.sekil for x in oturum.scalars(select(Bina).order_by(Bina.id))]
    assert sekiller == DEPO.bina_sekilleri()["features"]
