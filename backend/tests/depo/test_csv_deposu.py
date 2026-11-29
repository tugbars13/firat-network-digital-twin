"""depo/csv_deposu.py: CSV okuma, Senaryo B klasör ayrımı, arayüze uygunluk."""
import json
from pathlib import Path

from backend.app.alan.depo_arayuzu import DepoArayuzu
from backend.app.depo.csv_deposu import CsvDeposu

KOK = Path(__file__).resolve().parents[3]


def yaz(klasor: Path, ad: str, satirlar: list[str]):
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / ad).write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def kucuk_kampus(kok: Path):
    yaz(kok, "topoloji.csv", ["kod,ad,enlem,boylam", "AAA,Bina A,38.1,39.1", "BBB,Bina Ç,38.2,39.2"])
    yaz(kok, "devices.csv", ["device_id,device_type,building_id", "AAA-CS01,CORE,AAA"])
    yaz(kok, "links.csv", ["link_id,source_device,target_device", "L1,AAA-CS01,AAA-CS01"])


def test_dosyalari_metin_sozluk_olarak_okur(tmp_path):
    kucuk_kampus(tmp_path)
    d = CsvDeposu(tmp_path)
    assert d.binalar() == [{"kod": "AAA", "ad": "Bina A", "enlem": "38.1", "boylam": "39.1"},
                           {"kod": "BBB", "ad": "Bina Ç", "enlem": "38.2", "boylam": "39.2"}]   # UTF-8 (Ç)
    assert d.cihazlar()[0]["device_id"] == "AAA-CS01"
    assert d.baglantilar()[0]["link_id"] == "L1"


def test_bina_klasoru_ayri_verilebilir(tmp_path):
    # Senaryo B gibi: cihaz/bağlantı alt klasörde, binalar ana klasörde
    kucuk_kampus(tmp_path)
    alt = tmp_path / "senaryo"
    yaz(alt, "devices.csv", ["device_id,device_type,building_id", "BBB-CS01,CORE,BBB"])
    yaz(alt, "links.csv", ["link_id,source_device,target_device"])
    d = CsvDeposu(alt, bina_klasoru=tmp_path)
    assert len(d.binalar()) == 2
    assert d.cihazlar()[0]["device_id"] == "BBB-CS01" and d.baglantilar() == []


def test_sekil_dosyasi_yoksa_none(tmp_path):
    kucuk_kampus(tmp_path)
    assert CsvDeposu(tmp_path).bina_sekilleri() is None


def test_sekil_dosyasi_okunur(tmp_path):
    kucuk_kampus(tmp_path)
    (tmp_path / "bina_sekilleri.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
    assert CsvDeposu(tmp_path).bina_sekilleri()["type"] == "FeatureCollection"


def test_depo_arayuzune_uyar():
    assert isinstance(CsvDeposu(KOK / "data"), DepoArayuzu)


def test_firat_verisi_sayilari():
    """REG: Fırat örnek kampüsü 20 bina, 733 cihaz, 763 bağlantı; Senaryo B de 733/763."""
    d = CsvDeposu(KOK / "data")
    assert (len(d.binalar()), len(d.cihazlar()), len(d.baglantilar())) == (20, 733, 763)
    b = CsvDeposu(KOK / "data" / "senaryo_b", bina_klasoru=KOK / "data")
    assert (len(b.binalar()), len(b.cihazlar()), len(b.baglantilar())) == (20, 733, 763)
