"""Coğrafi yardımcılar: binalar arası fiber uzunluğu (kural K9).

Neden burada? K9 hesabı hem veri üreticisinde (scripts/ag_modeli_uret.py) hem
doğrulayıcıda (T14) kullanılıyor. İkisi aynı fonksiyonu çağırmazsa üretilen
uzunlukla sınanan uzunluk ayrışabilir; bu yüzden tek kaynak burasıdır.
"""
import math

DUNYA_YARICAPI_M = 6371000


def mesafe(a, b, katsayi=1.3):
    """İki bina arası tahmini fiber uzunluğu (metre, tam sayı).

    a, b: "enlem" ve "boylam" anahtarları olan sözlükler (topoloji.csv satırı;
    değerler metin olabilir, float'a çevrilir).

    Hesap: haversine ile kuş uçuşu mesafe × güzergâh katsayısı (K9, Fırat'ta 1,3).
    Neden katsayı? Kablo düz gitmez, yol ve kanal güzergâhını izler. 1,3 bir
    tasarım varsayımıdır (docs/kaynaklar.md), ölçüm değildir.

    İşlem sırası eski koddakiyle birebir aynıdır; aksi hâlde yuvarlama bir metre
    kayabilir ve T14 (K9 tutarlılığı) bozulur.
    """
    la1, lo1, la2, lo2 = map(float, (a["enlem"], a["boylam"], b["enlem"], b["boylam"]))
    R = DUNYA_YARICAPI_M
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * R * math.asin(math.sqrt(h)) * katsayi)
