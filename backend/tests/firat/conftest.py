"""Fırat testlerinin ortak hazırlığı: Fırat'ı test veritabanına bir kez aktaran modül fixture'ı
ve veritabanından okuyan API istemcisi. Docker kapalıysa bunları isteyen testler atlanır."""
from pathlib import Path

import pytest
from sqlmodel import Session

from backend.app.depo.sql_deposu import SqlDeposu
from backend.app.servisler.aktarim_servisi import ice_aktar
from backend.tests.conftest import api_istemcisi, tablolari_bosalt

VERI = Path(__file__).resolve().parents[3] / "data"
TASLAK_AD = "Senaryo B: CS02 Kütüphane'de (karşılaştırma)"


@pytest.fixture(scope="module")
def firat_veritabaninda(motor):
    """Fırat'ı (Senaryo B taslağıyla) test veritabanına aktarır; modül bitince tabloları boşaltır.
    Modül başına bir kez: her testte 1.500 satırı yeniden yazmak gereksiz yavaş olurdu."""
    tablolari_bosalt(motor)
    with Session(motor) as s:
        ice_aktar(s, VERI, "firat", "Fırat Üniversitesi (örnek kampüs, sentetik veri)",
                  taslak_klasoru=VERI / "senaryo_b", taslak_ad=TASLAK_AD)
    yield motor
    tablolari_bosalt(motor)


@pytest.fixture(scope="module")
def sql_istemci(firat_veritabaninda):
    """Test veritabanından (SqlDeposu) okuyan API."""
    return api_istemcisi(lambda kod: SqlDeposu(firat_veritabaninda, kod))
