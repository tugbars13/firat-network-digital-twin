"""CSV deposu: kampüs verisini data/ klasöründeki dosyalardan okur.

Neden var? Veritabanına (H1) geçene kadar veri CSV'dedir. Doğrulayıcı ve API
dosyaları kendileri okumak yerine bu sınıfı kullanır; veritabanı gelince yalnız
depo değişir (SqlDeposu), kullanan kod değişmez.

Dosya okuma eskiden scripts/topoloji_dogrula.py içindeki load() fonksiyonundaydı;
okuma biçimi (csv.DictReader, UTF-8, değerler metin) birebir korunmuştur.
"""
import csv
import json
from pathlib import Path
from typing import Any

from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.hatalar import KampusBulunamadi, SaltOkunurDepo


class CsvDeposu:
    """data/ biçimindeki bir klasörden okuyan depo (DepoArayuzu'na uyar).

    veri_klasoru : devices.csv ve links.csv'nin bulunduğu klasör.
    bina_klasoru : topoloji.csv ve bina_sekilleri.geojson'un bulunduğu klasör;
                   verilmezse veri_klasoru kullanılır.

    Neden iki klasör? Senaryo B (data/senaryo_b/) yalnız cihaz ve bağlantıları
    içerir; binaları ana data/ klasöründen paylaşır. Eski load("data/senaryo_b")
    da binaları hep data/'dan okuyordu; bu davranış korunur:
        CsvDeposu(kok / "data" / "senaryo_b", bina_klasoru=kok / "data")
    """

    def __init__(self, veri_klasoru: Path, bina_klasoru: Path | None = None):
        self.veri_klasoru = Path(veri_klasoru)
        self.bina_klasoru = Path(bina_klasoru) if bina_klasoru is not None else self.veri_klasoru

    @staticmethod
    def _oku(yol: Path) -> list[Satir]:
        with open(yol, encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def binalar(self) -> list[Satir]:
        return self._oku(self.bina_klasoru / "topoloji.csv")

    def cihazlar(self) -> list[Satir]:
        return self._oku(self.veri_klasoru / "devices.csv")

    def baglantilar(self) -> list[Satir]:
        return self._oku(self.veri_klasoru / "links.csv")

    def bina_sekilleri(self) -> dict[str, Any] | None:
        yol = self.bina_klasoru / "bina_sekilleri.geojson"
        if not yol.exists():
            return None
        return json.loads(yol.read_text(encoding="utf-8"))

    def sinir(self) -> dict[str, Any] | None:
        """Kampüs sınırı: bina klasöründe kampus_siniri.geojson (GeoJSON Feature) varsa o, yoksa None.
        Fırat'ın data/ klasöründe bugün yok (ADR-034); dosya biçimi SqlDeposu.sinir ile aynıdır."""
        yol = self.bina_klasoru / "kampus_siniri.geojson"
        if not yol.exists():
            return None
        return json.loads(yol.read_text(encoding="utf-8"))

    def zemin(self) -> dict[str, Any] | None:
        """Kampüs zemini: bina klasöründe kampus_zemini.geojson varsa o, yoksa None (Fırat'ın data/'sında yok)."""
        yol = self.bina_klasoru / "kampus_zemini.geojson"
        if not yol.exists():
            return None
        return json.loads(yol.read_text(encoding="utf-8"))

    def kablolar(self) -> list[dict[str, Any]]:
        """CSV'de kablo tablosu yok: içe aktarmanın kullandığı sentetik tohum kablo türleri (CsvKampusDeposu ile aynı)."""
        from backend.app.depo.aktarim_eslemesi import KABLO_TURLERI, kablo_kaydi
        return [kablo_kaydi(k) for k in KABLO_TURLERI]


class CsvKampusDeposu:
    """CSV deposunun kampüs listesi: yalnız tek kampüs vardır (data/ klasörü) ve yeni kampüs
    eklenemez. Neden ayrı sınıf? API "hangi depo" sorusunu bilmeden aynı uç noktayı çağırsın;
    CSV salt okunurdur (ADR-017), ekleme açık bir SaltOkunurDepo (405) hatası verir."""

    def __init__(self, kod: str, ad: str):
        self.kod, self.ad = kod, ad

    def kampusler(self) -> list[dict[str, Any]]:
        return [{"kod": self.kod, "ad": self.ad, "aciklama": None, "sentetik": True, "surum": 1}]

    def katalog(self, kampus_kod: str) -> list[dict[str, Any]]:
        """CSV'de katalog tablosu yok: içe aktarmanın kullandığı sentetik tohum katalog (salt okunur)."""
        from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, katalog_kaydi
        if kampus_kod != self.kod:
            raise KampusBulunamadi(f"'{kampus_kod}' kodlu kampüs yok (CSV deposunda yalnız '{self.kod}' var)")
        return [katalog_kaydi(k) for k in CIHAZ_KATALOGU]

    def kablolar(self, kampus_kod: str) -> list[dict[str, Any]]:
        """CSV'de kablo tablosu yok: içe aktarmanın kullandığı sentetik tohum kablo türleri."""
        from backend.app.depo.aktarim_eslemesi import KABLO_TURLERI, kablo_kaydi
        if kampus_kod != self.kod:
            raise KampusBulunamadi(f"'{kampus_kod}' kodlu kampüs yok (CSV deposunda yalnız '{self.kod}' var)")
        return [kablo_kaydi(k) for k in KABLO_TURLERI]

    def kampus_ekle(self, kod: str, ad: str, aciklama: str | None = None) -> dict[str, Any]:
        raise SaltOkunurDepo("CSV deposu salt okunurdur (DEPO_TURU=csv); kampüs eklemek için "
                             ".env'de DEPO_TURU=sql yapın ve Docker'ı açın")
