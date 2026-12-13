"""Ağ kapsamı: binanın ağ tasarımına (ve analizlere) dahil olup olmadığı (ADR-035, 13 Aralık).

Neden var? Kampüs açık harita verisinden (OSM, Overture) kurulunca sınır içindeki BÜTÜN binalar sisteme girer: Fırat'ta
327 bina, çoğu trafo, depo, lojman. Ağ ise yalnız bazı binalara kurulur. Kapsam dışı bir binanın cihazı olmadığı için
her biri K2 ("her katta AP") ve K5 ("her katta switch") uyarısı alır, analiz panosunda "bina hattı yok" satırı olurdu:
gerçek sorunlar 600 uyarının arasında kaybolurdu. Kural: kapsam dışı bina analiz uyarılarına (SPOF, yedeksiz bina,
K2, K5, K7, 20:1, özet sayaçları, kapasite tablosu) GİRMEZ ve ona cihaz eklenemez (KapsamDisiBinadaCihaz, 422).

Saklama: bina tablosunda 'ag_kapsaminda' sütunu (göç 0006, varsayılan true). Satırda bu sütun yoksa (Fırat'ın
topoloji.csv'si, API'den boş kurulan kampüs) bina KAPSAMDA sayılır: eski davranış aynen sürer (golden master).
"""
from collections.abc import Iterable
from typing import Any

Satir = dict[str, Any]


def kapsamda_mi(bina: Satir) -> bool:
    """Bina ağ kapsamında mı? Yalnız açıkça 'False' yazan satır kapsam dışıdır; sütun yoksa ya da boşsa kapsamda.

    Örnek: kapsamda_mi({"kod": "MUH"}) → True;  kapsamda_mi({"kod": "B012", "ag_kapsaminda": "False"}) → False"""
    deger = bina.get("ag_kapsaminda", True)
    return not (deger is False or str(deger).strip().lower() in ("false", "0", "hayır"))


def kapsam_disi_kodlar(binalar: Iterable[Satir]) -> frozenset[str]:
    """Kapsam dışı binaların kodları."""
    return frozenset(b["kod"] for b in binalar if not kapsamda_mi(b))
