"""Testler için bellek içi yazılabilir depo (YazilabilirDepo'ya uyar). UYGULAMADA KULLANILMAZ.

Neden yalnız tests/ altında? Karar K2: uygulamada CSV salt okunur, yazma yalnız veritabanında.
Ama servis testlerinin (kurallar, önbellek temizliği, hata sıraları) Docker kapalıyken de
koşması gerekir. Bu sahte depo servisin gördüğü sözleşmeyi taklit eder; veritabanının asıl
davranışı (tek işlem, kısıtlar) ayrıca tests/depo/test_sql_deposu_yazma.py'de sınanır.
"""
from backend.app.alan.ag_modeli import AgModeli


class BellekDeposu:
    def __init__(self, binalar, cihazlar, baglantilar):
        self.model = AgModeli(list(binalar), list(cihazlar), list(baglantilar))
        self.surum = 1
        self.uygulanan: list = []

    def binalar(self):
        return self.model.binalar

    def cihazlar(self):
        return self.model.cihazlar

    def baglantilar(self):
        return self.model.baglantilar

    def bina_sekilleri(self):
        return None

    def uygula(self, degisiklikler):
        self.model = self.model.uygula(degisiklikler)
        self.uygulanan.append(list(degisiklikler))
        self.surum += 1


class BellekKampusDeposu:
    def __init__(self):
        self.liste: dict[str, dict] = {}

    def kampusler(self):
        return [self.liste[k] for k in sorted(self.liste)]

    def kampus_ekle(self, kod, ad, aciklama=None):
        from backend.app.alan.hatalar import Cakisma
        if kod in self.liste:
            raise Cakisma(f"'{kod}' kodlu kampüs zaten var")
        self.liste[kod] = {"kod": kod, "ad": ad, "aciklama": aciklama, "sentetik": True, "surum": 1}
        return self.liste[kod]
