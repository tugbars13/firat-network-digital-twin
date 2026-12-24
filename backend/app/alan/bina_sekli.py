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

# Bir katın yüksekliği (m): 3B'de bina yüksekliği = kat × 3,5 (Fırat verisiyle aynı oran: BIDB 3 kat = 10,5 m;
# frontend alan/bina_kutusu.js: KAT_YUKSEKLIGI_M aynı değer). Tasarım varsayımı.
KAT_YUKSEKLIGI_M = 3.5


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


def sekli_yukselt(sekil: dict[str, Any] | None, eski_kat: int, yeni_kat: int) -> dict[str, Any] | None:
    """Kat sayısı değişince şeklin yüksekliklerini aynı oranda ölçekler; YENİ sözlük döndürür (13 Aralık, ADR-034).

    Neden? Yükseklik şekilde saklanır (properties.yukseklik_m, parcalar[*].yukseklik_m). OSM'den gelen binanın katı
    tasarım varsayımıdır (2); ağ yöneticisi gerçek katı girince 3B'de bina da o kadar yükselmeli, yoksa üç görünüm
    farklı şey söylerdi. Neden oranla (kat × 3,5 yerine)? Temsilî şablonlarda parçaların yüksekliği farklıdır
    (kademeli blok, cam bağlantı); oran, parçalar arasındaki farkı korur. properties.kat da yeni değer olur.

    Örnek: 2 kat, yükseklik 7 m → sekli_yukselt(sekil, 2, 5) → yükseklik 17,5 m, kat 5.
    Şekilsiz bina (None) ya da kat değişmediyse girdi aynen döner."""
    if sekil is None or eski_kat == yeni_kat or eski_kat < 1:
        return sekil
    oran = yeni_kat / eski_kat
    yeni = copy.deepcopy(sekil)
    ozellik = yeni.get("properties") or {}
    if isinstance(ozellik.get("yukseklik_m"), (int, float)):
        ozellik["yukseklik_m"] = round(ozellik["yukseklik_m"] * oran, 2)
    for parca in ozellik.get("parcalar") or []:
        if isinstance(parca.get("yukseklik_m"), (int, float)):
            parca["yukseklik_m"] = round(parca["yukseklik_m"] * oran, 2)
    if "kat" in ozellik:
        ozellik["kat"] = yeni_kat
    return yeni


def sekli_adlandir(sekil: dict[str, Any] | None, kod: str, ad: str) -> dict[str, Any] | None:
    """Şeklin kod ve ad özelliklerini binanınkiyle aynı yapar; YENİ sözlük döndürür (ADR-038).
    Neden? Harita ve 3B şekli binaya properties.kod ile bağlar; eşleşmede kod değişince (B177 → VET) şekil eski kodla
    kalsaydı bina şekilsiz görünürdü. Şekilsiz bina: None."""
    if sekil is None:
        return None
    return {**sekil, "properties": {**(sekil.get("properties") or {}), "kod": kod, "ad": ad}}
