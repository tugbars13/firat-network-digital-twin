"""Overture Maps istemcisi: bir kutudaki binaları ve yerleri indirip GeoJSON olarak kaydeder (ADR-035, 13 Aralık).

Neden altyapi/? Dış bir veri deposundan (Overture'ın S3'teki GeoParquet dosyaları) okumak bir altyapı ayrıntısıdır
(Overpass istemcisi gibi). Verinin anlamı (hangi bina alınır, ad nereden gelir) alan/overture_kampus.py'dedir.

Neden overturemaps kütüphanesi (DuckDB değil)? Overture'ın resmî Python aracıdır: en güncel sürümü kendi kataloğundan
(STAC) bulur, yalnız kutuya düşen parquet parçalarını okur ve komut satırındaki "overturemaps download" ile aynı GeoJSON'u
yazar (aynı kod: record_batch_reader + get_writer). DuckDB ile S3 yollarını ve şema sürümünü biz yazmak zorunda kalırdık,
eklentileri (httpfs, spatial) de çalışırken ayrıca inerdi. Bedeli: pyarrow ile birlikte ≈40 MB. İsteğe bağlıdır
(backend/requirements-overture.txt): yalnız --indir kullanır; kayıtlı dosyayla içe aktarma (--dosya), API ve testler bu
pakete ihtiyaç duymaz (içe aktarma fonksiyonun içinde yapılır).

macOS notu: python.org'dan kurulan Python sertifika deposunu kendiliğinden görmez; katalog isteği "CERTIFICATE_VERIFY_FAILED"
verir (13 Aralık). SSL_CERT_FILE tanımlı değilse certifi'nin sertifika dosyası kullanılır (certifi httpx ile gelir).
"""
import json
import os
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

DOSYALAR = {"building": "binalar.geojson", "place": "yerler.geojson"}
KAYNAK_DOSYASI = "kaynak.json"

Kutu = tuple[float, float, float, float]          # (batı, güney, doğu, kuzey) = (min boylam, min enlem, …)
Indirici = Callable[[str, Kutu, str, Path], None]


class OvertureHatasi(RuntimeError):
    """Overture'dan veri alınamadı (paket kurulu değil, ağ hatası, sürüm yok)."""


def _kutuphane():
    try:
        import overturemaps.core as cekirdek
        from overturemaps.writers import copy, get_writer
    except ImportError:
        raise OvertureHatasi("overturemaps paketi kurulu değil: pip install -r backend/requirements-overture.txt") from None
    if not os.environ.get("SSL_CERT_FILE"):
        try:
            import certifi
            os.environ["SSL_CERT_FILE"] = certifi.where()
        except ImportError:
            pass
    return cekirdek, copy, get_writer


def en_guncel_surum() -> str:
    """Overture kataloğundaki en güncel sürüm, ör. '2026-11-18.0'."""
    cekirdek, _, _ = _kutuphane()
    try:
        return cekirdek.get_latest_release()
    except Exception as h:                                  # kütüphane genel Exception fırlatıyor
        raise OvertureHatasi(f"Overture sürüm kataloğu okunamadı: {h}") from None


def _kutuphane_ile_indir(tur: str, kutu: Kutu, surum: str, hedef: Path) -> None:
    """'overturemaps download -f geojson' ile aynı iş: kutudaki kayıtlar → GeoJSON dosyası."""
    cekirdek, copy, get_writer = _kutuphane()
    try:
        okuyucu = cekirdek.record_batch_reader(tur, kutu, surum)
        if okuyucu is None:
            raise OvertureHatasi(f"Overture {surum} '{tur}' verisi okunamadı")
        with get_writer("geojson", str(hedef), schema=okuyucu.schema) as yazici:
            copy(okuyucu, yazici)
    except OvertureHatasi:
        raise
    except Exception as h:
        raise OvertureHatasi(f"Overture {surum} '{tur}' indirilemedi: {type(h).__name__}: {h}") from None


def overture_indir(kutu: Kutu, klasor: Path, surum: str | None = None, sinir: str = "",
                   indirici: Indirici | None = None) -> dict:
    """Kutudaki binaları ve yerleri 'klasor'e indirir; kaynak.json'u yazar ve içeriğini döndürür.

    Klasör yoksa oluşturulur; içinde bu dosyalardan biri varsa üstüne yazılmaz (OvertureHatasi): kayıtlı bir veri
    yanlışlıkla değişmesin. indirici testte değiştirilir (ağa çıkmadan).
    Örnek: overture_indir((39.17, 38.67, 39.21, 38.70), Path("veri/firat"))["surum"] → "2026-11-18.0" """
    klasor = Path(klasor)
    var = [ad for ad in (*DOSYALAR.values(), KAYNAK_DOSYASI) if (klasor / ad).exists()]
    if var:
        raise OvertureHatasi(f"{klasor} içinde zaten {', '.join(var)} var; boş bir klasör verin")
    klasor.mkdir(parents=True, exist_ok=True)
    surum = surum or en_guncel_surum()
    indir = indirici or _kutuphane_ile_indir
    for tur, ad in DOSYALAR.items():
        indir(tur, kutu, surum, klasor / ad)
    kaynak = {"surum": surum, "sinir": sinir, "bbox": list(kutu),
              "indirme": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "arac": "overturemaps (geojson)"}
    (klasor / KAYNAK_DOSYASI).write_text(json.dumps(kaynak, ensure_ascii=False, indent=1), encoding="utf-8")
    return kaynak
