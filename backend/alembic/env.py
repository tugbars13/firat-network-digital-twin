"""Alembic çalışma ortamı: şema göçlerini (migration) veritabanına uygular.

Neden Alembic? Her şema değişikliği numaralı bir dosya olur (versions/); "şema nasıl
evrildi" sorusunun cevabı ve geri alma (downgrade) yolu budur (ADR-006).

- Adres: alembic.ini'de YAZILMAZ (şifre depoya girmesin). Öncelik sırası:
    1) config.attributes["url"]  (testler kendi test veritabanını böyle verir)
    2) .env → backend/app/altyapi/yapilandirma.py → veritabani_url
- Şema: target_metadata = depo/sql_modelleri.py'deki tablolar. "alembic revision
  --autogenerate" bu tanımla veritabanını karşılaştırıp göç taslağı üretir; taslak her
  zaman elle gözden geçirilir (CHECK, kısmi indeks gibi şeyleri kaçırabilir).

Kullanım (depo kökünden):  alembic upgrade head   |   alembic downgrade base
"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlmodel import SQLModel

import backend.app.depo.sql_modelleri  # noqa: F401  (tabloları SQLModel.metadata'ya kaydeder)
from backend.app.altyapi.yapilandirma import ayarlari_getir

config = context.config
if config.config_file_name is not None and config.attributes.get("gunluk_kur", True):
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata


def _adres() -> str:
    return config.attributes.get("url") or ayarlari_getir().veritabani_url


def run_migrations_offline() -> None:
    """Veritabanına bağlanmadan SQL metni üretir (alembic upgrade head --sql)."""
    context.configure(url=_adres(), target_metadata=target_metadata, literal_binds=True,
                      dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Veritabanına bağlanıp göçleri tek işlem (transaction) içinde uygular."""
    motor = create_engine(_adres())
    with motor.connect() as baglanti:
        context.configure(connection=baglanti, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    motor.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
