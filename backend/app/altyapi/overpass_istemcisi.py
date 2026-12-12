"""Overpass API istemcisi: OSM'ye sorgu gönderir, JSON yanıtı döndürür (ADR-034, 13 Aralık).

Neden altyapi/? Dış bir sunucuya HTTP isteği bir altyapı ayrıntısıdır (veritabanı bağlantısı gibi). Sorgunun
METNİ ve yanıtın anlamı alan/osm_kampus.py'dedir; burada yalnız "gönder, bekle, yeniden dene" var. Servis bu
fonksiyonu çağırır; testler ağa çıkmaz (kayıtlı yanıt dosyası kullanılır).

Neden yeniden deneme ve birden çok sunucu? Kamusal Overpass sunucuları sık sık "dolu" (429/502/504) yanıtı verir
(12 Aralık'ta overpass-api.de ilk denemede 502 verdi, ikinci denemede çalıştı). Sunucunun kendi önerisi üstel
beklemedir: 5 sn, 10 sn, 20 sn ... Birinci sunucu tükenirse sıradakine geçilir.

Kullanım kuralları: istek başına açık bir User-Agent gönderilir (kişisel bilgi içermez); sorgu tek seferliktir,
sonuç --kaydet ile dosyaya yazılıp sonraki içe aktarmalar dosyadan yapılabilir (sunucuyu yormamak için).
"""
import time
from collections.abc import Callable, Sequence
from typing import Any

import httpx

SUNUCULAR: tuple[str, ...] = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
KULLANICI_AJANI = "kampus-agi-dijital-ikizi/0.1 (egitim projesi; OSM ice aktarma)"
GECICI_HATALAR = {429, 502, 503, 504}


class OverpassHatasi(RuntimeError):
    """Hiçbir sunucudan geçerli yanıt alınamadı. Mesaj, her sunucunun son hatasını söyler."""


def overpass_iste(sorgu: str, sunucular: Sequence[str] = SUNUCULAR, deneme: int = 3, ilk_bekleme_sn: float = 5.0,
                  zaman_asimi_sn: float = 180.0, istemci: httpx.Client | None = None,
                  bekle: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """Sorguyu gönderir; JSON yanıtı sözlük olarak döndürür.

    Her sunucuda en fazla 'deneme' kez dener; geçici hatada (GECICI_HATALAR, zaman aşımı, bağlantı hatası) üstel
    bekler. Kalıcı hata (ör. 400: sorgu yanlış) beklemeden sıradaki sunucuya geçer. istemci ve bekle testte
    değiştirilebilir (gerçek ağ ve gerçek bekleme olmadan).

    Örnek: overpass_iste('[out:json];way(438269427);out geom;')["elements"][0]["id"] → 438269427
    Hata: OverpassHatasi."""
    kendi = istemci is None
    istemci = istemci or httpx.Client(timeout=zaman_asimi_sn, headers={"User-Agent": KULLANICI_AJANI})
    hatalar: list[str] = []
    try:
        for adres in sunucular:
            bekleme = ilk_bekleme_sn
            for i in range(deneme):
                try:
                    r = istemci.post(adres, data={"data": sorgu})
                except httpx.HTTPError as h:                     # zaman aşımı, bağlantı hatası: geçici sayılır
                    son = f"{adres}: {type(h).__name__}"
                else:
                    if r.status_code == 200:
                        try:
                            veri = r.json()
                        except ValueError:
                            son = f"{adres}: yanıt JSON değil ({r.text[:80]!r})"
                        else:
                            if "elements" in veri:
                                return veri
                            son = f"{adres}: yanıtta 'elements' yok ({veri.get('remark', '')[:120]})"
                    else:
                        son = f"{adres}: HTTP {r.status_code}"
                        if r.status_code not in GECICI_HATALAR:
                            break                                # kalıcı hata: bu sunucuda tekrar denemenin anlamı yok
                if i < deneme - 1:
                    bekle(bekleme)
                    bekleme *= 2
            hatalar.append(son)
    finally:
        if kendi:
            istemci.close()
    raise OverpassHatasi("Overpass'tan yanıt alınamadı; " + "; ".join(hatalar))
