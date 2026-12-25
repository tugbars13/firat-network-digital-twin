"""Kampüs okuma servisi: bir kampüsün modelini kurar ve API'nin okuma işlerini yapar.

Neden var? Eskiden bu hesaplar main.py'deydi (global BLD/DEVICES/LINKS/CTX). Katmanlı mimaride
API yalnız yönlendirir (ADR-003); "binaları arayüze hangi biçimde ver", "arıza etkisini
hesapla ve binaları ayakta/kısmi/çevrimdışı diye sınıfla" gibi işler servis katmanındadır.
Kod main.py'den BİREBİR taşındı (ADR-007: önce taşı, sonra değiştir); API yanıtları aynı kaldı
(golden master, tests/firat/test_firat_api.py).

Servis depoyu yalnız DepoArayuzu olarak bilir: CSV mi veritabanı mı, umursamaz.

Önbellek: Ctx (networkx grafı) kurmak ve veritabanından 1.400 satır okumak her istekte
tekrarlanmasın diye kampüs modeli kod başına bir kez kurulur. Her başarılı yazma
(servisler/topoloji_servisi.py) o kampüsün önbelleğini temizler (temizle()); bir sonraki
okuma veritabanından taze model kurar.
Bedeli: API açıkken komut satırından 'ice --yeniden' yapılırsa uvicorn yeniden başlatılmalıdır
(o yazma API'den geçmediği için önbellek haberdar olmaz).
"""
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from threading import Lock
from typing import Any

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.bina_hesabi import KENDI_BINASI, VERI_MERKEZI_METNI, elle_degerleri_ayikla
from backend.app.alan.ag_kapsami import kapsam_disi_kodlar, kapsamda_mi
from backend.app.alan.ag_profili import ag_bolumu, etiket_onceligi, etiket_seviyesi
from backend.app.alan.analiz import N1_TUR_ADI, kapasite_tablosu, n1_adaylari, n1_tablosu
from backend.app.alan.katalog import kullanim_sayilari
from backend.app.alan.kurallar import VARSAYILAN_KURALLAR, Bulgu, Seviye, denetle
from backend.app.alan.depo_arayuzu import DepoArayuzu, Satir, YazilabilirDepo
from backend.app.alan.graf import Ctx
from backend.app.alan.yedek_gecisi import yedek_gecisi

# Binalar arası omurga bağlantı türleri (haritada/3B'de çizilenler)
BACKBONE = ("BUILDING_UPLINK", "DIST_CORE", "CORE_INTERCONNECT", "SERVER_UPLINK")


class BilinmeyenOge(ValueError):
    """Senaryoda kampüste olmayan cihaz ya da bağlantı kodu var. ayrinti API'de 400 gövdesi olur."""

    def __init__(self, ayrinti: dict[str, list[str]]):
        super().__init__(ayrinti)
        self.ayrinti = ayrinti


@dataclass
class KampusModeli:
    """Bir kampüsün bellekteki modeli: satırlar + etki analizi bağlamı (Ctx).

    Örnek: m = KampusModeli.yukle("firat", CsvDeposu(Path("data")))
           len(m.cihazlar) → 733
    """
    kod: str
    depo: DepoArayuzu
    binalar: list[Satir]
    cihazlar: list[Satir]
    baglantilar: list[Satir]
    ctx: Ctx = field(repr=False)
    baglanti_kodlari: set[str] = field(repr=False)

    @classmethod
    def yukle(cls, kod: str, depo: DepoArayuzu) -> "KampusModeli":
        b, c, l = depo.binalar(), depo.cihazlar(), depo.baglantilar()
        return cls(kod, depo, b, c, l, Ctx(b, c, l), {x["link_id"] for x in l})

    @cached_property
    def ag(self) -> AgModeli:
        """Yazma işlerinin "önce" modeli (alan/ag_modeli.py). Önbellekteki kampüs modeliyle birlikte
        saklandığı için tasarım özeti (SPOF hesabı ~0,2 sn) her yazmada yeniden hesaplanmaz.
        Yazılabilir depoda kampüsün ayarı ve elle değerleri de verilir: "sonra" modeli hesaplanan bina
        sütunlarını bunlarla yeniler (H2 2b). Salt okunur depoya zaten yazılamaz (405)."""
        if isinstance(self.depo, YazilabilirDepo):
            return AgModeli(self.binalar, self.cihazlar, self.baglantilar, self.depo.ayarlar(),
                            self.depo.elle_degerler(), tuple(self.depo.katalog()), self.depo.cihaz_modelleri(),
                            tuple(self.depo.kablolar()))
        # Salt okunur depo (CSV): elle değerler satırın deger_turu sütunundan okunur (CSV asıl kaynaktır; içe
        # aktarma da böyle yapar). Yoksa /uyarilar BIDB için yanlış K5 uyarısı verirdi (CSV ≠ SQL). 4b, 2 Aralık.
        # Kablo türleri: CSV'de tablo yok, içe aktarmanın tohum listesi (CsvDeposu.kablolar). Neden gerekli? Bağlantı
        # okumasındaki kablo_turu alanı (3 Aralık) ve kablo–mesafe kuralı CSV'de de veritabanındakiyle aynı olsun.
        elle = {b["kod"]: e for b in self.binalar if (e := elle_degerleri_ayikla(b))}
        return AgModeli(self.binalar, self.cihazlar, self.baglantilar, elle_degerler=elle,
                        kablolar=tuple(self.depo.kablolar()))

    @cached_property
    def kapasite_analizi(self) -> dict[str, Any]:
        """Bina başına 20:1 tablosu (H3 P8a; alan/analiz.py). Neden burada (cached_property)? Model önbellekte
        tutulduğu için analiz bir kez hesaplanır; her yazma modeli önbellekten attığı için sonuç da kendiliğinden
        temizlenir (ayrı bir önbellek ve temizleme kodu gerekmez)."""
        return kapasite_tablosu(self.ctx, {b["kod"]: b.get("ad") or b["kod"] for b in self.binalar},
                                kapsam_disi_kodlar(self.binalar))

    @cached_property
    def yedeklilik_analizi(self) -> dict[str, Any]:
        """N-1: her dağıtım, çekirdek ve sunucu switch'i TEK BAŞINA arızalı sayılır (H3 P8a). Her satır /senaryo'nun
        aynı arızadaki sonucundan gelir (senaryo_etkisi: Ctx.impact + yedek_gecisi); kural kopyalanmaz.
        Fırat'ta 7 senaryo (3 dağıtım + 2 çekirdek + 2 sunucu switch'i), toplam ~0,01 sn; önbellekte bir kez."""
        satirlar = []
        for d in n1_adaylari(self.ctx):
            e = senaryo_etkisi(self, [d], [])
            satirlar.append({
                "arizali": d, "tur": self.ctx.dev[d]["device_type"], "tur_adi": N1_TUR_ADI[self.ctx.dev[d]["device_type"]],
                "bina": self.ctx.dev[d]["building_id"],
                "kopan_binalar": e["cevrimdisi_binalar"], "kismi_binalar": e["kismi_binalar"],
                "yedege_gecen_binalar": e["yedege_gecen_binalar"], "devreye_giren_yedekler": e["devreye_giren_yedekler"],
                "erisilemeyen_cihaz": len(e["kopan_cihazlar"]), "kaybedilen_ap": e["kaybedilen_ap"],
            })
        return {"satirlar": n1_tablosu(satirlar),
                "siralama": "kopan bina, erişilemeyen cihaz, kısmi bina, yedeğe geçen bina (çoktan aza); eşitlikte kod"}

    @cached_property
    def bina_sekilleri(self) -> dict[str, Any] | None:
        """3B taban şekilleri; ilk istekte okunur (yalnız 3B görünüm ister)."""
        return self.depo.bina_sekilleri()

    @cached_property
    def sinir(self) -> dict[str, Any] | None:
        """Kampüs sınırı (ADR-034); ilk istekte okunur (yalnız Harita ister). Bilinmiyorsa None."""
        return self.depo.sinir()

    @cached_property
    def zemin(self) -> dict[str, Any] | None:
        """Kampüs zemini (yalnız 3B ister; ilk istekte okunur). Yoksa None."""
        return self.depo.zemin()


class KampusOnbellegi:
    """Kampüs modellerini kod başına bir kez kurar ve saklar.

    depo_fabrikasi: kampüs kodundan depo üreten fonksiyon (CSV ya da SQL; main/api seçer).
    Kilit: uvicorn istekleri iş parçacıklarında çalıştırır; aynı kampüs iki kez kurulmasın.
    """

    def __init__(self, depo_fabrikasi: Callable[[str], DepoArayuzu]):
        self._fabrika = depo_fabrikasi
        self._modeller: dict[str, KampusModeli] = {}
        self._kilit = Lock()

    def getir(self, kod: str) -> KampusModeli:
        """Kampüs modelini verir. Kampüs yoksa KampusBulunamadi (fabrikadan), veritabanına
        ulaşılamazsa sqlalchemy OperationalError yükselir; API bunları 404/503'e çevirir."""
        with self._kilit:
            if kod not in self._modeller:
                self._modeller[kod] = KampusModeli.yukle(kod, self._fabrika(kod))
            return self._modeller[kod]

    def temizle(self, kod: str | None = None) -> None:
        """Önbelleği boşaltır (kod verilirse yalnız o kampüsü). H2'de yazma işlemlerinden sonra."""
        with self._kilit:
            if kod is None:
                self._modeller.clear()
            else:
                self._modeller.pop(kod, None)


# --- okuma işleri (main.py'den birebir taşındı) ---------------------------------------------

def _int(x):
    """CSV metnini sayıya çevirir; sayı değilse olduğu gibi bırakır (eski main.py davranışı)."""
    try:
        return int(x)
    except (TypeError, ValueError):
        return x


def ozet(m: KampusModeli) -> dict[str, Any]:
    """Envanter özeti: bina/cihaz/bağlantı sayıları ve türlere göre dağılım."""
    return {
        "bina": len(m.binalar),
        "cihaz": len(m.cihazlar),
        "baglanti": len(m.baglantilar),
        "cihaz_turleri": dict(Counter(d["device_type"] for d in m.cihazlar)),
        "baglanti_turleri": dict(Counter(l["link_type"] for l in m.baglantilar)),
    }


def bina_gorunumu(b: Satir) -> dict[str, Any]:
    """Tek bina satırı → arayüz biçimi (sayılar sayı, konum float, yedek_hat bool).
    (2 Aralık'ta binalar_gorunumu'ndan ayrıldı; yazma yanıtındaki bina kaydı da bunu kullanır.)"""
    return {
        "kod": b["kod"], "ad": b["ad"], "tur": b["tur"], "kat": _int(b["kat"]),
        "kullanici": _int(b["kullanici"]), "ap": _int(b["ap"]), "switch": _int(b["sw"]),
        "bolge": b["bolge"], "yerleske": b["yerleske"],
        "yedek_hat": b["yedek"] not in ("Yok", "—"),
        "enlem": float(b["enlem"]), "boylam": float(b["boylam"]),
        # ADR-035: ağ kapsamı (sütun yoksa kapsamda) ve adın kaynağı (yalnız haritadan kurulan kampüste; yoksa None)
        "ag_kapsaminda": kapsamda_mi(b), "ad_kaynagi": b.get("ad_kaynagi") or None,
        # ADR-045: harita etiketinin seviyesi (1 genel, 2 orta, 3 yakın görünümde) ve seviye içindeki sırası (küçük önce)
        "etiket_seviyesi": etiket_seviyesi(b["ad"], kapsamda_mi(b), b.get("birincil") == KENDI_BINASI),
        "etiket_onceligi": etiket_onceligi(b.get("birincil") == VERI_MERKEZI_METNI, b.get("birincil") == KENDI_BINASI),
        # ADR-044 ek 1: kurumsal ağdan ayrı bölüm ("Konut ağı (ayrı VLAN)"); yoksa None
        "ag_bolumu": bolum.ad if (bolum := ag_bolumu(b["ad"])) and kapsamda_mi(b) else None,
    }


def binalar_gorunumu(m: KampusModeli) -> list[dict[str, Any]]:
    """Binaları arayüzün beklediği biçimde verir (bina_gorunumu, veri sırasıyla)."""
    return [bina_gorunumu(b) for b in m.binalar]


def cihazlari_suz(m: KampusModeli, bina: str | None = None, tur: str | None = None) -> list[Satir]:
    """Cihazlar; bina kodu ve/veya türe göre süzülür."""
    out = m.cihazlar
    if bina:
        out = [d for d in out if d["building_id"] == bina]
    if tur:
        out = [d for d in out if d["device_type"] == tur]
    return out


def baglanti_gorunumu(ag: AgModeli, l: Satir) -> dict[str, Any]:
    """Yanıttaki bağlantı kaydı: links.csv satırı + kablo_turu (kablo türünün adı; bilinmiyorsa None).

    Neden? Mantıksal ekran (H3) kabloyu türüyle gösterir, maliyet (H4) türün metre fiyatını kullanır; fiyat ve
    sınır GET .../katalog/kablolar'dan ada göre bulunur. Neden satıra yazılmıyor? Satır links.csv biçimidir;
    satıra eklemek dışa aktarılan CSV'yi değiştirirdi. Tür, veritabanına yazılanla aynı kuralla seçilir
    (alan/kablo_turu.py; 763 hatta model = veritabanı, tests/firat/test_firat_uyarilar.py)."""
    k = ag.kablo_turu(l)
    return {**l, "kablo_turu": k["ad"] if k else None}


def baglantilari_suz(m: KampusModeli, hepsi: bool = False) -> list[dict[str, Any]]:
    """Varsayılan: yalnız omurga (binalar arası) bağlantılar; hepsi=True: tamamı. Her kayıtta kablo_turu var."""
    secilen = m.baglantilar if hepsi else [l for l in m.baglantilar if l["link_type"] in BACKBONE]
    return [baglanti_gorunumu(m.ag, l) for l in secilen]


def senaryo_etkisi(m: KampusModeli, arizali_cihazlar: list[str], kopan_baglantilar: list[str]) -> dict[str, Any]:
    """Arıza senaryosunun etkisi. Hesap alan/graf.py: Ctx.impact ile yapılır (doğrulayıcıyla aynı).
    Bina durumu: hiç AP'si (AP'siz binada switch'i) ayakta değilse 'cevrimdisi', bir kısmı ya da uç cihazı düştüyse 'kismi'.
    Ek (ADR-032): kopan cihazlar, yedeğe geçen binalar ve devreye giren yedek hatlar (alan/yedek_gecisi.py);
    Mantıksal ekran bunları renklendirir, kendisi hesaplamaz. Eski alanlar ve değerleri aynen kalır."""
    bad_d = [x for x in arizali_cihazlar if x not in m.ctx.dev]
    bad_l = [x for x in kopan_baglantilar if x not in m.baglanti_kodlari]
    if bad_d or bad_l:
        raise BilinmeyenOge({"bilinmeyen_cihaz": bad_d, "bilinmeyen_baglanti": bad_l})
    imp = m.ctx.impact(drop_nodes=set(arizali_cihazlar), drop_links=set(kopan_baglantilar))
    durum = {}
    for b, v in imp["bina"].items():
        if b in imp["cevrimdisi"]:
            durum[b] = "cevrimdisi"
        elif v["ap_ok"] < v["ap_n"] or v["cihaz_kayip"]:
            durum[b] = "kismi"
        else:
            durum[b] = "ayakta"
    return {
        "cevrimdisi_binalar": imp["cevrimdisi"],
        "kismi_binalar": sorted(b for b, d in durum.items() if d == "kismi"),
        "kaybedilen_ap": imp["ap_kayip"],
        "kaybedilen_uc_cihaz": imp["cihaz_kayip"],
        "bina_durumu": durum,
        **yedek_gecisi(m.ctx, set(arizali_cihazlar), set(kopan_baglantilar)),
    }


def katalog_gorunumu(katalog: list[dict[str, Any]], m: KampusModeli) -> list[dict[str, Any]]:
    """Katalog + seçili kampüsteki kullanım sayısı (H3 P7a). Sayım alan/katalog.py: kullanim_sayilari; cihazın
    modeli kayıtlıysa o, yoksa türünün varsayılanı (CSV = SQL). Neden kampüs modelinden (önbellek)? Cihaz listesi
    ve model eşlemesi zaten orada; her katalog isteğinde 733 cihaz yeniden okunmaz."""
    sayilar = kullanim_sayilari(katalog, m.cihazlar, m.ag.cihaz_modelleri)
    return [{**k, "kullanim": sayilar[k["model"]]} for k in katalog]


def uyarilar(m: KampusModeli) -> dict[str, Any]:
    """Kampüsün ŞU ANKİ bütün tasarım bulguları (UC-07; H2-K14: /uyarilar parça 4'te).

    Yazma yanıtlarındaki kuralların aynısı (alan/kurallar.py: VARSAYILAN_KURALLAR) değişikliksiz çalıştırılır:
    SPOF, 20:1, eksik yedek hat (K7), AP/switch önerinin altında (K2/K5), izole cihaz, kablo–mesafe, port aşımı
    (içe aktarılan veri, karar 6) ve veri tutarlılığı (IP, kat, veri merkezi, üst hat). Yazma yanıtı "bu
    değişikliğin getirdiklerini" gösterir; bu uç "şu an ne var"ı. Sıra: GECERSIZ, CAKISMA, UYARI; her biri
    kural sırasıyla. Fırat'ta 25 SPOF + 9 bina 20:1 (doğrulama raporuyla aynı).
    CSV deposunda katalog yok: port kuralları bulgu üretemez (kablo türleri tohum listesinden gelir, 3 Aralık).
    """
    ag = m.ag
    sira = {Seviye.GECERSIZ: 0, Seviye.CAKISMA: 1, Seviye.UYARI: 2}
    bulgular: list[Bulgu] = sorted(denetle(VARSAYILAN_KURALLAR, ag, ag, []), key=lambda b: sira[b.seviye])
    sayilar = dict(Counter(b.kural for b in bulgular))
    return {"uyarilar": bulgular, "sayilar": sayilar, "ozet": ag.ozet}
