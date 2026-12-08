"""Bina taban şeklinin taşımada kaydırılması (ADR-029, H3 P5a).

Neden var? Bina şekli (GeoJSON Feature) mutlak boylam/enlem köşeleriyle saklanır. Bina taşınınca
(PATCH enlem/boylam) şekil yerinde kalsaydı 3B'de bina eski yerinde görünürdü; Harita, Mantıksal ve 3B
aynı veriyi göstermeli. Bu yüzden şekil, binanın noktası ne kadar kaydıysa (Δenlem, Δboylam) aynen o
kadar ötelenir: biçim, yön, köşe sayısı ve alan aynı kalır.

Neden alan/'da ve saf? "Taşınan binanın şekli de taşınır" bir ağ modeli kuralıdır; veritabanı bilmeden
küçük bir şekille test edilir (tests/alan/test_bina_sekli.py). Depo (SqlDeposu) bunu bina güncellemesiyle
aynı işlemde uygular; taşımada kablo türünün yenilenmesiyle aynı yol (ADR-022/023).

Seçenekler (ADR-029): (a) ötele [seçildi]; (b) şekli sil, kutuya düşür (gerçek OSM şekli kaybolurdu);
(c) dokunma (bina eski yerinde çizilirdi). Bedeli: döndürme yok, bina yönü aynı kalır.
"""
import copy
from typing import Any


def _nokta_mi(x: Any) -> bool:
    """GeoJSON konumu: [boylam, enlem] (isteğe bağlı üçüncü değer: yükseklik)."""
    return (isinstance(x, list) and 2 <= len(x) <= 3
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in x))


def _otele(x: Any, d_enlem: float, d_boylam: float) -> Any:
    """İç içe koordinat listesini (halka, poligon, çoklu poligon) yerinde öteler.
    Neden özyinelemeli? Polygon, MultiPolygon ve 'parcalar' içindeki halkalar farklı derinliktedir;
    hepsi en altta [boylam, enlem] noktasına iner. Tek fonksiyon her derinliği kapsar."""
    if _nokta_mi(x):
        x[0] += d_boylam                     # GeoJSON sırası: önce boylam (x), sonra enlem (y)
        x[1] += d_enlem
    elif isinstance(x, list):
        for alt in x:
            _otele(alt, d_enlem, d_boylam)
    return x


def sekli_kaydir(sekil: dict[str, Any] | None, d_enlem: float, d_boylam: float) -> dict[str, Any] | None:
    """Şekli (GeoJSON Feature) Δenlem/Δboylam kadar öteler; YENİ bir sözlük döndürür (girdi değişmez).

    Kaydırılanlar: geometry.coordinates (Harita/GeoJSON) ve properties.parcalar[*] içindeki d_poligon ve
    delik halkaları (3B görünüm bunlardan çizer). Diğer özellikler (kod, ad, kaynak, şablon, kat, yükseklik)
    aynen kalır: taşınan OSM binasında kaynak "OpenStreetMap" olarak korunur, atıf görünür kalır.
    Şekilsiz bina (None) için None döner: taşımada yalnız nokta değişir.

    Örnek: sekli_kaydir({"type": "Feature", "geometry": {"type": "Polygon",
                         "coordinates": [[[39.0, 38.0], [39.1, 38.0], [39.1, 38.1], [39.0, 38.0]]]}, ...},
                        d_enlem=0.002, d_boylam=0.003)
           → köşeler [39.003, 38.002], [39.103, 38.002], ...
    """
    if sekil is None:
        return None
    yeni = copy.deepcopy(sekil)              # JSONB nesnesi yerinde değişmesin (SQLAlchemy değişikliği görmezdi)
    geometri = yeni.get("geometry") or {}
    _otele(geometri.get("coordinates"), d_enlem, d_boylam)
    for parca in (yeni.get("properties") or {}).get("parcalar") or []:
        for anahtar in ("d_poligon", "delik"):
            _otele(parca.get(anahtar), d_enlem, d_boylam)
    return yeni
