"""Testler için bellek içi yazılabilir depo (YazilabilirDepo'ya uyar). UYGULAMADA KULLANILMAZ.

Neden yalnız tests/ altında? Karar H2-K2: uygulamada CSV salt okunur, yazma yalnız veritabanında.
Ama servis testlerinin (kurallar, önbellek temizliği, hata sıraları) Docker kapalıyken de
koşması gerekir. Bu sahte depo servisin gördüğü sözleşmeyi taklit eder; veritabanının asıl
davranışı (tek işlem, kısıtlar) ayrıca tests/depo/test_sql_deposu_yazma.py'de sınanır.
"""
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.depo.aktarim_eslemesi import CIHAZ_KATALOGU, KABLO_TURLERI, kablo_kaydi, katalog_kaydi


class BellekDeposu:
    """ayar verilince model hesaplanan bina sütunlarını uygula'da yeniler; SqlDeposu'nun okumada
    hesaplamasının bellekteki karşılığı (yalnız kullanıcı/kat sütunu olan satırlar için)."""

    def __init__(self, binalar, cihazlar, baglantilar, ayar=None, elle=None):
        self._ayar = ayar or KampusAyarlari()
        self._elle = dict(elle or {})
        self._katalog = tuple(katalog_kaydi(k) for k in CIHAZ_KATALOGU)   # sentetik tohum
        self._kablolar = tuple(kablo_kaydi(k) for k in KABLO_TURLERI)
        self.model = AgModeli(list(binalar), list(cihazlar), list(baglantilar), self._ayar, self._elle,
                              self._katalog, kablolar=self._kablolar)
        self.surum = 1
        self.kararlar: dict[str, str] = {}
        self.uygulanan: list = []

    def ayarlar(self):
        return self._ayar

    def katalog(self):
        return list(self._katalog)

    def cihaz_modelleri(self):
        return dict(self.model.cihaz_modelleri)

    def kablolar(self):
        return list(self._kablolar)

    def elle_degerler(self):
        return {k: v for k, v in self._elle.items() if self.model.bul("bina", k)}

    def binalar(self):
        return self.model.binalar

    def cihazlar(self):
        return self.model.cihazlar

    def baglantilar(self):
        return self.model.baglantilar

    def bina_sekilleri(self):
        return None

    def sinir(self):
        return None

    def zemin(self):
        return None

    def eslesme_kararlari(self):
        return dict(self.kararlar)

    def eslesme_karari_yaz(self, kod, karar):
        self.kararlar.pop(kod, None)
        if karar is not None:
            self.kararlar[kod] = karar

    def eslesme_oncesi(self):
        return {b["kod"]: b["eslesme_oncesi"] for b in self.model.binalar if "eslesme_oncesi" in b}

    def uygula(self, degisiklikler):
        self.model = self.model.uygula(degisiklikler)
        self.uygulanan.append(list(degisiklikler))
        self.surum += 1

    def katalog_ekle(self, kayit):
        """Kampüse özel model (ADR-033); sürüm artmaz (SqlDeposu.katalog_ekle gibi)."""
        from dataclasses import replace
        self._katalog = (*self._katalog, dict(kayit))
        self.model = replace(self.model, katalog=self._katalog)
        return dict(kayit)


class BellekKampusDeposu:
    def __init__(self):
        self.liste: dict[str, dict] = {}

    def kampusler(self):
        return [self.liste[k] for k in sorted(self.liste)]

    def katalog(self, kampus_kod):
        return [katalog_kaydi(k) for k in CIHAZ_KATALOGU]

    def kablolar(self, kampus_kod):
        from backend.app.depo.aktarim_eslemesi import KABLO_TURLERI, kablo_kaydi
        return [kablo_kaydi(k) for k in KABLO_TURLERI]

    def kampus_ekle(self, kod, ad, aciklama=None):
        from backend.app.alan.hatalar import Cakisma
        if kod in self.liste:
            raise Cakisma(f"'{kod}' kodlu kampüs zaten var")
        self.liste[kod] = {"kod": kod, "ad": ad, "aciklama": aciklama, "sentetik": True, "surum": 1}
        return self.liste[kod]
