"""depo/sql_deposu.py yazma: uygula (tek işlem), kampüs ekleme, kampüsler arası tutarlılık (ADR-014).

Gerçek PostgreSQL'e karşı (test veritabanı); Docker kapalıysa atlanır. Değişiklik verisi CSV sütun
adlarıyla verilir (alan dili); okunurken SqlDeposu aynı satırları geri vermelidir.
"""
import pytest
from sqlmodel import Session, select

from backend.app.alan.fark import Degisiklik
from backend.app.alan.hatalar import Cakisma, GecersizIstek, KayitBulunamadi
from backend.app.depo.aktarim_eslemesi import VARSAYILAN_BASLIKLAR
from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
from backend.app.depo.sql_modelleri import Baglanti, CihazKatalogu, Kampus
from backend.tests.conftest import tablolari_bosalt


def bina(kod, **ek):
    s = dict.fromkeys(VARSAYILAN_BASLIKLAR["topoloji"], "")
    s.update(kod=kod, ad=f"{kod} binası", tur="Fakülte", kat="3", kullanici="400", eszamanli="240",
             enlem="38.6", boylam="39.2", kritik="False")
    s.update(ek)                                 # testin değiştirmek istediği alanlar (ör. kat="0")
    return s


def cihaz(kod, bina_kod, tur="ACCESS", ip="10.9.0.1"):
    s = dict.fromkeys(VARSAYILAN_BASLIKLAR["devices"], "")
    s.update(device_id=kod, device_name=kod, device_type=tur, building_id=bina_kod, region="Batı",
             management_ip=ip, status="up", synthetic_data="True", role="access", floor="1")
    return s


def kablo(kod, a, b, tur="AP_ACCESS", hiz="1"):
    s = dict.fromkeys(VARSAYILAN_BASLIKLAR["links"], "")
    s.update(link_id=kod, source_device=a, target_device=b, link_type=tur, bandwidth_gbps=hiz,
             primary_or_backup="PRIMARY", status="up", synthetic_data="True")
    return s


def ekle(varlik, satir):
    from backend.app.alan.ag_modeli import VARLIK_ANAHTARI
    return (varlik, Degisiklik("ekle", satir[VARLIK_ANAHTARI[varlik]], satir))


@pytest.fixture
def kampusler(motor):
    """İki boş kampüs: 'deneme' ve 'diger'. Test bitince tablolar boşaltılır."""
    tablolari_bosalt(motor)
    kd = SqlKampusDeposu(motor)
    kd.kampus_ekle("deneme", "Deneme kampüsü (sentetik)")
    kd.kampus_ekle("diger", "Diğer kampüs (sentetik)")
    yield kd
    tablolari_bosalt(motor)


DOLU = [ekle("bina", bina("A")), ekle("cihaz", cihaz("A-AS01", "A")),
        ekle("cihaz", cihaz("A-AP001", "A", tur="AP", ip="10.9.0.2")), ekle("baglanti", kablo("L1", "A-AP001", "A-AS01"))]


# --- kampüs ekleme --------------------------------------------------------------------------------

def test_kampus_ekle_listede_bos_ve_basliklari_var(kampusler, motor):
    assert [k["kod"] for k in kampusler.kampusler()] == ["deneme", "diger"]
    assert kampusler.kampusler()[0]["surum"] == 1
    d = SqlDeposu(motor, "deneme")
    assert (d.binalar(), d.cihazlar(), d.baglantilar()) == ([], [], [])
    assert d.basliklar() == VARSAYILAN_BASLIKLAR
    with Session(motor) as s:                    # genel katalog tohumu da hazır (cihaz eklenebilsin)
        assert len(s.exec(select(CihazKatalogu)).all()) == 5


def test_ayni_kodla_kampus_cakisma(kampusler):
    with pytest.raises(Cakisma):
        kampusler.kampus_ekle("deneme", "Başka")


# --- uygula: ekle / güncelle / sil ----------------------------------------------------------------

def test_tek_listede_bina_cihaz_kablo_eklenir_aynen_okunur(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    d.uygula(DOLU)
    # Bina: saklanan sütunlar aynen; hesaplanan 12 sütun K1–K5/K7 ve sayımdan (400 kullanıcı, 3 kat):
    # eszamanli ⌈240⌉, cihaz ⌈288⌉, kablolu ⌈60⌉, port ⌈(max(⌈288/25⌉, 3) + 60) × 1,2⌉ = ⌈86,4⌉ = 87;
    # ap = 1 AP, sw = 1 erişim switch'i sayıldı; bina hattı yok → "Yok"/0
    assert d.binalar() == [bina("A", eszamanli="240", cihaz="288", ap="1", kablolu="60", port="87", sw="1",
                                birincil="Yok", birincil_m="0", yedek="Yok", yedek_m="0",
                                kural_yedek="kullanıcı < 1.500, kritik değil", deger_turu="hesaplanan")]
    assert d.cihazlar() == [cihaz("A-AS01", "A"), cihaz("A-AP001", "A", tur="AP", ip="10.9.0.2")]
    assert d.baglantilar() == [kablo("L1", "A-AP001", "A-AS01")]
    assert d.surum() == 2
    with Session(motor) as s:                    # kablo türü içe aktarmadaki kuralla seçildi (AP → bakır)
        assert s.exec(select(Baglanti)).one().kablo_turu_id is not None


def test_bir_adim_hataliysa_hicbir_sey_yazilmaz(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    with pytest.raises(GecersizIstek, match="YOK"):
        d.uygula([ekle("bina", bina("A")), ekle("cihaz", cihaz("A-AS01", "YOK"))])
    assert d.binalar() == [] and d.surum() == 1


def test_baska_kampusun_binasina_cihaz_eklenemez_adr014(kampusler, motor):
    SqlDeposu(motor, "diger").uygula([ekle("bina", bina("B"))])
    with pytest.raises(GecersizIstek, match="'deneme' kampüsünde yok"):
        SqlDeposu(motor, "deneme").uygula([ekle("cihaz", cihaz("X-AS01", "B"))])


def test_ayni_kod_iki_kampuste_ayri_ayri_var(kampusler, motor):
    SqlDeposu(motor, "deneme").uygula([ekle("bina", bina("MUH"))])
    SqlDeposu(motor, "diger").uygula([ekle("bina", bina("MUH"))])
    SqlDeposu(motor, "diger").uygula([("bina", Degisiklik("guncelle", "MUH", {"ad": "Değişti"}))])
    assert SqlDeposu(motor, "deneme").binalar()[0]["ad"] == "MUH binası"


def test_guncelle_tablo_alani_referans_ve_ek(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    d.uygula(DOLU + [ekle("bina", bina("B"))])
    d.uygula([("cihaz", Degisiklik("guncelle", "A-AS01", {"building_id": "B", "region": "Doğu", "floor": "2"})),
              ("bina", Degisiklik("guncelle", "A", {"kullanici": "500", "ap": "12"}))])
    c = d.cihazlar()[0]
    assert (c["building_id"], c["region"], c["floor"]) == ("B", "Doğu", "2")
    a, b = d.binalar()
    # kullanici saklanır; eszamanli ondan yeniden hesaplanır (K1: ⌈500 × 0,6⌉ = 300).
    # 'ap' hesaplanan sütundur: yazılan "12" yok sayılır, binadaki AP sayılır (A'da 1 AP).
    assert (a["kullanici"], a["eszamanli"], a["ap"]) == ("500", "300", "1")
    # A-AS01 B'ye taşındı: switch sayısı A'da 0, B'de 1 (sayılır, elle güncellenmez)
    assert (a["sw"], b["sw"]) == ("0", "1")
    assert d.surum() == 3                        # 1 + iki uygula (liste uzunluğu değil, çağrı sayısı)


def test_kod_degistirilemez_ve_olmayan_kayit_bulunamaz(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    d.uygula([ekle("bina", bina("A"))])
    with pytest.raises(GecersizIstek, match="kod değiştirilemez"):
        d.uygula([("bina", Degisiklik("guncelle", "A", {"kod": "B"}))])
    with pytest.raises(KayitBulunamadi):
        d.uygula([("bina", Degisiklik("sil", "YOK", None))])


def test_sil_cihazi_olan_bina_cakisma_sirayla_silince_olur(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    d.uygula(DOLU)
    with pytest.raises(Cakisma):                 # veritabanı son savunma hattı: FK (NO ACTION)
        d.uygula([("bina", Degisiklik("sil", "A", None))])
    d.uygula([("baglanti", Degisiklik("sil", "L1", None)), ("cihaz", Degisiklik("sil", "A-AP001", None)),
              ("cihaz", Degisiklik("sil", "A-AS01", None)), ("bina", Degisiklik("sil", "A", None))])
    assert (d.binalar(), d.cihazlar(), d.baglantilar()) == ([], [], [])


def test_ayni_ip_cakisma_gecersiz_ip_gecersiz(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    d.uygula(DOLU)
    with pytest.raises(Cakisma):                 # T8: kampüs içinde aynı IP
        d.uygula([ekle("cihaz", cihaz("A-AS02", "A", ip="10.9.0.1"))])
    with pytest.raises(GecersizIstek, match="IP"):
        d.uygula([ekle("cihaz", cihaz("A-AS03", "A", ip="10.9.0.999"))])
    with Session(motor) as s:
        assert s.exec(select(Kampus).where(Kampus.kod == "deneme")).one().surum == 2


# --- veritabanı hata eşlemesi (yalnız bilinen kısıtlar; H2-K10) ---------------------------------------

def _hata(psycopg_turu):
    from sqlalchemy.exc import IntegrityError
    return IntegrityError("SQL", {}, psycopg_turu("kısıt mesajı"))


@pytest.mark.parametrize("tur, islem, beklenen", [
    ("UniqueViolation", "ekle", Cakisma),
    ("UniqueViolation", "guncelle", Cakisma),
    ("ForeignKeyViolation", "ekle", GecersizIstek),      # gövdedeki referans yok
    ("ForeignKeyViolation", "guncelle", GecersizIstek),
    ("ForeignKeyViolation", "sil", Cakisma),             # silinen kayda bağlı kayıt var
    ("CheckViolation", "ekle", GecersizIstek),
])
def test_eslem_bilinen_kisitlar(tur, islem, beklenen):
    """Fonksiyon düzeyinde; FK-ekleme veritabanında oluşamaz (depo referansı önce arar), bu yüzden burada."""
    from psycopg import errors
    from backend.app.depo.sql_deposu import _veritabani_hatasi
    h = _veritabani_hatasi(_hata(getattr(errors, tur)), islem)
    assert type(h) is beklenen and "kısıt mesajı" in h.mesaj


@pytest.mark.parametrize("tur", ["NotNullViolation", "ExclusionViolation", "IntegrityError"])
def test_eslem_bilinmeyen_kisit_cevrilmez(tur):
    from psycopg import errors
    from backend.app.depo.sql_deposu import _veritabani_hatasi
    assert _veritabani_hatasi(_hata(getattr(errors, tur)), "ekle") is None


def test_unique_ayni_kod_409(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    d.uygula([ekle("bina", bina("A"))])
    with pytest.raises(Cakisma, match="uq_bina_kampus_kod"):
        d.uygula([ekle("bina", bina("A"))])


def test_check_ihlali_422(kampusler, motor):
    d = SqlDeposu(motor, "deneme")
    with pytest.raises(GecersizIstek, match="ck_bina_kat"):
        d.uygula([ekle("bina", bina("A", kat="0"))])
    d.uygula(DOLU)
    with pytest.raises(GecersizIstek, match="ck_baglanti_kendine_degil"):   # servisi atlayan T4
        d.uygula([ekle("baglanti", kablo("L2", "A-AS01", "A-AS01", tur="ACCESS_RING", hiz="10"))])
    assert d.surum() == 2


def test_bilinmeyen_veritabani_hatasi_yutulmaz_loglanir(kampusler, motor, caplog):
    """NOT NULL (zorunlu 'ad' yok) bir kod hatasıdır: 409/422'ye çevrilmez, olduğu gibi yükselir (API'de 500)."""
    from sqlalchemy.exc import IntegrityError
    d = SqlDeposu(motor, "deneme")
    eksik = {k: v for k, v in bina("A").items() if k != "ad"}
    with pytest.raises(IntegrityError, match="NotNullViolation|null value"):
        d.uygula([("bina", Degisiklik("ekle", "A", eksik))])
    assert "beklenmeyen veritabanı hatası" in caplog.text
    assert d.binalar() == [] and d.surum() == 1


def test_baglanti_hatasi_operational_error_olarak_yukselir(kampusler, motor):
    """Bağlantı koptuysa alan hatasına çevrilmez; API'de main.py bunu 503'e çevirir."""
    from sqlalchemy import create_engine
    from sqlalchemy.exc import OperationalError
    d = SqlDeposu(motor, "deneme")
    d.motor = create_engine("postgresql+psycopg://x:y@127.0.0.1:1/yok", connect_args={"connect_timeout": 1})
    with pytest.raises(OperationalError):
        d.uygula([ekle("bina", bina("A"))])
