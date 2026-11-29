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
