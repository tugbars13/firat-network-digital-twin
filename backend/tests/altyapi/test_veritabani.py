"""Veritabanı şeması: tablolar, yabancı anahtar, benzersizlik ve CHECK kuralları.

Docker kapalıysa hepsi atlanır (conftest.py). Docker açıkken gerçek PostgreSQL 18'e
karşı koşar. Her testte "bozuk" bir kayıt denenir ve veritabanının onu reddettiği,
"sağlam" kaydı ise kabul ettiği gösterilir.
"""
import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from backend.app.altyapi.yapilandirma import Ayarlar
from backend.app.depo.sql_modelleri import Baglanti, Bina, Cihaz, Kampus, Taslak, TaslakDegisiklik
from backend.tests.conftest import TABLOLAR, alembic_ayari


# --- küçük yardımcılar: geçerli en küçük kayıtlar ---------------------------------

def kampus(s: Session, kod: str = "test") -> Kampus:
    k = Kampus(kod=kod, ad=f"Test kampüsü {kod} (sentetik)")
    s.add(k)
    s.flush()                 # id'yi almak için veritabanına gönder (commit etmeden)
    return k


def bina(s: Session, k: Kampus, kod: str = "AAA", **alanlar) -> Bina:
    varsayilan = dict(ad=f"Bina {kod}", tur="Fakülte", kat=2, kullanici=100, enlem=38.67, boylam=39.20)
    b = Bina(kampus_id=k.id, kod=kod, **(varsayilan | alanlar))
    s.add(b)
    s.flush()
    return b


def cihaz(s: Session, b: Bina, kod: str, ip: str | None) -> Cihaz:
    c = Cihaz(kampus_id=b.kampus_id, bina_id=b.id, kod=kod, ad=kod, tur="ACCESS", yonetim_ip=ip)
    s.add(c)
    s.flush()
    return c


def baglanti(s: Session, kampus_id: int, kaynak_id: int, hedef_id: int, kod: str = "L1") -> Baglanti:
    l = Baglanti(kampus_id=kampus_id, kod=kod, kaynak_cihaz_id=kaynak_id, hedef_cihaz_id=hedef_id,
                 tur="ACCESS_RING", hiz_gbps=10, birincil_yedek="PRIMARY")
    s.add(l)
    s.flush()
    return l


# --- şema ----------------------------------------------------------------------------

def test_sekiz_tablo_olusur(motor):
    assert set(TABLOLAR) <= set(inspect(motor).get_table_names())


def test_downgrade_tablolari_siler_upgrade_geri_kurar(motor, test_url):
    ayar = alembic_ayari(test_url)
    command.downgrade(ayar, "base")
    assert not set(TABLOLAR) & set(inspect(motor).get_table_names())
    command.upgrade(ayar, "head")
    assert set(TABLOLAR) <= set(inspect(motor).get_table_names())


def test_sentetik_ve_zaman_varsayilanlari_veritabanindan_gelir(oturum):
    k = kampus(oturum)
    oturum.refresh(k)
    assert k.sentetik is True and k.surum == 1 and k.olusturma is not None


# --- yabancı anahtar -------------------------------------------------------------------

def test_var_olmayan_cihaza_baglanti_reddedilir(oturum):
    b = bina(oturum, kampus(oturum))
    c = cihaz(oturum, b, "AAA-AS01", "10.0.0.1")
    with pytest.raises(IntegrityError, match="foreign key"):
        baglanti(oturum, b.kampus_id, c.id, 999_999)


def test_iki_var_olan_cihaz_arasinda_baglanti_kabul_edilir(oturum):
    b = bina(oturum, kampus(oturum))
    c1 = cihaz(oturum, b, "AAA-AS01", "10.0.0.1")
    c2 = cihaz(oturum, b, "AAA-AS02", "10.0.0.2")
    assert baglanti(oturum, b.kampus_id, c1.id, c2.id).id is not None


# --- benzersizlik ------------------------------------------------------------------------

def test_ayni_kampuste_ayni_bina_kodu_iki_kez_eklenemez(oturum):
    k = kampus(oturum)
    bina(oturum, k, "MUH")
    with pytest.raises(IntegrityError, match="uq_bina_kampus_kod"):
        bina(oturum, k, "MUH")


def test_farkli_kampuste_ayni_bina_kodu_eklenebilir(oturum):
    bina(oturum, kampus(oturum, "a"), "MUH")
    bina(oturum, kampus(oturum, "b"), "MUH")
    assert len(oturum.exec(select(Bina).where(Bina.kod == "MUH")).all()) == 2


def test_kampus_basina_en_fazla_bir_veri_merkezi(oturum):
    k = kampus(oturum)
    bina(oturum, k, "BIDB", veri_merkezi_mi=True)
    bina(oturum, k, "MUH")                                  # işaretsiz bina sorun değil
    with pytest.raises(IntegrityError, match="uq_bina_tek_veri_merkezi"):
        bina(oturum, k, "KUT", veri_merkezi_mi=True)


def test_baska_kampusun_veri_merkezi_engel_olmaz(oturum):
    bina(oturum, kampus(oturum, "a"), "BIDB", veri_merkezi_mi=True)
    assert bina(oturum, kampus(oturum, "b"), "VM", veri_merkezi_mi=True).id is not None


def _yonetim_ip_bos_olabilir_mi(motor) -> bool:
    return next(c for c in inspect(motor).get_columns("cihaz") if c["name"] == "yonetim_ip")["nullable"]


def test_0003_yonetim_ip_bos_birakilabilir_geri_alinabilir(motor, test_url):
    """Göç 0003 (H2-K12): upgrade → IP'siz cihaz yazılabilir; IP'siz cihaz varken downgrade REDDEDİLİR
    (veri sessizce değişmesin); cihaz kaldırılınca downgrade NOT NULL'ı geri koyar; upgrade yeniden açar."""
    ayar = alembic_ayari(test_url)
    assert _yonetim_ip_bos_olabilir_mi(motor)
    with Session(motor) as s:
        b = bina(s, kampus(s, "goc"))
        cihaz(s, b, "AAA-AP001", None)
        cihaz(s, b, "AAA-AP002", None)          # iki IP'siz cihaz: UNIQUE'te NULL'lar eşit değil
        s.commit()
    with pytest.raises(Exception, match="null"):
        command.downgrade(ayar, "0002")
    with motor.begin() as b:
        b.execute(text("TRUNCATE kampus RESTART IDENTITY CASCADE"))
    command.downgrade(ayar, "0002")
    assert not _yonetim_ip_bos_olabilir_mi(motor)
    command.upgrade(ayar, "head")
    assert _yonetim_ip_bos_olabilir_mi(motor)


def test_ayni_kampuste_ayni_yonetim_ip_reddedilir(oturum):     # T8
    b = bina(oturum, kampus(oturum))
    cihaz(oturum, b, "AAA-AS01", "10.0.0.1")
    with pytest.raises(IntegrityError, match="uq_cihaz_kampus_ip"):
        cihaz(oturum, b, "AAA-AS02", "10.0.0.1")


# --- CHECK kuralları -----------------------------------------------------------------------

def test_kendine_baglanti_reddedilir(oturum):                  # T4
    b = bina(oturum, kampus(oturum))
    c = cihaz(oturum, b, "AAA-AS01", "10.0.0.1")
    with pytest.raises(IntegrityError, match="ck_baglanti_kendine_degil"):
        baglanti(oturum, b.kampus_id, c.id, c.id)


def test_gecersiz_kat_reddedilir(oturum):
    with pytest.raises(IntegrityError, match="ck_bina_kat"):
        bina(oturum, kampus(oturum), kat=0)


def test_gecersiz_ip_reddedilir(oturum):
    """INET türü: '10.0.0.999' gibi bir değer veritabanına hiç giremez."""
    b = bina(oturum, kampus(oturum))
    with pytest.raises(Exception, match="inet"):
        cihaz(oturum, b, "AAA-AS01", "10.0.0.999")


# --- silme kuralları (NO ACTION kararı) ------------------------------------------------------

def test_kampus_silinince_butun_alt_kayitlar_silinir(oturum):
    """Kampüs silme zinciri: bina, cihaz, bağlantı ve taslak kampüse CASCADE ile bağlı
    olduğu için hepsi tek DELETE ile gider; bina→cihaz ve cihaz→bağlantı NO ACTION FK'leri
    buna engel olmaz (denetim ifadenin sonunda yapılır, o anda cihazlar da silinmiştir)."""
    k = kampus(oturum)
    b = bina(oturum, k)
    c1 = cihaz(oturum, b, "AAA-AS01", "10.0.0.1")
    c2 = cihaz(oturum, b, "AAA-AS02", "10.0.0.2")
    baglanti(oturum, k.id, c1.id, c2.id)
    t = Taslak(kampus_id=k.id, ad="deneme", temel_surum=1)
    oturum.add(t)
    oturum.flush()
    oturum.add(TaslakDegisiklik(taslak_id=t.id, sira=1, islem="sil", varlik="cihaz", kod="AAA-AS01"))
    oturum.commit()

    oturum.execute(text("DELETE FROM kampus WHERE id = :id"), {"id": k.id})
    oturum.commit()
    for tablo in TABLOLAR:
        assert oturum.execute(text(f"SELECT count(*) FROM {tablo}")).scalar() == 0, tablo


def test_icinde_cihaz_olan_bina_tek_basina_silinemez(oturum):
    b = bina(oturum, kampus(oturum))
    cihaz(oturum, b, "AAA-AS01", "10.0.0.1")
    with pytest.raises(IntegrityError, match="foreign key"):
        oturum.execute(text("DELETE FROM bina WHERE id = :id"), {"id": b.id})


# --- yapılandırma (veritabanı gerektirmez ama altyapıya ait) -----------------------------------

def test_adres_parcalardan_kurulur_ve_database_url_onceliklidir():
    a = Ayarlar(_env_file=None, postgres_user="u", postgres_password="p",
                postgres_host="h", postgres_port=5433, postgres_db="d", test_postgres_db="t")
    assert a.veritabani_url == "postgresql+psycopg://u:p@h:5433/d"
    assert a.test_veritabani_url == "postgresql+psycopg://u:p@h:5433/t"
    b = Ayarlar(_env_file=None, database_url="postgresql+psycopg://x@y/z")
    assert b.veritabani_url == "postgresql+psycopg://x@y/z"


def test_0004_kablo_azami_uzunluk_geri_alinabilir(motor, test_url):
    """Göç 0004 (H2-K7, ADR-022): sütun eklenir, genel tohum kayıtlarına tasarım varsayımı değerleri yazılır;
    downgrade sütunu kaldırır; upgrade geri kurar."""
    from backend.app.depo.sql_deposu import tohum_ekle
    from backend.app.depo.sql_modelleri import KabloTuru
    ayar = alembic_ayari(test_url)
    command.downgrade(ayar, "0003")
    assert "azami_uzunluk_m" not in {c["name"] for c in inspect(motor).get_columns("kablo_turu")}
    with motor.begin() as b:     # 0003 şemasında tohum: göç var olan kayıtlara değer yazmalı
        b.execute(text("INSERT INTO kablo_turu (ad, ortam, hiz_gbps) VALUES ('Bakır Cat6 1G', 'bakır', 1), "
                       "('Tek modlu fiber OS2 40G (binalar arası)', 'fiber', 40)"))
    command.upgrade(ayar, "head")
    with Session(motor) as s:
        assert dict(s.exec(select(KabloTuru.ad, KabloTuru.azami_uzunluk_m)).all()) == {
            "Bakır Cat6 1G": 100, "Tek modlu fiber OS2 40G (binalar arası)": 10000}
        tohum_ekle(s)              # eksik üç tür tohumdan, değerleriyle
        s.commit()
        assert dict(s.exec(select(KabloTuru.ad, KabloTuru.azami_uzunluk_m)).all())[
            "Çok modlu fiber OM4 40G (bina içi)"] == 150
    with motor.begin() as b:
        b.execute(text("TRUNCATE kablo_turu RESTART IDENTITY CASCADE"))


def test_0005_kampus_siniri_geri_alinabilir(motor, test_url):
    """Göç 0005 (ADR-034): kampus.sinir (JSONB) ve sinir_kaynagi eklenir, var olan kampüs boş sınırla kalır;
    downgrade iki sütunu kaldırır, upgrade geri kurar."""
    ayar = alembic_ayari(test_url)
    command.downgrade(ayar, "0004")
    assert {"sinir", "sinir_kaynagi"}.isdisjoint({c["name"] for c in inspect(motor).get_columns("kampus")})
    with motor.begin() as b:
        b.execute(text("INSERT INTO kampus (kod, ad, ayarlar) VALUES ('eski', 'Eski kampüs', '{}')"))
    command.upgrade(ayar, "head")
    with motor.begin() as b:
        assert b.execute(text("SELECT sinir, sinir_kaynagi FROM kampus WHERE kod = 'eski'")).one() == (None, None)
        b.execute(text("TRUNCATE kampus RESTART IDENTITY CASCADE"))


def test_0007_bina_n_adsiz_yapi_olur_ve_geri_alinir(motor, test_url):
    """Göç 0007 (ADR-038): yalnız otomatik "Bina N" adları değişir (şeklin içindeki ad dahil); elle verilen ve açık
    veriden gelen ad kalır. downgrade numarayı koddan geri yazar."""
    ayar = alembic_ayari(test_url)
    command.downgrade(ayar, "0006")
    sorgu = text("SELECT kod, ad, sekil->'properties'->>'ad' FROM bina ORDER BY kod")
    eski = [("B012", "Bina 12", "Bina 12"), ("B013", "Bina 13", None), ("B014", "Bina 14", None), ("B015", "Kütüphane", None)]
    with motor.begin() as b:
        b.execute(text("INSERT INTO kampus (id, kod, ad, ayarlar) VALUES (1, 'eski', 'Eski', '{}')"))
        b.execute(text("""INSERT INTO bina (kampus_id, kod, ad, tur, kat, kullanici, enlem, boylam, ad_kaynagi, sekil) VALUES
            (1, 'B012', 'Bina 12', 'Belirsiz', 2, 0, 0, 0, 'varsayılan', '{"properties": {"ad": "Bina 12", "kod": "B012"}}'),
            (1, 'B013', 'Bina 13', 'Belirsiz', 2, 0, 0, 0, 'varsayılan', 'null'),
            (1, 'B014', 'Bina 14', 'Belirsiz', 2, 0, 0, 0, 'elle', NULL),
            (1, 'B015', 'Kütüphane', 'Belirsiz', 2, 0, 0, 0, 'elle', NULL)"""))
    command.upgrade(ayar, "head")
    with motor.begin() as b:
        assert [tuple(r) for r in b.execute(sorgu)] == [
            ("B012", "Adsız yapı", "Adsız yapı"), ("B013", "Adsız yapı", None), ("B014", "Bina 14", None),
            ("B015", "Kütüphane", None)]
    command.downgrade(ayar, "0006")
    with motor.begin() as b:
        assert [tuple(r) for r in b.execute(sorgu)] == eski
        b.execute(text("TRUNCATE kampus RESTART IDENTITY CASCADE"))
    command.upgrade(ayar, "head")
