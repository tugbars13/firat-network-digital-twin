"""Alan hataları: yazma ve okuma işlerinin "neden olmadı?" cevapları.

Neden alan/'da ve neden HTTP kodu yok? Servis ve depo bu istisnaları fırlatır; API'nin tek işi
onları HTTP yanıtına çevirmektir (main.py). Böylece aynı servis komut satırından ya da testten
çağrıldığında da anlamlı hata verir, FastAPI'yi bilmez (ADR-003, ADR-018).

Eşleme (karar H2-K10, 1 Aralık 2026):
    KayitBulunamadi → 404  adresteki kayıt yok (kampüs, bina, cihaz, bağlantı)
    GecersizIstek   → 422  istek gövdesi tek başına geçersiz (tür, aralık, boş alan, başka kampüsün ucu)
    Cakisma         → 409  mevcut durumla çakışma (kod/IP zaten var, dolu port, yinelenen kablo,
                           onay gerektiren silme)
    SaltOkunurDepo  → 405  veri salt okunur bir depodan geliyor (DEPO_TURU=csv)
    KorunanKampus   → 403  kampüs korunuyor: örnek kampüse yazılmaz (ADR-031, KORUNAN_KAMPUSLER)
"""
from typing import Any


class AlanHatasi(Exception):
    """Bütün alan hatalarının atası. mesaj: kullanıcıya gösterilecek Türkçe açıklama.
    hatalar: kural bulguları (alan/kurallar.py: Bulgu), ayrinti: ek bilgi (ör. silinecek cihazlar)."""

    def __init__(self, mesaj: str, *, hatalar: list[Any] | None = None, ayrinti: dict[str, Any] | None = None):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.hatalar = list(hatalar or [])
        self.ayrinti = dict(ayrinti or {})


class KayitBulunamadi(AlanHatasi, LookupError):
    """Adreste istenen kayıt yok. LookupError'dan da türer: 'bulunamadı' anlamı Python'da böyledir."""


class KampusBulunamadi(KayitBulunamadi):
    """İstenen kodda kampüs yok. İki depo da (CSV, SQL) aynı istisnayı fırlatır (ADR-008)."""


class GecersizIstek(AlanHatasi, ValueError):
    """İstek, mevcut duruma bakmadan da geçersiz (ör. kendine bağlantı, başka kampüsün cihazı)."""


class Cakisma(AlanHatasi):
    """İstek kendi başına doğru ama mevcut durumla çakışıyor (ör. kod zaten var, port dolu)."""


class SaltOkunurDepo(AlanHatasi):
    """Yazma istendi ama depo yazmayı desteklemiyor (CsvDeposu; ADR-017)."""


class KorunanKampus(AlanHatasi):
    """Yazma istendi ama kampüs korunuyor (alan/kampus_korumasi.py, ADR-031). 405'ten farkı: depo yazabilir,
    yasak bu kampüse özeldir; 403 "istek anlaşıldı ama izin yok" demektir."""
