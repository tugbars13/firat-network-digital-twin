"""Yapılandırma: .env dosyasını ve ortam değişkenlerini okur.

Neden pydantic-settings? FastAPI/pydantic ile aynı ailedendir; değerler tiplidir
(port bir sayı olmalı, yanlış yazılırsa uygulama açılırken hata verir) ve
ortam değişkeni .env'deki değeri ezer. Böylece testte ya da başka bir bilgisayarda
dosyayı değiştirmeden ayar verilebilir. Alternatifler: python-dotenv + os.environ
(tip denetimi yok) ya da elle okuma (tekerleği yeniden icat etmek).

Neden adres parçalardan kuruluyor? docker-compose.yml de aynı POSTGRES_* değerlerini
okur. Port gibi bir değer tek yerde (.env) değişince hem konteyner hem backend
aynı adresi kullanır; iki yerde tutulan değerin birbirinden kayması önlenir.
"""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

KOK = Path(__file__).resolve().parents[3]   # depo kökü (.env burada)


class Ayarlar(BaseSettings):
    """Uygulamanın dışarıdan aldığı ayarlar. Alan adları ortam değişkenleriyle eşleşir
    (büyük/küçük harf duyarsız): postgres_user ← POSTGRES_USER."""

    model_config = SettingsConfigDict(env_file=KOK / ".env", env_file_encoding="utf-8", extra="ignore")

    postgres_user: str = "dijital_ikiz"
    postgres_password: str = ""
    postgres_db: str = "dijital_ikiz"
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    test_postgres_db: str = "dijital_ikiz_test"
    database_url: str | None = None          # verilirse parçaların yerine geçer

    # API hangi depodan okusun? (ADR-008, ADR-015) sql: PostgreSQL (varsayılan; Docker açık olmalı).
    # csv: data/ klasörü, yalnız tek kampüs (csv_kampus_kodu). Docker kapalıyken DEPO_TURU=csv
    # ile çalışılabilir; sql seçiliyken veritabanına ulaşılamazsa API 503 döner (sessizce CSV'ye düşmez).
    depo_turu: Literal["sql", "csv"] = "sql"
    csv_klasoru: Path = KOK / "data"
    csv_kampus_kodu: str = "firat"
    csv_kampus_adi: str = "Fırat Üniversitesi (örnek kampüs, sentetik veri)"   # GET /api/kampusler (CSV)

    # Korunan kampüsler (ADR-031): API'den yazılamaz (403), ekranda salt okunur. Virgülle ayrılır;
    # boş bırakılırsa hiçbiri korunmaz. İçe aktarma komutu (ice --yeniden) bundan etkilenmez.
    korunan_kampusler: str = "firat"
    deneme_kampusu: str = "firat-deneme"     # korunan kampüste "denemeler için ..." önerisi

    def _adres(self, veritabani: str) -> str:
        return (f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
                f"@{self.postgres_host}:{self.postgres_port}/{veritabani}")

    @property
    def veritabani_url(self) -> str:
        """Asıl veritabanının adresi (SQLAlchemy biçimi; sürücü psycopg 3)."""
        return self.database_url or self._adres(self.postgres_db)

    @property
    def test_veritabani_url(self) -> str:
        """Testlerin kullandığı ayrı veritabanı; asıl veriye dokunulmaz."""
        return self._adres(self.test_postgres_db)

    @property
    def yonetim_url(self) -> str:
        """Her PostgreSQL'de bulunan 'postgres' veritabanı; test veritabanını oluşturmak için."""
        return self._adres("postgres")


@lru_cache
def ayarlari_getir() -> Ayarlar:
    """Ayarları bir kez okur ve saklar (her çağrıda dosya okunmasın diye)."""
    return Ayarlar()
