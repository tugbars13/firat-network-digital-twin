"""Topoloji yazma servisi: kampüs ekle; bina/cihaz/bağlantı değişikliklerini denetleyip kaydet.

Neden servis katmanında? Bir yazma birkaç parçanın iş birliğidir: önbellekten model (servisler),
modele değişikliği uygulama ve kurallar (alan), kalıcı kayıt (depo). Bunları bir iş akışında
birleştiren yer burasıdır; API yalnız isteği değişiklik listesine çevirip bunu çağırır (ADR-003).

Boru hattı (degisiklikleri_isle):
    0. kampüs korunuyorsa 403 (ADR-031)
    1. önbellekten kampüs modeli ("önce")         5. HATA varsa → GecersizIstek (422) / Cakisma (409);
    2. depo yazılabilir mi? değilse 405              hiçbir şey yazılmaz
    3. sonra = önce.uygula(liste)  (bellekte)     6. depo.uygula(liste)  (tek işlem, surum + 1)
    4. kurallar: yalnız YENİ bulgular (H2-K9)        7. önbelleği temizle; yanıt: uyarılar + önce/sonra özeti

H4 (taslak) köprüsü: 6. adım "taslak_degisiklik'e yaz" ile değişir, gerisi aynı kalır (ADR-017).

Kilit: uvicorn istekleri iş parçacıklarında çalıştırır. İki yazma aynı "önce" modelini görüp
birbirinin kuralını atlamasın diye yazmalar sırayla yapılır. Tek kullanıcılı bir araç için
yeterli ve basit; çok kullanıcıda kampus.surum ile iyimser kilit gerekir (H4'te taslak için gelecek).
"""
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from threading import Lock
from typing import Any

from backend.app.alan.harita_kaynakli_kampus import AD_ELLE, ad_kaynagi_guncellemesi
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.baglanti_adaylari import AdayListesi, baglanti_adaylari
from backend.app.alan.baglanti_turu import baglanti_turu_bul, eksik_rol, gruptaki_roller, ust_hat_grubu
from backend.app.alan.bina_degisiklikleri import bina_baglilari, k9_degisiklikleri, silme_degisiklikleri
from backend.app.alan.cihaz_onerisi import cihaz_onerisi
from backend.app.alan.cihaz_tasima import beklenen_srlg, hat_ozellikleri, tasima_degisiklikleri
from backend.app.alan.depo_arayuzu import KampusDeposu, Satir, VarlikDegisikligi, YazilabilirDepo
from backend.app.alan.fark import Degisiklik, KodYok, KodZatenVar
from backend.app.alan.hatalar import Cakisma, GecersizIstek, KayitBulunamadi, SaltOkunurDepo
from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.alan.katalog import KATALOG_KURALLARI, yeni_katalog_kaydi
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, Bulgu, Kural, Seviye, yeni_bulgular
from backend.app.servisler.kampus_servisi import KampusOnbellegi, baglanti_gorunumu, bina_gorunumu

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
    koruma        : korunan kampüsler (ADR-031; API'de yapılandırmadan, KORUNAN_KAMPUSLER). Varsayılan boş:
                    servisi doğrudan kuran testler ve komutlar hiçbir kampüsü korumaz.
    """

    def __init__(self, onbellek: KampusOnbellegi, kampus_deposu: KampusDeposu,
                 kurallar: Sequence[Kural] = VARSAYILAN_KURALLAR, koruma: KampusKorumasi = KampusKorumasi()):
        self.onbellek = onbellek
        self.kampus_deposu = kampus_deposu
        self.kurallar = tuple(kurallar)
        self.koruma = koruma

    # --- kampüs (UC-15) ---------------------------------------------------------------------

    def kampusleri_listele(self) -> list[dict[str, Any]]:
        """Kampüsler + salt_okunur (korunan mı, ADR-031) + korunanlarda deneme_kampusu (varsa).
        Neden yanıtta? Ekran yazma düğmelerini buna göre kapatır; hangi kampüsün korunduğunu arayüze
        yazmak gerekmez (kural tek yerde: yapılandırma + servis)."""
        liste = self.kampus_deposu.kampusler()
        kodlar = {k["kod"] for k in liste}
        deneme = self.koruma.deneme if self.koruma.deneme in kodlar else None
        return [{**k, "salt_okunur": self.koruma.salt_okunur_mu(k["kod"]),
                 "deneme_kampusu": deneme if self.koruma.salt_okunur_mu(k["kod"]) else None} for k in liste]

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
        Hatalar: KorunanKampus (403), KampusBulunamadi (404), SaltOkunurDepo (405), GecersizIstek (422), Cakisma (409).
        """
        liste = list(degisiklikler)
        return self._isle(kampus_kod, lambda ag: liste)

    def uretileni_isle(self, kampus_kod: str, uret: ListeUretici, kayit: KayitUretici | None = None) -> YazmaSonucu:
        """degisiklikleri_isle'nin, listeyi kilit içinde o anki modele bakarak üreten hâli (başka servisler için:
        servisler/eslesme_servisi.py)."""
        return self._isle(kampus_kod, uret, kayit)

    def not_yaz(self, kampus_kod: str, yaz: Callable[[Any], None]) -> YazmaSonucu:
        """Topolojiyi değiştirmeyen küçük yazma (eşleşme notu): aynı koruma (403), salt okunur denetimi (405) ve kilit;
        kural çalışmaz, sürüm artmaz."""
        self.koruma.denetle(kampus_kod)
        with _YAZMA_KILIDI:
            m = self.onbellek.getir(kampus_kod)
            if not isinstance(m.depo, YazilabilirDepo):
                raise SaltOkunurDepo("Bu kampüsün verisi salt okunur bir depodan geliyor (DEPO_TURU=csv)")
            yaz(m.depo)
            return YazmaSonucu(ozet={"once": m.ag.ozet, "sonra": m.ag.ozet})

    def _isle(self, kampus_kod: str, uret: ListeUretici, kayit: KayitUretici | None = None) -> YazmaSonucu:
        """Boru hattının kendisi (yukarıdaki 1–7). Liste, kilit içinde "önce" modeline bakılarak üretilir.
        Neden fonksiyon alıyor? Bina silme (bağlı cihazlar) ve taşıma (K9 uzunlukları) listesi mevcut
        modele bağlıdır; liste kilidin dışında üretilseydi arada yapılan bir yazma onu bayatlatabilirdi."""
        # Bütün bina/cihaz/bağlantı yazmaları buradan geçer: koruma tek yerde denetlenir (ADR-031).
        # Önbellekten okumadan önce: korunan kampüse yazma isteği veritabanına hiç gitmez.
        self.koruma.denetle(kampus_kod)
        with _YAZMA_KILIDI:
            m = self.onbellek.getir(kampus_kod)
            if not isinstance(m.depo, YazilabilirDepo):
                raise SaltOkunurDepo("Bu kampüsün verisi salt okunur bir depodan geliyor (DEPO_TURU=csv); "
                                     "değişiklik için .env'de DEPO_TURU=sql yapın ve Docker'ı açın")
            once = m.ag
            degisiklikler = uret(once)
            if not degisiklikler:
                # Değişecek bir şey yok (ör. cihazı zaten bulunduğu binaya "taşımak"): hiçbir şey yazılmaz,
                # sürüm artmaz; yanıt yine kayıt ve (aynı) özetle döner.
                return YazmaSonucu(kayit=kayit(once) if kayit else None, ozet={"once": once.ozet, "sonra": once.ozet})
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

    # --- katalog (H3 P7a, ADR-033) ----------------------------------------------------------------

    def katalog_modeli_ekle(self, kampus_kod: str, veri: dict[str, Any]) -> YazmaSonucu:
        """Kampüse özel yeni cihaz modeli. Topoloji yazmasıyla aynı sıra: koruma (403) → salt okunur depo (405) →
        kurallar (alan/katalog.py: KATALOG_KURALLARI; 422/409, bulgularda ipucu ve form alanı) → kayıt → önbellek.

        Neden _isle'den geçmiyor? _isle bina/cihaz/bağlantı değişiklik listesi (Command) uygular ve kampüs sürümünü
        artırır; katalog topoloji değildir, sürüm artmaz, SPOF/20:1 özeti değişmez. Koruma ve kilit aynıdır.
        Örnek: servis.katalog_modeli_ekle("firat-deneme", {"model": "48 port erişim switch'i, 10G uplink", "tur":
        "ACCESS", "port_sayisi": 48, "port_hizi_gbps": 1, "uplink_sayisi": 4, "uplink_hizi_gbps": 10,
        "birim_fiyat": 60000}) → YazmaSonucu(kayit={..., "kullanim": 0, "genel": False})."""
        self.koruma.denetle(kampus_kod)
        with _YAZMA_KILIDI:
            m = self.onbellek.getir(kampus_kod)
            if not isinstance(m.depo, YazilabilirDepo):
                raise SaltOkunurDepo("Bu kampüsün verisi salt okunur bir depodan geliyor (DEPO_TURU=csv); "
                                     "katalog için .env'de DEPO_TURU=sql yapın ve Docker'ı açın")
            once = m.ag
            yeni = yeni_katalog_kaydi(veri)
            sonra = replace(once, katalog=(*once.katalog, yeni))
            hatalar = [b for b in yeni_bulgular(KATALOG_KURALLARI, once, sonra, []) if b.seviye.hata_mi]
            if any(b.seviye is Seviye.GECERSIZ for b in hatalar):
                raise GecersizIstek("Model geçersiz; katalog değişmedi", hatalar=hatalar)
            if hatalar:
                raise Cakisma("Model katalogla çakışıyor; katalog değişmedi", hatalar=hatalar)
            kayit = m.depo.katalog_ekle(yeni)
            self.onbellek.temizle(kampus_kod)
            return YazmaSonucu(kayit={**kayit, "kullanim": 0}, ozet={"once": once.ozet, "sonra": once.ozet})

    # --- bina (UC-16) ---------------------------------------------------------------------------

    def bina_detayi(self, kampus_kod: str, kod: str) -> dict[str, Any]:
        """Tek bina (okuma; yazmaz): yazma yanıtındaki kayıtla aynı (bina_kaydi). Bina yoksa 404.
        Neden yazma kaydıyla aynı? Arayüz seçili binanın panelini ve düzenleme formunu tek biçimle doldurur;
        PATCH yanıtı geldiğinde de aynı alanlar gelir (cihaz_detayi ile aynı desen)."""
        ag = self.onbellek.getir(kampus_kod).ag
        _bina_var_mi(ag, kod)
        return bina_kaydi(ag, kod)

    def bina_ekle(self, kampus_kod: str, satir: Satir) -> YazmaSonucu:
        """Yeni bina. satir: saklanan sütunlar, CSV metni olarak (kod, ad, tur, kat, kullanici, enlem,
        boylam, kritik, bolge, yerleske, konum_kaynagi). Kod varsa 409; ikinci veri merkezi 409.
        Yeni bina boştur: yanıtta K2/K5 (AP/switch önerinin altında) ve gerekiyorsa K7 uyarısı döner.

        Örnek: servis.bina_ekle("ornek-b", {"kod": "SPR", "ad": "Spor salonu", "kat": "2", ...})
               → kayit = {"kod": "SPR", ..., "ap_onerilen": 4, "sw_onerilen": 2}
        """
        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            veri = dict(satir)
            # ADR-035: ad kaynağı izlenen kampüste (haritadan kurulan) elle eklenen binanın adı "elle"dir
            if any("ad_kaynagi" in b for b in ag.binalar):
                veri.setdefault("ad_kaynagi", AD_ELLE)
            return [("bina", Degisiklik("ekle", satir["kod"], veri))]
        return self._isle(kampus_kod, uret, lambda sonra: bina_kaydi(sonra, satir["kod"]))

    def bina_guncelle(self, kampus_kod: str, kod: str, alanlar: Satir) -> YazmaSonucu:
        """Binanın verilen alanlarını değiştirir (kod değişmez). Bina yoksa 404.
        Konum (enlem/boylam) değişirse binalar arası hatların uzunluğu K9 ile AYNI listede yenilenir:
        bina ve hatlar birlikte yazılır ya da hiçbiri (ADR-017). Şekli olan binanın şeklini depo aynı
        işlemde öteler (ADR-029, alan/bina_sekli.py). Yeni uzunluk kablo türünün azami uzunluğunu aşarsa
        kablo-mesafe UYARIsı döner (KabloMesafeSiniri, ADR-022); kayıt engellenmez."""
        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            eski = _bina_var_mi(ag, kod)
            # ADR-035: ad elle değişince ad kaynağı "elle" olur (yalnız ad kaynağı izlenen binada)
            veri = {**alanlar, **ad_kaynagi_guncellemesi(eski, alanlar)}
            liste: list[VarlikDegisikligi] = [("bina", Degisiklik("guncelle", kod, veri))]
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


    # --- cihaz (UC-17) --------------------------------------------------------------------------

    def cihaz_oneri(self, kampus_kod: str, bina: str, tur: str) -> dict[str, Any]:
        """Binaya eklenecek cihaz için kod, ad, IP ve varsayılan model önerisi (yazmaz; okuma).
        Bina yoksa 422 (sorgu parametresindeki referans yok). Ağ doluysa 409."""
        ag = self.onbellek.getir(kampus_kod).ag
        return _oneri(ag, bina, tur)

    def cihaz_detayi(self, kampus_kod: str, kod: str) -> dict[str, Any]:
        """Tek cihaz: satır + model + port doluluğu (okuma; yazmaz). Cihaz yoksa 404.
        CSV deposunda katalog yok: model ve kapasite None, kullanılan port sayısı yine verilir."""
        ag = self.onbellek.getir(kampus_kod).ag
        _cihaz_var_mi(ag, kod)
        return cihaz_kaydi(ag, kod)

    def cihaz_ekle(self, kampus_kod: str, istek: dict[str, Any]) -> YazmaSonucu:
        """Yeni cihaz. istek: devices.csv sütun adlarıyla; zorunlu building_id ve device_type.
        Verilmeyen device_id / device_name / management_ip / role önerilir (alan/cihaz_onerisi.py);
        management_ip "" ise cihaz IP'siz eklenir (H2-K12: öneri varsayılandır, zorunlu değildir);
        model verilmezse türün varsayılan katalog modeli. region (binanın bölgesi), layer, status,
        synthetic_data kendiliğinden yazılır. Öneri kilit içinde, o anki modelden yapılır: iki eşzamanlı
        istek aynı kodu/IP'yi alamaz.

        Hatalar: bina yok / model yok ya da türü farklı / kod binanın koduyla başlamıyor → 422;
        kod var → 409; IP başka cihazda → 409 (T8); IP özel değil, kat binada yok → 422.
        Yanıt uyarısı: yeni cihaz henüz kablosuz → T6 (izole cihaz).
        """
        kod_kutusu: list[str] = []

        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            bina, tur = istek["building_id"], istek["device_type"]
            o = _oneri(ag, bina, tur, istek.get("model"), ip_oner="management_ip" not in istek)
            kod = istek.get("device_id") or o["device_id"]
            if not kod.startswith(f"{bina}-"):
                raise GecersizIstek(f"Yeni cihazın kodu binanın koduyla başlamalı ('{bina}-...'), '{kod}' geldi")
            satir = {"device_id": kod, "device_name": istek.get("device_name") or o["device_name"],
                     "device_type": tur, "building_id": bina, "region": o["region"], "layer": o["layer"],
                     # H2-K12: anahtar yoksa öneri; "" açıkça IP'siz cihaz
                     "management_ip": istek["management_ip"] if "management_ip" in istek else o["management_ip"],
                     "status": "up",
                     "synthetic_data": "True", "role": istek.get("role") or o["role"],
                     "floor": istek.get("floor", ""), "model": o["model"]}
            kod_kutusu.append(kod)
            return [("cihaz", Degisiklik("ekle", kod, satir))]
        return self._isle(kampus_kod, uret, lambda sonra: cihaz_kaydi(sonra, kod_kutusu[0]))

    def cihaz_guncelle(self, kampus_kod: str, kod: str, alanlar: dict[str, Any]) -> YazmaSonucu:
        """Cihazın verilen alanlarını değiştirir (device_name, floor, management_ip, role, model, building_id).
        Kod ve tür değişmez (H2-K11; tür değişirse kod öneki ve IP ağı da değişmeliydi: sil + ekle).
        Model başka türdense 422; kurallar eklemedekiyle aynı.

        Taşıma (building_id; 2 Aralık): cihaz, bölgesi ve bağlı hatlarının uzunluğu (K9), dayanağı ve
        SRLG'si TEK listede değişir (alan/cihaz_tasima.py); kablo türünü depo aynı işlemde yeniler.
        Kod değişmez (BIDB-CS02 KUT'ta da BIDB-CS02'dir; Senaryo B'deki gibi). Hedef bina yoksa 422;
        cihazın katı yeni binada yoksa 422 (cihaz-bina-kat). Yanıt uyarıları taşımanın sonucunu söyler."""
        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            cihaz = _cihaz_var_mi(ag, kod)
            if "model" in alanlar:
                _modeli_dogrula(ag, alanlar["model"], cihaz["device_type"])
            if "building_id" in alanlar:
                try:
                    return tasima_degisiklikleri(ag, kod, alanlar["building_id"],
                                                 ag.kural_ayari.guzergah_katsayisi, ek_alanlar=dict(alanlar))
                except ValueError as h:          # hedef bina yok: gövdedeki referans geçersiz (ADR-014)
                    raise GecersizIstek(str(h)) from None
            return [("cihaz", Degisiklik("guncelle", kod, dict(alanlar)))]
        return self._isle(kampus_kod, uret, lambda sonra: cihaz_kaydi(sonra, kod))

    def cihaz_sil(self, kampus_kod: str, kod: str, zincir: bool = False) -> YazmaSonucu:
        """Cihazı siler. Bağlantısı varsa (karar 7'nin cihaz karşılığı, 2 Aralık): zincir=False → 409 +
        silinecek bağlantıların listesi; zincir=True → bağlantılar ve cihaz tek işlemde silinir.
        Uyarılar silmenin sonucunu söyler (ör. dağıtım switch'i gidince kopan binalar, özet)."""
        silinen: dict[str, Any] = {}

        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            _cihaz_var_mi(ag, kod)
            hatlar = [l["link_id"] for l in ag.baglantilar if kod in (l["source_device"], l["target_device"])]
            if hatlar and not zincir:
                raise Cakisma(f"'{kod}' cihazına bağlı {len(hatlar)} bağlantı var; birlikte silmek için isteği "
                              "?zincir=true ile tekrarlayın", ayrinti={"baglantilar": hatlar})
            silinen.update(cihaz=kod, baglantilar=hatlar)
            return [("baglanti", Degisiklik("sil", h, None)) for h in hatlar] + [("cihaz", Degisiklik("sil", kod, None))]
        return self._isle(kampus_kod, uret, lambda sonra: {"silinen": silinen})


    # --- bağlantı (UC-18, parça 4a) --------------------------------------------------------------

    def baglanti_adaylari(self, kampus_kod: str, kaynak: str) -> AdayListesi:
        """kaynak cihazdan kablo çekilebilecek cihazlar ve elenenler (okuma; yazmaz; ADR-028).
        POST /baglantilar'ın aynı kurallarıyla hesaplanır (alan/baglanti_adaylari.py). Cihaz yoksa 404."""
        ag = self.onbellek.getir(kampus_kod).ag
        try:
            return baglanti_adaylari(ag, kaynak)
        except KeyError:
            raise KayitBulunamadi(f"Cihaz '{kaynak}' bu kampüste yok") from None

    def baglanti_ekle(self, kampus_kod: str, istek: dict[str, Any]) -> YazmaSonucu:
        """Yeni kablo. istek: uclar (iki cihaz kodu, sıra önemsiz); isteğe bağlı link_id, yedek (bool), srlg.

        Türetilen (H2-K4): tür, yön (kaynak = alt katman), hız (alan/baglanti_turu.py); uzunluk K9 ile
        (binalar arası) ya da boş (bina içi) ve uzunluk dayanağı; SRLG verilmezse adlandırma kuralıyla
        (alan/cihaz_tasima.py ile aynı); kablo türü depoda (bakır / çok modlu / tek modlu).
        Birincil/yedek (üst hatlarda): verilmezse grupta EKSİK olan rol (eksik_rol); ikisi de varsa 409.
        Kod verilmezse sıradaki 'L####'.

        Hatalar: uç yok / tanımsız tür / üst hat olmayan türe yedek=true → 422; kod var, aynı kablo (T5),
        dolu port, grupta aynı rol → 409.
        """
        kod_kutusu: list[str] = []

        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            a, b = (ag.bul("cihaz", k) for k in istek["uclar"])
            eksik = [k for k, c in zip(istek["uclar"], (a, b)) if c is None]
            if eksik:
                raise GecersizIstek(f"Cihaz bu kampüste yok: {', '.join(eksik)}")
            try:
                bt = baglanti_turu_bul(a, b, ag.kural_ayari)
            except ValueError as h:
                raise GecersizIstek(str(h)) from None
            cihaz_binasi = {d["device_id"]: d["building_id"] for d in ag.cihazlar}
            kb, hb = cihaz_binasi[bt.kaynak], cihaz_binasi[bt.hedef]
            satir = {"link_id": istek.get("link_id") or _sonraki_baglanti_kodu(ag), "source_device": bt.kaynak,
                     "target_device": bt.hedef, "link_type": bt.tur, "bandwidth_gbps": bt.hiz_gbps,
                     **hat_ozellikleri({"link_type": bt.tur}, kb, hb, {b_["kod"]: b_ for b_ in ag.binalar},
                                       ag.kural_ayari.guzergah_katsayisi),
                     "primary_or_backup": _rol(ag, bt, istek.get("yedek"), cihaz_binasi), "status": "up",
                     "synthetic_data": "True", "srlg": istek.get("srlg", beklenen_srlg(kb, hb))}
            kod_kutusu.append(satir["link_id"])
            return [("baglanti", Degisiklik("ekle", satir["link_id"], satir))]
        return self._isle(kampus_kod, uret, lambda sonra: baglanti_kaydi(sonra, kod_kutusu[0]))

    def baglanti_guncelle(self, kampus_kod: str, kod: str, alanlar: dict[str, Any]) -> YazmaSonucu:
        """Yalnız yedek (birincil ↔ yedek) ve SRLG değişir (2 Aralık; uçlar ve tür değişmez, H2-K11;
        uzunluk K9 ile hesaplanır, elle girilmez).

        Birincil/yedek değişimi YER DEĞİŞTİRMEdir (2 Aralık kararı): bir hat birincil yapılınca aynı grubun
        (binanın; DIST_CORE/SERVER_UPLINK'te aynı cihazın) mevcut birincil hattı aynı listede yedek olur
        (ve tersi). Tek işlem: bina bir an bile tek hatlı kalmaz. Üst hat olmayan türde yedek → 422."""
        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            l = ag.bul("baglanti", kod)
            if l is None:
                raise KayitBulunamadi(f"Bağlantı '{kod}' bu kampüste yok")
            veri: dict[str, str] = {}
            liste: list[VarlikDegisikligi] = []
            if "srlg" in alanlar and alanlar["srlg"] != l.get("srlg"):
                veri["srlg"] = alanlar["srlg"]
            if "yedek" in alanlar:
                cihaz_binasi = {d["device_id"]: d["building_id"] for d in ag.cihazlar}
                grup = ust_hat_grubu(l, cihaz_binasi)
                if grup is None:
                    raise GecersizIstek(f"{kod} bir {l['link_type']} hattı; birincil/yedek yalnız üst hatlarda "
                                        f"(BUILDING_UPLINK, DIST_CORE, SERVER_UPLINK) değişir")
                yeni = "BACKUP" if alanlar["yedek"] else "PRIMARY"
                if yeni != l["primary_or_backup"]:
                    veri["primary_or_backup"] = yeni
                    eski = l["primary_or_backup"]
                    for diger in gruptaki_roller(ag.baglantilar, cihaz_binasi, grup, haric=kod)[yeni]:
                        liste.append(("baglanti", Degisiklik("guncelle", diger, {"primary_or_backup": eski})))
            if veri:
                liste.insert(0, ("baglanti", Degisiklik("guncelle", kod, veri)))
            return liste
        return self._isle(kampus_kod, uret, lambda sonra: baglanti_kaydi(sonra, kod))

    def baglanti_sil(self, kampus_kod: str, kod: str) -> YazmaSonucu:
        """Kabloyu siler; 200 + uyarılar ve özet (H2-K8: asıl sonuç çoğu zaman "bina artık SPOF")."""
        def uret(ag: AgModeli) -> list[VarlikDegisikligi]:
            if ag.bul("baglanti", kod) is None:
                raise KayitBulunamadi(f"Bağlantı '{kod}' bu kampüste yok")
            return [("baglanti", Degisiklik("sil", kod, None))]
        return self._isle(kampus_kod, uret, lambda sonra: {"silinen": {"baglanti": kod}})


def _sonraki_baglanti_kodu(ag: AgModeli) -> str:
    """'L####' biçimindeki en büyük numara + 1 (Fırat'ta L0764). Silinen kod yeniden kullanılmaz."""
    numaralar = [int(m.group(1)) for l in ag.baglantilar if (m := re.fullmatch(r"L(\d+)", l["link_id"]))]
    return f"L{max(numaralar, default=0) + 1:04d}"


def _rol(ag: AgModeli, bt, yedek: bool | None, cihaz_binasi: dict[str, str]) -> str:
    """Yeni kablonun birincil/yedek rolü. Üst hat değilse hep PRIMARY (yedek=true → 422).
    Üst hatta: istekte verildiyse o (grupta aynı rol varsa kural 409 verir); verilmediyse EKSİK olan."""
    if not bt.ust_hat_mi:
        if yedek:
            raise GecersizIstek(f"{bt.tur} hattında birincil/yedek yok; yedek yalnız üst hatlarda verilir")
        return "PRIMARY"
    if yedek is not None:
        return "BACKUP" if yedek else "PRIMARY"
    grup = ust_hat_grubu({"link_type": bt.tur, "source_device": bt.kaynak}, cihaz_binasi)
    rol = eksik_rol(gruptaki_roller(ag.baglantilar, cihaz_binasi, grup))
    if rol is None:
        raise Cakisma(f"{grup[1]}: {bt.tur} grubunda birincil ve yedek hat zaten var; en fazla iki üst hat "
                      "olur (önce birini silin)")
    return rol


def _modeli_dogrula(ag: AgModeli, model: str, tur: str) -> None:
    k = ag.katalog_modeli(model)
    if k is None:
        raise GecersizIstek(f"Katalogda '{model}' modeli yok")
    if k["tur"] != tur:
        raise GecersizIstek(f"'{model}' bir {k['tur']} modeli; cihazın türü {tur}")


def _oneri(ag: AgModeli, bina: str, tur: str, model: str | None = None, ip_oner: bool = True) -> dict[str, Any]:
    """Öneri + model (verilmişse doğrulanır, yoksa türün varsayılanı), devices.csv sütun adlarıyla."""
    try:
        o = cihaz_onerisi(ag.binalar, ag.cihazlar, bina, tur, ag.kural_ayari, ip_oner)
    except ValueError as h:          # bina ya da tür yok: istekteki referans geçersiz (ADR-014)
        raise GecersizIstek(str(h)) from None
    if model is not None:
        _modeli_dogrula(ag, model, tur)
    elif ag.katalog:
        model = ag.varsayilan_model(tur)
        if model is None:
            raise GecersizIstek(f"Katalogda '{tur}' türünde model yok")
    bolge = (ag.bul("bina", bina) or {}).get("bolge", "")
    return {"device_id": o.kod, "device_name": o.ad, "device_type": tur, "building_id": bina,
            "region": bolge, "layer": o.katman, "management_ip": o.yonetim_ip, "role": o.rol, "model": model}


def _cihaz_var_mi(ag: AgModeli, kod: str) -> Satir:
    cihaz = ag.bul("cihaz", kod)
    if cihaz is None:
        raise KayitBulunamadi(f"Cihaz '{kod}' bu kampüste yok")
    return cihaz


def cihaz_kaydi(ag: AgModeli, kod: str) -> dict[str, Any]:
    """Cihaz kaydı (yazma yanıtı ve GET detay): devices.csv satırı (GET /cihazlar ile aynı alanlar)
    + katalog modeli + port doluluğu {kullanilan, kapasite, bos} (H2-K6)."""
    return {**ag.bul("cihaz", kod), "model": ag.cihaz_modeli(kod), "port": ag.port_durumu[kod].sozluk()}


def baglanti_kaydi(ag: AgModeli, kod: str) -> dict[str, Any]:
    """Bağlantı kaydı (yazma yanıtı): GET /baglantilar ile aynı alanlar, kablo_turu dahil (kampus_servisi)."""
    return baglanti_gorunumu(ag, ag.bul("baglanti", kod))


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
