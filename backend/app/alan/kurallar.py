"""Tasarım kuralları (Strategy deseni): her yazmada önce/sonra modeli denetler, bulgu üretir.

Neden Strategy? Her kural ayrı bir sınıftır ve aynı sözleşmeye (Kural) uyar: kod, seviye,
denetle(). Servis kuralların ne yaptığını bilmez, listeyi sırayla çalıştırır. Yeni kural eklemek
= yeni sınıf + listeye bir satır; mevcut kurallara ve servise dokunulmaz (açık/kapalı ilkesi,
SOLID "O"). Her kural tek başına, küçük bir ağla test edilir (tests/alan/test_kurallar.py).

Seviyeler (karar H2-K10, ADR-018):
    GECERSIZ  istek kendi başına geçersiz            → kayıt reddedilir, 422
    CAKISMA   istek mevcut durumla çakışıyor         → kayıt reddedilir, 409
    UYARI     kayıt yapılır, kullanıcı uyarılır      → 200/201, yanıttaki "uyarilar"
GECERSIZ ve CAKISMA ikisi de HATA'dır (plan bölüm 5: "HATA varsa kayıt yazılmaz").

"Yalnız yeni bulgular" (karar H2-K9): kurallar "sonra" modelin tamamına bakar; servis aynı kuralları
"önce" modelde de çalıştırıp farkı alır. Böylece Fırat'taki mevcut 25 SPOF her yanıtta tekrar
edilmez ve önceden var olan bir sorun, ilgisiz bir yazmayı engellemez.

Kural adlarındaki T numaraları doğrulayıcıdaki testlerdir (docs/dogrulama_raporu.md); plan
bölüm 2.3 hangi testin genel kural olduğunu listeler.

"Nasıl düzeltirim?" ipucu (H3 P6a, 8 Aralık): her kural kendi ipucunu ipucu(model) ile verir.
Neden kuralın içinde? Kuralı bilen tek yer orasıdır: yeni kural eklenince ipucu da aynı sınıfta yazılır,
ayrı bir tabloda unutulmaz (Protocol bunu zorunlu kılar). İpucundaki sayısal sınırlar elle yazılmaz;
kuralın kullandığı kaynaktan (KampusAyarlari, kablo kataloğu) okunur: ayar değişince ipucu da değişir.
Kaynağı olmayan sınırlarda "tasarım varsayımı" ibaresi korunur (docs/kaynaklar.md). Mesaj "ne oldu"yu
(bulguya özgü), ipucu "ne yapmalı"yı (kurala özgü) söyler. Arayüz ipucunu yalnız gösterir, hesaplamaz.
Kuralın Türkçe adı (kural_adi, H3 P6b) da aynı nedenle kuraldadır: Uyarılar ekranının grup başlığı oradan gelir.
"""
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from enum import Enum
from ipaddress import ip_address
from typing import Protocol

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.baglanti_turu import ust_hat_grubu
from backend.app.alan.bina_hesabi import VERI_MERKEZI_TURU, binlik, kural_yedek_metni, yedek_gerekli_mi
from backend.app.alan.depo_arayuzu import VarlikDegisikligi
from backend.app.alan.graf import uplinks
from backend.app.alan.guzergah import ortak_yol_m


class Seviye(str, Enum):
    GECERSIZ = "GECERSIZ"
    CAKISMA = "CAKISMA"
    UYARI = "UYARI"

    @property
    def hata_mi(self) -> bool:
        return self is not Seviye.UYARI


@dataclass(frozen=True)
class Bulgu:
    """Bir kuralın tek bir tespiti. oge: ilgili cihaz/bağlantı/bina kodu (arayüz oraya odaklanır).
    (kural, oge) çifti bulgunun kimliğidir: önce/sonra farkı buna göre alınır.
    ipucu, kural_adi: kuralın "Nasıl düzeltirim?" metni ve Türkçe adı (H3 P6a/P6b); denetle() doldurur.
    Eşitliğe katılmazlar (compare=False): ikisi de kurala aittir, bulguyu ayırt etmez.
    alan: bulgunun ilgili olduğu form alanı (ör. 'birim_fiyat'; H3 P7a katalog kuralları). Arayüz hatayı o alanın
    altında gösterir; verilmezse (topoloji kuralları) hata formun genel listesinde kalır."""
    kural: str
    seviye: Seviye
    mesaj: str
    oge: str | None = None
    ipucu: str = field(default="", compare=False)
    kural_adi: str = field(default="", compare=False)
    alan: str | None = field(default=None, compare=False)

    @property
    def kimlik(self) -> tuple[str, str | None]:
        return (self.kural, self.oge)


class Kural(Protocol):
    """Bütün kuralların sözleşmesi.
    kod: kısa ad (ör. 'T4-kendine-baglanti'); kural_adi: ekranda görünen Türkçe ad (ör. 'Tek hata noktası (SPOF)');
    seviye: ürettiği bulguların seviyesi.
    denetle: 'sonra' modeldeki ihlalleri döndürür. 'once' ve 'degisiklikler', yalnız değişikliğe
    bakması gereken kurallar için (ör. "yeni eklenen kablo dolu porta mı?") verilir.
    ipucu: somut bir düzeltme adımı; sınır değerleri modelin ayarından/kataloğundan okunur."""
    kod: str
    kural_adi: str
    seviye: Seviye

    def denetle(self, once: AgModeli, sonra: AgModeli,
                degisiklikler: Sequence[VarlikDegisikligi]) -> list[Bulgu]: ...

    def ipucu(self, model: AgModeli) -> str: ...


# --- kurallar ----------------------------------------------------------------------------------

class KendineBaglantiYok:
    """T4: bir bağlantının iki ucu aynı cihaz olamaz. Fiziksel olarak anlamsız, istek tek başına
    geçersiz → GECERSIZ (422). Veritabanında da CHECK kısıtı var (ck_baglanti_kendine_degil);
    kural, hatayı veritabanına gitmeden ve okunur bir mesajla yakalar."""
    kod = "T4-kendine-baglanti"
    kural_adi = "Kendine bağlantı"
    seviye = Seviye.GECERSIZ

    def ipucu(self, model):
        return ("Kablonun iki ucuna farklı cihazlar seçin: bir cihaz kendi portuna bağlanmaz. "
                "Yedeklilik isteniyorsa hattı başka bir cihaza çekin.")

    def denetle(self, once, sonra, degisiklikler):
        return [Bulgu(self.kod, self.seviye, f"{l['link_id']}: iki ucu da {l['source_device']} (kendine bağlantı)",
                      l["link_id"])
                for l in sonra.baglantilar if l["source_device"] == l["target_device"]]


class IzoleCihazYok:
    """T6: hiç bağlantısı olmayan cihaz. Düzenleme sırasında olağandır (yeni cihaz, kablosu
    henüz çekilmemiş), bu yüzden HATA değil UYARI: kayıt yapılır, kullanıcı hatırlatılır."""
    kod = "T6-izole-cihaz"
    kural_adi = "Bağlantısız cihaz"
    seviye = Seviye.UYARI

    def ipucu(self, model):
        return ("Cihazı ağa bağlayın: Mantıksal ekranda cihazın kenarından aynı binadaki bir switch'e kablo çekin "
                "(AP → erişim switch'i; erişim switch'i → binanın diğer switch'i ya da dağıtım switch'i). "
                "Cihaz gereksizse silin.")

    def denetle(self, once, sonra, degisiklikler):
        bagli = {l[u] for l in sonra.baglantilar for u in ("source_device", "target_device")}
        return [Bulgu(self.kod, self.seviye, f"{d['device_id']} hiçbir cihaza bağlı değil", d["device_id"])
                for d in sonra.cihazlar if d["device_id"] not in bagli]


class TekVeriMerkezi:
    """Kampüste en fazla bir veri merkezi binası olur (tur = 'Veri merkezi'). İkincisi mevcut durumla
    çakışır → CAKISMA (409): istek kendi başına doğru, ama kampüste zaten bir veri merkezi var.
    Neden kural? Etki analizi tek bir veri merkezi varsayar (graf.Ctx.veri_merkezi) ve veritabanında
    kısmi benzersiz indeks vardır (uq_bina_tek_veri_merkezi). Kural hatayı veritabanına gitmeden,
    hangi binaların çakıştığını söyleyerek yakalar; indeks son savunma hattıdır."""
    kod = "tek-veri-merkezi"
    kural_adi = "Birden çok veri merkezi"
    seviye = Seviye.CAKISMA

    def ipucu(self, model):
        return (f"Binalardan yalnız biri '{VERI_MERKEZI_TURU}' türünde olabilir: yeni binaya başka bir tür seçin "
                "ya da eski veri merkezinin türünü değiştirin.")

    def denetle(self, once, sonra, degisiklikler):
        vm = [b["kod"] for b in sonra.binalar if b.get("tur") == VERI_MERKEZI_TURU]
        if len(vm) < 2:
            return []
        return [Bulgu(self.kod, self.seviye, f"{k}: kampüste birden çok veri merkezi olamaz ({', '.join(vm)})", k)
                for k in vm]


class YedekGerekenBinaYedeksiz:
    """K7: tepe kullanıcısı eşiği (Fırat 1.500) aşan ya da kritik hizmet veren binanın İKİ bina hattı
    (birincil + yedek BUILDING_UPLINK) olmalıdır. Biri eksikse UYARI: yeni bir binanın kablosu henüz
    çekilmemiş olabilir; kayıt yapılır, kullanıcı hatırlatılır. Neden "yedeği yok" değil "ikisinden biri
    yok"? Birincil hattı silinip yalnız yedeği kalan bina da tek hatlıdır (ADR-018; özetteki yedeksiz_bina
    ile aynı tanım). Veri merkezi hariç (bina hattıyla değil, çekirdeğe doğrudan bağlı).
    Ağ mühendisliğindeki karşılığı: tek hatlı bina, o hattın (ya da karşı ucun) arızasında tamamen kopar."""
    kod = "K7-yedek-hat-eksik"
    kural_adi = "Yedek bina hattı eksik (K7)"
    seviye = Seviye.UYARI

    def ipucu(self, model):
        esik = binlik(model.kural_ayari.yedek_hat_esigi)
        return ("Binadan, birincil hattın bağlı olduğundan farklı bir dağıtım switch'ine ikinci bir bina hattı (yedek) "
                "ekleyin; binanın hiç hattı yoksa önce birincil hattı çekin. K7: tepe kullanıcısı "
                f"{esik} ve üstü olan ya da kritik hizmet veren binada iki hat gerekir (eşik tasarım varsayımı). "
                "Yedek hat mümkünse birincil hattan farklı bir güzergâhtan (kanal) geçmeli; aynı kanaldaki iki hat "
                "bir kazıda birlikte kopar.")

    def denetle(self, once, sonra, degisiklikler):
        ayar = sonra.kural_ayari
        birincil, yedek = uplinks(sonra.ctx)
        bulgular = []
        for b in sonra.binalar:
            kod = b["kod"]
            if (kod == sonra.veri_merkezi or b.get("kullanici", "") == "" or (kod in birincil and kod in yedek)
                    or kod in sonra.kapsam_disi):         # ADR-035: kapsam dışı bina uyarıya girmez
                continue
            kullanici, kritik = int(b["kullanici"]), str(b.get("kritik")) == "True"
            if yedek_gerekli_mi(kullanici, kritik, ayar):
                neden = kural_yedek_metni(kullanici, kritik, False, ayar)
                durum = ("yalnız birincil hat var" if kod in birincil else "yalnız yedek hat var" if kod in yedek
                         else "hiç bina hattı yok")
                bulgular.append(Bulgu(self.kod, self.seviye,
                                      f"{kod}: K7'ye göre birincil + yedek bina hattı gerekli ({neden}); {durum}", kod))
        return bulgular


class _OnerininAltinda:
    """Ortak gövde: binadaki sayılan cihaz, kuralın önerdiği sayının altında → UYARI.
    Neden UYARI? Yeni bina boş başlar; cihazlar sonra eklenir. Neden kendi bulgusu? Arayüz eksik
    binayı işaretler ve kullanıcı katalogdan cihaz ekler (H3)."""
    kod: str
    seviye = Seviye.UYARI
    sayilan: str                  # bina_hesabi'ndaki sütun: 'ap' | 'sw'
    onerilen: str                 # 'ap_onerilen' | 'sw_onerilen'
    ad: str
    kural: str                    # mesajdaki kural adı: 'K2' | 'K5'

    def denetle(self, once, sonra, degisiklikler):
        return [Bulgu(self.kod, self.seviye,
                      f"{kod}: {h[self.sayilan]} {self.ad} var, {self.kural} kuralı {h[self.onerilen]} {self.ad} öneriyor",
                      kod)
                for kod, h in sonra.bina_hesabi.items()
                if int(h[self.sayilan]) < h[self.onerilen] and kod not in sonra.kapsam_disi]   # ADR-035


class ApOnerininAltinda(_OnerininAltinda):
    """K2: AP önerisi = max(⌈eşzamanlı cihaz / AP başına cihaz⌉, kat); her katta en az bir AP."""
    kod, sayilan, onerilen, ad, kural = "K2-ap-eksik", "ap", "ap_onerilen", "AP", "K2"
    kural_adi = "AP önerinin altında (K2)"

    # Cisco (Florwick & Whiteaker 2013): AP hücresi başına 20–30 kullanıcı (docs/kaynaklar.md). Ayardaki değer
    # bu aralıktaysa "aralıktan seçilmiş tasarım değeri" denir; dışındaysa kaynağa dayandırılmaz.
    KAYNAK_ARALIGI = (20, 30)

    def ipucu(self, model):
        deger = model.kural_ayari.ap_basina_cihaz
        alt, ust = self.KAYNAK_ARALIGI
        dayanak = (f"Cisco'nun {alt}–{ust} aralığından seçilmiş tasarım değeri" if alt <= deger <= ust
                   else "tasarım varsayımı")
        return ("Binaya AP ekleyin: Mantıksal ekranda paletten AP'yi binaya sürükleyin. K2: bir AP en fazla "
                f"{deger} eşzamanlı cihaz taşır ({dayanak}) ve her katta en az bir AP olur.")


class SwitchOnerininAltinda(_OnerininAltinda):
    """K5: switch önerisi = max(kat, ⌈port / switch portu⌉); sayılan = erişim + sunucu switch'i (T11)."""
    kod, sayilan, onerilen, ad, kural = "K5-switch-eksik", "sw", "sw_onerilen", "switch", "K5"
    kural_adi = "Switch önerinin altında (K5)"

    def ipucu(self, model):
        return ("Binaya erişim switch'i ekleyin: Mantıksal ekranda paletten switch'i binaya sürükleyin ve katlar "
                "arası halkaya bağlayın. K5: her katta en az bir switch olur ve switch sayısı, port ihtiyacının "
                f"switch başına {model.kural_ayari.switch_port} porta bölümünden az olamaz (tasarım varsayımı).")


class YonetimIpGecerli:
    """T8 (a): yönetim IP'si geçerli ve ÖZEL (RFC 1918 / IPv6 ULA) bir adres olmalı. Yönetim ağı
    internete açık olmamalıdır; genel bir adres yazım hatası ya da güvenlik sorunudur. İstek kendi
    başına geçersiz → GECERSIZ (422). IP'siz cihaz (boş adres; H2-K12) bu kuralın konusu değildir."""
    kod = "T8-ip-gecersiz"
    kural_adi = "Geçersiz yönetim IP'si"
    seviye = Seviye.GECERSIZ

    def ipucu(self, model):
        a = model.kural_ayari
        plan = ", ".join(s.replace("{b}", "<bina no>") for s in
                         (a.yonetim_altyapi_agi, a.yonetim_erisim_sablonu, a.yonetim_ap_sablonu))
        return ("Cihazı düzenleyip yönetim IP'sini kampüsün yönetim planından bir adresle değiştirin ya da alanı "
                f"boş bırakın. Plan (tasarım varsayımı): {plan}; cihaz formundaki IP önerisi bu plana uyar.")

    def denetle(self, once, sonra, degisiklikler):
        bulgular = []
        for d in sonra.cihazlar:
            if not d.get("management_ip"):
                continue                     # IP'siz cihaz (H2-K12)
            try:
                ozel = ip_address(d["management_ip"]).is_private
            except ValueError:
                bulgular.append(Bulgu(self.kod, self.seviye,
                                      f"{d['device_id']}: '{d.get('management_ip')}' geçerli bir IP adresi değil",
                                      d["device_id"]))
                continue
            if not ozel:
                bulgular.append(Bulgu(self.kod, self.seviye,
                                      f"{d['device_id']}: {d['management_ip']} özel bir adres değil "
                                      "(yönetim ağı 10.0.0.0/8, 172.16.0.0/12 ya da 192.168.0.0/16 içinde olmalı)",
                                      d["device_id"]))
        return bulgular


class YonetimIpBenzersiz:
    """T8 (b): iki cihaz aynı yönetim IP'sini kullanamaz (adres çakışması: cihaza uzaktan erişilemez).
    Mevcut bir cihazla çakışma → CAKISMA (409); arayüz önerilen başka bir adresi seçtirir.
    Karşılaştırma IP değeriyle yapılır (metinle değil): '10.0.0.01' gibi yazımlar da yakalanır.
    IP'siz cihazlar (H2-K12) birbiriyle çakışmaz (veritabanında da UNIQUE'te NULL'lar eşit değildir)."""
    kod = "T8-ip-cakisma"
    kural_adi = "Yönetim IP çakışması"
    seviye = Seviye.CAKISMA

    def ipucu(self, model):
        return ("Cihazlardan birine başka bir yönetim IP'si verin: cihaz formundaki IP önerisi kampüste "
                "kullanılmayan bir adres verir.")

    def denetle(self, once, sonra, degisiklikler):
        gruplar: dict[object, list[str]] = defaultdict(list)
        for d in sonra.cihazlar:
            if not d.get("management_ip"):
                continue                     # IP'siz cihaz (H2-K12)
            try:
                gruplar[ip_address(d["management_ip"])].append(d["device_id"])
            except ValueError:
                continue                     # geçersiz adres YonetimIpGecerli'nin işi
        return [Bulgu(self.kod, self.seviye, f"{k}: yönetim IP'si {ip} başka cihazda da var ({', '.join(kodlar)})", k)
                for ip, kodlar in gruplar.items() if len(kodlar) > 1 for k in kodlar]


class CihazBinadaVeKatta:
    """Cihazın binası bu kampüste olmalı (ADR-014: başka kampüsün binası "yok" sayılır) ve katı
    (verilmişse) 1 ile binanın kat sayısı arasında olmalı. İkisi de formdaki bir alanın yanlışlığıdır
    → GECERSIZ (422). Bina düzenlenip kat sayısı cihazların katının altına indirilirse de bu kural
    çalışır: önce cihazlar taşınmalı ya da silinmeli."""
    kod = "cihaz-bina-kat"
    kural_adi = "Cihazın binası ya da katı geçersiz"
    seviye = Seviye.GECERSIZ

    def ipucu(self, model):
        return ("Cihazı bu kampüsteki bir binaya taşıyın ya da katını 1 ile binanın kat sayısı arasında seçin. "
                "Binanın kat sayısını düşürüyorsanız önce üst katlardaki cihazları taşıyın ya da silin.")

    def denetle(self, once, sonra, degisiklikler):
        katlar = {b["kod"]: b.get("kat", "") for b in sonra.binalar}
        bulgular = []
        for d in sonra.cihazlar:
            bina, kat = d.get("building_id"), d.get("floor", "")
            if bina not in katlar:
                bulgular.append(Bulgu(self.kod, self.seviye, f"{d['device_id']}: bina '{bina}' bu kampüste yok",
                                      d["device_id"]))
            elif kat not in ("", None) and katlar[bina] not in ("", None) and not 1 <= int(kat) <= int(katlar[bina]):
                bulgular.append(Bulgu(self.kod, self.seviye,
                                      f"{d['device_id']}: kat {kat}, {bina} binası {katlar[bina]} katlı", d["device_id"]))
        return bulgular


class KapsamDisiBinadaCihaz:
    """Ağ yalnız ağ kapsamındaki binalarda kurulur (ADR-035): kapsam dışı binada cihaz olamaz → GECERSIZ (422).
    Hem kapsam dışı binaya cihaz eklemeyi hem de cihazı olan binayı kapsam dışına almayı yakalar. Neden kural (ve
    sessizce kapsama almak değil)? Kapsam, ağ yöneticisinin bilerek verdiği bir karardır; Harita'da binayı Düzenle →
    "Ağ kapsamında" ile açılır. Ağ mühendisliğindeki karşılığı: tasarım kapsamı (scope) dışındaki yapıya cihaz konmaz."""
    kod = "kapsam-disi-cihaz"
    kural_adi = "Ağ kapsamı dışındaki binada cihaz"
    seviye = Seviye.GECERSIZ

    def ipucu(self, model):
        return ("Önce binayı ağ kapsamına alın: Harita'da binayı seçin → Düzenle → \"Ağ kapsamında\" kutusunu işaretleyin. "
                "Binayı kapsam dışına almak istiyorsanız önce cihazlarını taşıyın ya da silin.")

    def denetle(self, once, sonra, degisiklikler):
        return [Bulgu(self.kod, self.seviye, f"{d['device_id']}: {d.get('building_id')} binası ağ kapsamı dışında",
                      d["device_id"])
                for d in sonra.cihazlar if d.get("building_id") in sonra.kapsam_disi]


class PortDolu:
    """Karar 6 + H2-K6: boş portu olmayan cihaza yeni kablo eklenemez → CAKISMA (409); arayüz başka
    bir cihaz/port seçtirir. Kapasite = katalog port + uplink sayısı, her kablo 1 port.

    Neden yalnız bu değişikliğin DOKUNDUĞU cihazlar? Karar 6 iki durumu ayırır: yeni kabloda HATA,
    içe aktarılan veride port aşımı UYARI. Önceden aşılmış bir cihaz ilgisiz bir yazmayı engellemez;
    ama o cihaza YENİ kablo eklenirse (aynı cihaz, aynı kural kimliği olsa da) reddedilir. Bu yüzden kural
    "sonra" modelin tamamına değil, değişiklik listesinde kablosu eklenen ya da modeli değişen cihazlara
    bakar. Değişikliksiz denetimde ("önce") hiç bulgu üretmez, yani bulguları her zaman yenidir.
    İçe aktarılan verideki aşım UYARI'sı /uyarilar ile gelecek (parça 4, H2-K14)."""
    kod = "port-dolu"
    kural_adi = "Boş port yok"
    seviye = Seviye.CAKISMA

    def ipucu(self, model):
        return ("Kabloyu boş portu olan başka bir cihaza çekin ya da bu cihazın modelini daha çok portlu bir "
                "modelle değiştirin (Katalog'daki port sayıları).")

    def denetle(self, once, sonra, degisiklikler):
        etkilenen: list[str] = []
        for varlik, d in degisiklikler:
            veri = d.veri or {}
            if varlik == "baglanti" and d.islem == "ekle":
                etkilenen += [veri.get("source_device"), veri.get("target_device")]
            elif varlik == "cihaz" and d.islem in ("ekle", "guncelle") and "model" in veri:
                etkilenen.append(d.kod)
        bulgular, gorulen = [], set()
        for kod in etkilenen:
            durum = sonra.port_durumu.get(kod)
            if kod in gorulen or durum is None or not durum.asildi_mi:
                continue
            gorulen.add(kod)
            bulgular.append(Bulgu(self.kod, self.seviye,
                                  f"{kod}: {durum.kullanilan} kablo, {durum.kapasite} port var; boş port yok", kod))
        return bulgular


class AyniKabloTekrari:
    """H2-K5: aynı iki cihaz arasında AYNI TÜRDE ikinci kablo → CAKISMA (409). Doğrulayıcının T5 kuralının
    yazma karşılığıdır. Neden? Çift kablo ya kayıt hatasıdır ya da (link aggregation) bu projenin
    modellemediği bir durumdur; analizde ikinci kablo sahte bir yedeklilik gibi görünürdü.
    Yön önemsizdir: A→B ile B→A aynı kablo çiftidir."""
    kod = "T5-ayni-kablo"
    kural_adi = "Aynı iki cihaz arasında ikinci kablo"
    seviye = Seviye.CAKISMA

    def ipucu(self, model):
        return ("Aynı iki cihaz arasına aynı türde ikinci kablo çekmeyin (bu proje bağlantı birleştirmeyi "
                "modellemez). Yedeklilik için ikinci hattı farklı bir cihaza, ör. başka bir dağıtım switch'ine çekin.")

    def denetle(self, once, sonra, degisiklikler):
        gruplar: dict[tuple, list[str]] = defaultdict(list)
        for l in sonra.baglantilar:
            gruplar[(frozenset((l["source_device"], l["target_device"])), l["link_type"])].append(l["link_id"])
        return [Bulgu(self.kod, self.seviye, f"{k}: {' ↔ '.join(sorted(uclar))} arasında aynı türde ({tur}) "
                                             f"başka kablo var ({', '.join(kodlar)})", k)
                for (uclar, tur), kodlar in gruplar.items() if len(kodlar) > 1 for k in kodlar]


class UstHatSiniri:
    """Bir üst hat grubunda (binanın BUILDING_UPLINK'leri; dağıtım/sunucu switch'inin çekirdek hatları) en fazla
    bir PRIMARY ve bir BACKUP olur → aşılırsa CAKISMA (409). Bu, "en fazla iki üst hat" sınırıdır (ADR-023).
    Neden? Analiz (alan/graf.py: uplinks, alan/kapasite.py) binayı birincil + yedek iki hatla modeller; üçüncü hat
    ya da iki birincil hesapta sessizce kaybolurdu. Servis rolü eksik olana göre atar; bu kural, istekte açıkça
    verilen rolün ve PATCH'in son denetimidir."""
    kod = "ust-hat-siniri"
    kural_adi = "Üst hat sınırı aşıldı"
    seviye = Seviye.CAKISMA

    def ipucu(self, model):
        return ("Fazla hattı silin ya da rolünü değiştirin: her binada (ve her dağıtım/sunucu switch'inde) en fazla "
                "bir birincil ve bir yedek üst hat olur.")

    def denetle(self, once, sonra, degisiklikler):
        cihaz_binasi = {d["device_id"]: d["building_id"] for d in sonra.cihazlar}
        gruplar: dict[tuple, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
        for l in sonra.baglantilar:
            g = ust_hat_grubu(l, cihaz_binasi)
            if g is not None:
                gruplar[g][l.get("primary_or_backup", "")].append(l["link_id"])
        bulgular = []
        for (tur, anahtar), roller in gruplar.items():
            fazla = {r: k for r, k in roller.items() if len(k) > 1}
            if fazla:
                ayrinti = "; ".join(f"{len(k)} {r} ({', '.join(k)})" for r, k in fazla.items())
                bulgular.append(Bulgu(self.kod, self.seviye,
                                      f"{anahtar}: {tur} grubunda en fazla bir PRIMARY ve bir BACKUP olur; {ayrinti}",
                                      anahtar))
        return bulgular


class KabloMesafeSiniri:
    """H2-K7 / ADR-022: hattın uzunluğu kablo türünün azami uzunluğunu aşarsa UYARI ("kablo-mesafe").
    Neden UYARI, HATA değil? Uzunluk ölçüm değil, K9 tahminidir (kuş uçuşu × 1,3); sınırlar da tasarım
    varsayımıdır (Cat6 100 m, OM4 10G 400 m, OM4 40G 150 m, OS2 10.000 m). Kesin olmayan iki değerin
    karşılaştırması kaydı engellememeli; tasarımcı uyarılır (ara aktif cihaz, başka kablo türü).
    Sınırı bilinmeyen (azami_uzunluk_m boş) ya da uzunluğu tanımsız (bina içi) hat denetlenmez."""
    kod = "kablo-mesafe"
    kural_adi = "Kablo türünün azami uzunluğu aşıldı"
    seviye = Seviye.UYARI

    def ipucu(self, model):
        ilk = ("Kablo türünü daha uzun mesafeyi destekleyen bir türle değiştirin (ör. çok modlu fiber yerine tek "
               "modlu fiber")
        sinirli = [k for k in model.kablolar if k.get("azami_uzunluk_m")]
        if sinirli:
            en_uzun = max(sinirli, key=lambda k: int(k["azami_uzunluk_m"]))
            ilk += f"; en uzunu {en_uzun['ad']}: {binlik(int(en_uzun['azami_uzunluk_m']))} m, tasarım varsayımı"
        return (ilk + "). Bu yetmezse hattı araya bir aktif cihaz (ör. aradaki binanın switch'i) koyarak ikiye "
                "bölün. Uzunluk beklenmedikse binanın konumunu denetleyin: yanlış yere taşınmış olabilir.")

    def denetle(self, once, sonra, degisiklikler):
        bulgular = []
        for l in sonra.baglantilar:
            if not l.get("fiber_length_m"):
                continue
            k = sonra.kablo_turu(l)
            if k is None or not k.get("azami_uzunluk_m"):
                continue
            uzunluk, azami = int(l["fiber_length_m"]), int(k["azami_uzunluk_m"])
            if uzunluk > azami:
                bulgular.append(Bulgu(self.kod, self.seviye,
                                      f"{l['link_id']}: {uzunluk} m, {k['ad']} için azami {azami} m "
                                      "(tasarım varsayımı)", l["link_id"]))
        return bulgular


class OrtakGuzergah:
    """ADR-040: aynı grubun (bina; dağıtım switch'inin çekirdek hatları) birincil ve yedek hattı aynı yol parçasından
    geçiyorsa UYARI. Ağ karşılığı SRLG (ortak risk grubu): iki ayrı kablo aynı kanaldaysa tek bir kazı ikisini
    birden koparır, yedek hat kâğıt üzerinde kalır. SPOF hesabı bunu görmez (her kabloyu tek tek arızalar).
    Eşik yok: ortak uzunluk mesajda yazar, önemini tasarımcı değerlendirir. Güzergâhı olmayan hat denetlenmez."""
    kod = "ortak-guzergah"
    kural_adi = "Birincil ve yedek hat aynı yoldan geçiyor"
    seviye = Seviye.UYARI

    def ipucu(self, model):
        return ("Yedek hattı farklı güzergâhtan geçirin: başka bir yolu izleyen kanal kullanın ya da yedeği başka "
                "yöndeki bir dağıtım switch'ine çekin. Güzergâhlar yol çizgilerinden hesaplanır (tasarım varsayımı); "
                "bina çıkışındaki kısa ortak parça çoğu zaman kaçınılmazdır.")

    def denetle(self, once, sonra, degisiklikler):
        cihaz_binasi = {d["device_id"]: d["building_id"] for d in sonra.cihazlar}
        gruplar: dict[tuple, dict[str, dict]] = defaultdict(dict)
        for l in sonra.baglantilar:
            if l.get("route") and (g := ust_hat_grubu(l, cihaz_binasi)) is not None:
                gruplar[g][l["primary_or_backup"]] = l
        bulgular = []
        for (_, anahtar), rol in gruplar.items():
            if len(rol) == 2 and (ortak := ortak_yol_m(rol["PRIMARY"], rol["BACKUP"])) > 0:
                bulgular.append(Bulgu(self.kod, self.seviye,
                                      f"{anahtar}: birincil ({rol['PRIMARY']['link_id']}) ve yedek "
                                      f"({rol['BACKUP']['link_id']}) hat {binlik(ortak)} m aynı yoldan geçiyor; "
                                      "tek bir kazı ikisini birden koparabilir", anahtar))
        return bulgular


class PortAsimi:
    """Karar 6'nın ikinci yarısı: içe aktarılan veride port aşımı UYARI'dır (yeni kablodaki HATA port-dolu
    kuralındadır). Mevcut durumun tamamına bakar; /uyarilar bunu listeler. Yazmalarda yeni bir aşım ancak
    yeni kabloyla oluşabilir ve o zaman port-dolu zaten 409 verir."""
    kod = "port-asimi"
    kural_adi = "Port kapasitesi aşıldı"
    seviye = Seviye.UYARI

    def ipucu(self, model):
        return ("Cihazın modelini daha çok portlu bir modelle değiştirin ya da binaya ikinci bir switch ekleyip "
                "kabloların bir kısmını silip ona yeniden çekin.")

    def denetle(self, once, sonra, degisiklikler):
        return [Bulgu(self.kod, self.seviye, f"{k}: {p.kullanilan} kablo, {p.kapasite} port (kapasite aşıldı)", k)
                for k, p in sonra.port_durumu.items() if p.asildi_mi]


class TekHataNoktasi:
    """SPOF: tek başına arızası en az bir binayı tamamen çevrimdışı bırakan eleman (alan/senaryolar.py: spof;
    doğrulama raporundaki 25 ile aynı hesap). UYARI. Neden kural? H2-K8: kablo silmenin asıl sonucu çoğu zaman
    "bu eleman artık SPOF" uyarısıdır; yanıtta yalnız YENİ SPOF'lar döner (H2-K9). Öğe: cihaz ya da bağlantı kodu."""
    kod = "SPOF"
    kural_adi = "Tek hata noktası (SPOF)"
    seviye = Seviye.UYARI

    def ipucu(self, model):
        return ("Kopan binalara bu elemanı atlayan ikinci bir yol ekleyin: çoğu zaman binadan farklı bir dağıtım "
                "switch'ine yedek bina hattı çekmek yeter; eleman binanın tek switch'iyse binaya ikinci bir switch "
                "ve ona ikinci bir bina hattı ekleyin. Sonucu seçili panelde \"Arıza simüle et\" ile görün.")

    def denetle(self, once, sonra, degisiklikler):
        bulgular = []
        for x in sonra.spof_listesi:
            oge = x["eleman"].split(" ", 1)[0]          # bağlantıda "L0047 MUH-AS01–MUH-DS01 (...)"
            binalar = x["cevrimdisi_bina"]
            ek = "binasını" if len(binalar) == 1 else "binalarını"     # "MUH binasını" / "ILH, ECZ binalarını"
            bulgular.append(Bulgu(self.kod, self.seviye,
                                  f"{x['eleman']}: tek başına arızası {', '.join(binalar)} {ek} "
                                  f"çevrimdışı bırakır ({x['kaybedilen_ap']} AP)", oge))
        return bulgular


class AsiriAbonelik:
    """20:1: aktif-pasif çalışmada erişim katmanı aşırı abonelik oranı 20:1'i aşan bina (Cisco 2013;
    alan/kapasite.py). UYARI; yanıtta yalnız yeni aşımlar (ör. kullanıcı sayısı artırılan bina)."""
    kod = "20:1-asimi"
    kural_adi = "Aşırı abonelik 20:1 aşımı"
    seviye = Seviye.UYARI

    def ipucu(self, model):
        a = model.kural_ayari
        hat = a.bina_hatti_gbps
        # Örnek hız kablo kataloğundan: bina hattından hızlı ilk kablo türü (Fırat: 10G → 40G). Yoksa örnek verilmez.
        hizli = sorted({int(k["hiz_gbps"]) for k in model.kablolar if k.get("hiz_gbps") and int(k["hiz_gbps"]) > hat})
        ornek = f" (ör. {hat}G → {hizli[0]}G)" if hizli else ""
        return ("Oran, binadaki uç portların toplam hızının birincil bina hattına "
                f"({hat} Gbps, K8) bölümüdür; hedef en fazla {a.asiri_abonelik_hedefi}:1 (Cisco 2013). "
                "Binanın kablolu uç sayısını gözden geçirin. Gerçek tasarımda bina hattının hızı artırılır"
                f"{ornek} ya da iki hat birleştirilerek (link aggregation) kapasite büyütülür; bu araçta hat hızı "
                "şimdilik kural ayarından gelir (tasarım varsayımı).")

    def denetle(self, once, sonra, degisiklikler):
        esik = sonra.kural_ayari.asiri_abonelik_hedefi
        return [Bulgu(self.kod, self.seviye, f"{b}: aktif-pasif aşırı abonelik {esik}:1'i aşıyor", b)
                for b in sonra.asiri_abonelik]


# Servisin varsayılan kural listesi. Sıra yalnız yanıttaki bulguların sırasını belirler.
VARSAYILAN_KURALLAR: tuple[Kural, ...] = (KendineBaglantiYok(), YonetimIpGecerli(), CihazBinadaVeKatta(),
                                          KapsamDisiBinadaCihaz(), TekVeriMerkezi(), YonetimIpBenzersiz(), PortDolu(), AyniKabloTekrari(),
                                          UstHatSiniri(), IzoleCihazYok(),
                                          YedekGerekenBinaYedeksiz(), ApOnerininAltinda(),
                                          SwitchOnerininAltinda(), KabloMesafeSiniri(), OrtakGuzergah(), PortAsimi(),
                                          TekHataNoktasi(), AsiriAbonelik())


# --- çalıştırma --------------------------------------------------------------------------------

def denetle(kurallar: Iterable[Kural], once: AgModeli, sonra: AgModeli,
            degisiklikler: Sequence[VarlikDegisikligi]) -> list[Bulgu]:
    """Bütün kuralları çalıştırır, bulguları kural sırasıyla döndürür; her bulguya kuralının ipucunu ve adını ekler.
    İpucu yalnız bulgu çıkan kural için ve kural başına bir kez hesaplanır ("sonra" modelin ayarıyla)."""
    bulgular: list[Bulgu] = []
    for k in kurallar:
        bulunan = k.denetle(once, sonra, degisiklikler)
        if bulunan:
            ipucu = k.ipucu(sonra)
            bulgular += [replace(b, ipucu=ipucu, kural_adi=k.kural_adi) for b in bulunan]
    return bulgular


def yeni_bulgular(kurallar: Sequence[Kural], once: AgModeli, sonra: AgModeli,
                  degisiklikler: Sequence[VarlikDegisikligi]) -> list[Bulgu]:
    """Değişikliğin GETİRDİĞİ bulgular: 'sonra'da olup 'önce'de olmayanlar (kimliğe göre).

    'önce' bulguları, değişikliksiz denetimle (önce → önce) bulunur. Örnek: Fırat'ta bir kablo
    silinince yalnız o silmenin yarattığı izole cihaz uyarısı döner, eskiden izole olanlar dönmez.
    """
    eski = {b.kimlik for b in denetle(kurallar, once, once, [])}
    return [b for b in denetle(kurallar, once, sonra, degisiklikler) if b.kimlik not in eski]
