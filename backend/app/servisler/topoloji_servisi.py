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
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from threading import Lock
from typing import Any

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.bina_degisiklikleri import bina_baglilari, k9_degisiklikleri, silme_degisiklikleri
from backend.app.alan.depo_arayuzu import KampusDeposu, Satir, VarlikDegisikligi, YazilabilirDepo
from backend.app.alan.fark import Degisiklik, KodYok, KodZatenVar
from backend.app.alan.hatalar import Cakisma, GecersizIstek, KayitBulunamadi, SaltOkunurDepo
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, Bulgu, Kural, Seviye, yeni_bulgular
from backend.app.servisler.kampus_servisi import KampusOnbellegi, bina_gorunumu

# Bir isteği, o anki "önce" modeline bakarak değişiklik listesine çeviren fonksiyon (kilit içinde çağrılır)
ListeUretici = Callable[[AgModeli], list[VarlikDegisikligi]]
# Başarılı yazmadan sonra yanıttaki "kayit"ı "sonra" modelinden kuran fonksiyon
KayitUretici = Callable[[AgModeli], dict[str, Any] | None]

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
        """Değişiklik listesini denetler ve kaydeder (UC-16/17/18'in ortak yolu).

        Örnek: servis.degisiklikleri_isle("firat", [("baglanti", Degisiklik("sil", "L0047", None))])
               → YazmaSonucu(uyarilar=[...yeni SPOF/izole cihaz...], ozet={"once": {...}, "sonra": {...}})
        Hatalar: KampusBulunamadi (404), SaltOkunurDepo (405), GecersizIstek (422), Cakisma (409).
        """
        liste = list(degisiklikler)
        return self._isle(kampus_kod, lambda ag: liste)

    def _isle(self, kampus_kod: str, uret: ListeUretici, kayit: KayitUretici | None = None) -> YazmaSonucu:
        """Boru hattının kendisi (yukarıdaki 1–7). Liste, kilit içinde "önce" modeline bakılarak üretilir.
        Neden fonksiyon alıyor? Bina silme (bağlı cihazlar) ve taşıma (K9 uzunlukları) listesi mevcut
        modele bağlıdır; liste kilidin dışında üretilseydi arada yapılan bir yazma onu bayatlatabilirdi."""
        with _YAZMA_KILIDI:
            m = self.onbellek.getir(kampus_kod)
            if not isinstance(m.depo, YazilabilirDepo):
                raise SaltOkunurDepo("Bu kampüsün verisi salt okunur bir depodan geliyor (DEPO_TURU=csv); "
                                     "değişiklik için .env'de DEPO_TURU=sql yapın ve Docker'ı açın")
            once = m.ag
            degisiklikler = uret(once)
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
            return YazmaSonucu(kayit=kayit(sonra) if kayit else None,
                               uyarilar=[b for b in bulgular if not b.seviye.hata_mi],
                               ozet={"once": once.ozet, "sonra": sonra.ozet})

    # --- bina (UC-16) ---------------------------------------------------------------------------

    def bina_ekle(self, kampus_kod: str, satir: Satir) -> YazmaSonucu:
        """Yeni bina. satir: saklanan sütunlar, CSV metni olarak (kod, ad, tur, kat, kullanici, enlem,
        boylam, kritik, bolge, yerleske, konum_kaynagi). Kod varsa 409; ikinci veri merkezi 409.
        Yeni bina boştur: yanıtta K2/K5 (AP/switch önerinin altında) ve gerekiyorsa K7 uyarısı döner.

        Örnek: servis.bina_ekle("ornek-b", {"kod": "SPR", "ad": "Spor salonu", "kat": "2", ...})
               → kayit = {"kod": "SPR", ..., "ap_onerilen": 4, "sw_onerilen": 2}
        """
        return self._isle(kampus_kod, lambda ag: [("bina", Degisiklik("ekle", satir["kod"], dict(satir)))],
                          lambda sonra: bina_kaydi(sonra, satir["kod"]))

    def bina_guncelle(self, kampus_kod: str, kod: str, alanlar: Satir) -> YazmaSonucu:
        """Binanın verilen alanlarını değiştirir (kod değişmez). Bina yoksa 404.
        Konum (enlem/boylam) değişirse binalar arası hatların uzunluğu K9 ile AYNI listede yenilenir:
        bina ve hatlar birlikte yazılır ya da hiçbiri (ADR-017)."""
        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            eski = _bina_var_mi(ag, kod)
            liste: list[VarlikDegisikligi] = [("bina", Degisiklik("guncelle", kod, dict(alanlar)))]
            if alanlar.keys() & {"enlem", "boylam"}:
                liste += k9_degisiklikleri(ag, kod, {**eski, **alanlar}, ag.kural_ayari.guzergah_katsayisi)
            return liste
        return self._isle(kampus_kod, uret, lambda sonra: bina_kaydi(sonra, kod))

    def bina_sil(self, kampus_kod: str, kod: str, zincir: bool = False) -> YazmaSonucu:
        """Binayı siler. Bina yoksa 404.
        Binada cihaz varsa (karar 7): zincir=False → 409 + silinecek cihaz ve bağlantıların listesi
        (ayrinti); arayüz bununla onay ister. zincir=True → bağlantılar, cihazlar ve bina tek işlemde silinir.
        Yanıttaki uyarılar silmenin sonuçlarıdır (ör. başka binaların hattı gittiyse K7, SPOF özeti)."""
        silinen: dict[str, Any] = {}

        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            _bina_var_mi(ag, kod)
            cihazlar, baglantilar = bina_baglilari(ag, kod)
            if cihazlar and not zincir:
                raise Cakisma(f"'{kod}' binasında {len(cihazlar)} cihaz ve bunlara bağlı {len(baglantilar)} "
                              "bağlantı var; hepsini birlikte silmek için isteği ?zincir=true ile tekrarlayın",
                              ayrinti={"cihazlar": cihazlar, "baglantilar": baglantilar})
            silinen.update(bina=kod, cihazlar=cihazlar, baglantilar=baglantilar)
            return silme_degisiklikleri(kod, cihazlar, baglantilar)
        return self._isle(kampus_kod, uret, lambda sonra: {"silinen": silinen})


def _bina_var_mi(ag: AgModeli, kod: str) -> Satir:
    bina = ag.bul("bina", kod)
    if bina is None:
        raise KayitBulunamadi(f"Bina '{kod}' bu kampüste yok")
    return bina


def bina_kaydi(ag: AgModeli, kod: str) -> dict[str, Any]:
    """Yanıttaki bina kaydı: okuma API'sindeki görünüm (GET /binalar ile aynı alanlar) + kritik,
    veri merkezi mi, K2/K5 önerisi (ap_onerilen, sw_onerilen; ADR-019). "sonra" modelinden kurulur;
    satırlar uygula'da yenilendiği için kaydettikten sonra okunacak değerle aynıdır."""
    satir = ag.bul("bina", kod)
    h = ag.bina_hesabi.get(kod, {})
    return {**bina_gorunumu(satir), "kritik": str(satir.get("kritik")) == "True",
            "veri_merkezi": kod == ag.veri_merkezi,
            "ap_onerilen": h.get("ap_onerilen"), "sw_onerilen": h.get("sw_onerilen")}
