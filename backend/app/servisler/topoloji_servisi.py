"""Topoloji yazma servisi: kampüs ekle; bina/cihaz/bağlantı değişikliklerini denetleyip kaydet.

Neden servis katmanında? Bir yazma birkaç parçanın iş birliğidir: önbellekten model (servisler),
modele değişikliği uygulama ve kurallar (alan), kalıcı kayıt (depo). Bunları bir iş akışında
birleştiren yer burasıdır; API yalnız isteği değişiklik listesine çevirip bunu çağırır (ADR-003).

Boru hattı (degisiklikleri_isle):
    1. önbellekten kampüs modeli ("önce")         5. HATA varsa → GecersizIstek (422) / Cakisma (409);
    2. depo yazılabilir mi? değilse 405              hiçbir şey yazılmaz
    3. sonra = önce.uygula(liste)  (bellekte)     6. depo.uygula(liste)  (tek işlem, surum + 1)
    4. kurallar: yalnız YENİ bulgular (K9)        7. önbelleği temizle; yanıt: uyarılar + önce/sonra özeti

H4 (taslak) köprüsü: 6. adım "taslak_degisiklik'e yaz" ile değişir, gerisi aynı kalır (ADR-017).

Kilit: uvicorn istekleri iş parçacıklarında çalıştırır. İki yazma aynı "önce" modelini görüp
birbirinin kuralını atlamasın diye yazmalar sırayla yapılır. Tek kullanıcılı bir araç için
yeterli ve basit; çok kullanıcıda kampus.surum ile iyimser kilit gerekir (H4'te taslak için gelecek).
"""
from collections.abc import Sequence
from dataclasses import dataclass, field
from threading import Lock
from typing import Any

from backend.app.alan.depo_arayuzu import KampusDeposu, VarlikDegisikligi, YazilabilirDepo
from backend.app.alan.fark import KodYok, KodZatenVar
from backend.app.alan.hatalar import Cakisma, GecersizIstek, KayitBulunamadi, SaltOkunurDepo
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, Bulgu, Kural, Seviye, yeni_bulgular
from backend.app.servisler.kampus_servisi import KampusOnbellegi

_YAZMA_KILIDI = Lock()   # modül düzeyinde: servis nesnesi istek başına kurulur, kilit herkes için tek


@dataclass
class YazmaSonucu:
    """Başarılı bir yazmanın sonucu (plan bölüm 5: {kayit, hatalar, uyarilar, ozet}).
    hatalar başarılı yazmada hep boştur; hata varsa sonuç değil istisna döner."""
    kayit: dict[str, Any] | None = None
    uyarilar: list[Bulgu] = field(default_factory=list)
    ozet: dict[str, Any] | None = None       # {"once": {...}, "sonra": {...}}


class TopolojiServisi:
    """Yazma işleri. Bağımlılıklar dışarıdan verilir (DI): testte sahte depo ve kısa kural listesi.

    onbellek      : kampüs modelleri (okuma API'siyle aynı önbellek; yazınca temizlenir)
    kampus_deposu : kampüs listesi/ekleme (SqlKampusDeposu ya da CsvKampusDeposu)
    kurallar      : Strategy listesi (varsayılan alan/kurallar.py: VARSAYILAN_KURALLAR)
    """

    def __init__(self, onbellek: KampusOnbellegi, kampus_deposu: KampusDeposu,
                 kurallar: Sequence[Kural] = VARSAYILAN_KURALLAR):
        self.onbellek = onbellek
        self.kampus_deposu = kampus_deposu
        self.kurallar = tuple(kurallar)

    # --- kampüs (UC-15) ---------------------------------------------------------------------

    def kampusleri_listele(self) -> list[dict[str, Any]]:
        return self.kampus_deposu.kampusler()

    def kampus_ekle(self, kod: str, ad: str, aciklama: str | None = None) -> YazmaSonucu:
        """Boş kampüs ekler. Kod varsa Cakisma (409); CSV deposunda SaltOkunurDepo (405)."""
        with _YAZMA_KILIDI:
            kayit = self.kampus_deposu.kampus_ekle(kod, ad, aciklama)
            self.onbellek.temizle(kod)
        return YazmaSonucu(kayit=kayit)

    # --- topoloji değişikliği (UC-16/17/18'in ortak yolu) --------------------------------------

    def degisiklikleri_isle(self, kampus_kod: str, degisiklikler: Sequence[VarlikDegisikligi]) -> YazmaSonucu:
        """Değişiklik listesini denetler ve kaydeder. Parça 2–4'teki bina/cihaz/bağlantı işlemleri
        isteği bir listeye çevirip bunu çağırır.

        Örnek: servis.degisiklikleri_isle("firat", [("baglanti", Degisiklik("sil", "L0047", None))])
               → YazmaSonucu(uyarilar=[...yeni SPOF/izole cihaz...], ozet={"once": {...}, "sonra": {...}})
        Hatalar: KampusBulunamadi (404), SaltOkunurDepo (405), GecersizIstek (422), Cakisma (409).
        """
        with _YAZMA_KILIDI:
            m = self.onbellek.getir(kampus_kod)
            if not isinstance(m.depo, YazilabilirDepo):
                raise SaltOkunurDepo("Bu kampüsün verisi salt okunur bir depodan geliyor (DEPO_TURU=csv); "
                                     "değişiklik için .env'de DEPO_TURU=sql yapın ve Docker'ı açın")
            once = m.ag
            try:
                sonra = once.uygula(degisiklikler)
            except KodZatenVar as h:
                raise Cakisma(str(h)) from None
            except KodYok as h:
                raise KayitBulunamadi(str(h)) from None
            bulgular = yeni_bulgular(self.kurallar, once, sonra, degisiklikler)
            hatalar = [b for b in bulgular if b.seviye.hata_mi]
            if any(b.seviye is Seviye.GECERSIZ for b in hatalar):
                raise GecersizIstek("Değişiklik geçersiz; hiçbir şey kaydedilmedi", hatalar=hatalar)
            if hatalar:
                raise Cakisma("Değişiklik mevcut durumla çakışıyor; hiçbir şey kaydedilmedi", hatalar=hatalar)
            m.depo.uygula(degisiklikler)
            self.onbellek.temizle(kampus_kod)
            return YazmaSonucu(uyarilar=[b for b in bulgular if not b.seviye.hata_mi],
                               ozet={"once": once.ozet, "sonra": sonra.ozet})
