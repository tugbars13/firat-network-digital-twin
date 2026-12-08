"""Veritabanı testleri için ortak hazırlık (pytest fixture'ları).

Neden tests/ kökünde? altyapi/, servisler/ ve firat/ testleri aynı test veritabanını kullanır.
Fixture'lar yalnız isteyen testte çalışır; veritabanı gerektirmeyen testler bundan etkilenmez.

Neden ayrı bir test veritabanı? Testler tablo siler, kayıt ekler; asıl veritabanındaki
(ileride Fırat verisinin bulunacağı) kayıtlara dokunmamalı. Aynı konteynerde
TEST_POSTGRES_DB (varsayılan dijital_ikiz_test) kullanılır; yoksa burada oluşturulur.

Neden skip? Docker Desktop kapalıyken bu testler başarısız değil "atlandı" görünmeli;
böylece veritabanı gerektirmeyen 60 test her bilgisayarda yine çalışır.
Docker açıkken testler gerçekten PostgreSQL'e karşı koşar (SQLite ile taklit edilmez,
çünkü JSONB, INET ve kısmi indeks PostgreSQL'e özgüdür).
"""
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from backend.app.altyapi.yapilandirma import ayarlari_getir

KOK = Path(__file__).resolve().parents[2]
TABLOLAR = ["kampus", "bina", "cihaz_katalogu", "kablo_turu", "cihaz", "baglanti",
            "taslak", "taslak_degisiklik"]


def alembic_ayari(url: str) -> Config:
    """Depodaki alembic.ini'yi test veritabanı adresiyle kullanır."""
    ayar = Config(str(KOK / "alembic.ini"))
    ayar.attributes["url"] = url
    ayar.attributes["gunluk_kur"] = False     # pytest'in günlük ayarını bozmasın
    return ayar


def _test_veritabanini_hazirla() -> str:
    """Sunucuya bağlanır, test veritabanı yoksa oluşturur; bağlanamazsa testi atlar."""
    ayar = ayarlari_getir()
    yonetim = create_engine(ayar.yonetim_url, isolation_level="AUTOCOMMIT",
                            connect_args={"connect_timeout": 2})
    try:
        with yonetim.connect() as b:
            var = b.execute(text("SELECT 1 FROM pg_database WHERE datname = :ad"),
                            {"ad": ayar.test_postgres_db}).scalar()
            if not var:
                b.execute(text(f'CREATE DATABASE "{ayar.test_postgres_db}"'))
    except OperationalError:
        pytest.skip("PostgreSQL'e bağlanılamadı (Docker Desktop kapalı ya da "
                    "'docker compose up -d' çalıştırılmadı); veritabanı testleri atlandı.")
    finally:
        yonetim.dispose()
    return ayar.test_veritabani_url


@pytest.fixture(scope="session")
def test_url() -> str:
    return _test_veritabanini_hazirla()


@pytest.fixture(scope="session")
def motor(test_url) -> Iterator[Engine]:
    """Oturum boyunca tek motor. Şema her test oturumunda sıfırdan kurulur:
    downgrade base + upgrade head; böylece göç dosyasının kendisi de sınanmış olur."""
    ayar = alembic_ayari(test_url)
    command.downgrade(ayar, "base")
    command.upgrade(ayar, "head")
    m = create_engine(test_url)
    yield m
    m.dispose()


def tablolari_bosalt(motor: Engine) -> None:
    """Bütün tabloları boşaltır (kimlik sayaçları da sıfırlanır). Testlerin birbirini etkilememesi için."""
    with motor.begin() as b:
        b.execute(text(f"TRUNCATE {', '.join(TABLOLAR)} RESTART IDENTITY CASCADE"))


@pytest.fixture
def oturum(motor) -> Iterator[Session]:
    """Her test temiz tablolarla başlar; test bitince tüm kayıtlar silinir."""
    with Session(motor) as s:
        yield s
        s.rollback()
    tablolari_bosalt(motor)


# --- API istemcileri ---------------------------------------------------------------------------

def api_istemcisi(depo_fabrikasi, kampus_deposu=None, koruma=None):
    """Verilen depo fabrikasıyla çalışan ayrı bir uygulama + test istemcisi.
    Neden ayrı uygulama? dependency_overrides uygulamaya bağlıdır; CSV ve SQL istemcileri
    aynı oturumda birbirini ezmesin. Önbellek istemci başına tektir (her istekte yeniden kurulmaz).
    kampus_deposu: /api/kampusler uç noktalarının deposu. Verilmezse o uç noktalar hata verir;
    testler hiçbir durumda .env'deki asıl veritabanına yazmamalı.
    koruma: korunan kampüsler (ADR-031). Verilmezse BOŞ: testlerin kendi Fırat kopyası .env'deki
    KORUNAN_KAMPUSLER'den etkilenmez; korumanın kendisini sınayan test açıkça verir."""
    from fastapi.testclient import TestClient

    from backend.app.alan.kampus_korumasi import KampusKorumasi
    from backend.app.api import bagimliliklar
    from backend.app.main import uygulama_olustur
    from backend.app.servisler.kampus_servisi import KampusOnbellegi

    app = uygulama_olustur()
    onbellek = KampusOnbellegi(depo_fabrikasi)
    app.dependency_overrides[bagimliliklar.kampus_onbellegi] = lambda: onbellek
    app.dependency_overrides[bagimliliklar.kampus_korumasi] = lambda: koruma or KampusKorumasi()

    def kampus_deposu_yok():
        raise RuntimeError("Bu test istemcisine kampus_deposu verilmedi (asıl veritabanına yazılmasın)")
    app.dependency_overrides[bagimliliklar.kampus_deposu] = (lambda: kampus_deposu) if kampus_deposu else kampus_deposu_yok
    return TestClient(app)


@pytest.fixture(scope="session")
def csv_istemci():
    """data/ CSV'lerinden okuyan API (Docker gerekmez). Eski DEPO_TURU=csv davranışı."""
    from backend.app.altyapi.yapilandirma import Ayarlar
    from backend.app.api.bagimliliklar import depo_fabrikasi
    return api_istemcisi(depo_fabrikasi(Ayarlar(depo_turu="csv")))
