"""Ağ modeli: bir kampüsün bellekteki hâli ve ona değişiklik uygulama.

Neden var? Bir yazma isteği gelince önce "değişiklik yapılırsa ağ ne olur?" sorusu cevaplanmalı:
kurallar (alan/kurallar.py) değişiklikten ÖNCEKİ ve SONRAKİ modeli karşılaştırır, HATA varsa
hiçbir şey veritabanına yazılmaz. Bunun için değişiklik önce bellekteki bir KOPYAYA uygulanır.

Aynı sınıf H4'te taslak karşılaştırmasını da yapacak: mevcut model + taslağın değişiklik listesi
= "sonra" modeli (ADR-009). Bu yüzden uygula() değişiklik listesini alır, tek tek işlem değil.

Saf Python: veritabanı ve dosya bilmez. Satırlar CSV sütun adlarıyla düz sözlüklerdir
(alan/graf.py'nin beklediği biçim).

Örnek:
    once = AgModeli(binalar, cihazlar, baglantilar)
    sonra = once.uygula([("baglanti", Degisiklik("sil", "L0047", None))])   # MUH'un birincil hattı
    once.ozet  → {"spof": 25, "yedeksiz_bina": 11, "asiri_abonelik_20_1": 9, "cevrimdisi_bina": 0}
    sonra.ozet → {"spof": 27, "yedeksiz_bina": 12, ...}
    once değişmez (yeni nesne döner).
"""
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any

from backend.app.alan.ag_kapsami import kapsam_disi_kodlar
from backend.app.alan.bina_hesabi import VERI_MERKEZI_TURU, binalari_yenile, hesaplanan_sutunlar
from backend.app.alan.depo_arayuzu import DepoArayuzu, Satir, VarlikDegisikligi
from backend.app.alan.fark import Degisiklik, farki_uygula
from backend.app.alan.graf import Ctx, uplinks, veri_merkezi_bul
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.alan.kablo_turu import kablo_turu_sec
from backend.app.alan.kapasite import capacity_ext
from backend.app.alan.port_dolulugu import PortDurumu, port_kapasitesi, port_kullanimi
from backend.app.alan.senaryolar import spof

# Varlık → satırlardaki anahtar sütun (kod). Değişiklik listesi bu anahtarla satır bulur.
VARLIK_ANAHTARI = {"bina": "kod", "cihaz": "device_id", "baglanti": "link_id"}


@dataclass(frozen=True)
class AgModeli:
    """Bir kampüsün binaları, cihazları ve bağlantıları (değişmez; değiştirmek = yeni model).

    Neden frozen? Önbellekteki "önce" modeli bir yazmada yanlışlıkla değiştirilirse
    karşılaştırma ve uyarılar sessizce yanlış olurdu. uygula() hep yeni nesne döndürür.

    ayar          : kampüsün kural katsayıları (K1–K9). Verilirse uygula() binaların hesaplanan
                    sütunlarını yeniler (2 Aralık, H2 2b). None: yenileme yok; küçük analiz testleri
                    (yalnız kapasite sütunları olan satırlar) için.
    elle_degerler : bina kodu → kuralın yerine geçen elle değerler (Fırat'ta BIDB; ADR-019).
    katalog       : kullanılabilir cihaz modelleri ({model, tur, port_sayisi, ...}; H2 3a).
    kablolar      : kablo türleri (H2 4b; kablo–mesafe kuralı, alan/kablo_turu.py).
    cihaz_modelleri: cihaz kodu → katalog modeli. Neden satırda değil? Cihaz satırları devices.csv
                    biçimindedir (model sütunu yok); satıra eklemek dışa aktarılan CSV'yi ve golden
                    master'ı değiştirirdi. Değişiklik verisindeki "model" anahtarı buraya taşınır.
    """
    binalar: list[Satir]
    cihazlar: list[Satir]
    baglantilar: list[Satir]
    ayar: KampusAyarlari | None = None
    elle_degerler: dict[str, dict[str, int]] = field(default_factory=dict)
    katalog: tuple[dict[str, Any], ...] = ()
    cihaz_modelleri: dict[str, str] = field(default_factory=dict)
    kablolar: tuple[dict[str, Any], ...] = ()

    @classmethod
    def depodan(cls, depo: DepoArayuzu) -> "AgModeli":
        return cls(depo.binalar(), depo.cihazlar(), depo.baglantilar())

    def satirlar(self, varlik: str) -> list[Satir]:
        """'bina' | 'cihaz' | 'baglanti' satırları."""
        return {"bina": self.binalar, "cihaz": self.cihazlar, "baglanti": self.baglantilar}[varlik]

    def bul(self, varlik: str, kod: str) -> Satir | None:
        """Kodu verilen satır; yoksa None."""
        anahtar = VARLIK_ANAHTARI[varlik]
        return next((s for s in self.satirlar(varlik) if s[anahtar] == kod), None)

    def uygula(self, degisiklikler: Sequence[VarlikDegisikligi]) -> "AgModeli":
        """Değişiklikleri sırayla uygular, YENİ model döndürür (self değişmez).

        Her varlığın değişiklikleri kendi sırasıyla alan/fark.py: farki_uygula'ya verilir
        (Senaryo B taslağını dışa aktarırken kullanılan fonksiyonun aynısı). Varlıklar arası
        sıra satır listelerini etkilemez; "silinen binanın cihazı kaldı mı" gibi tutarlılık
        soruları uygula'nın değil kuralların işidir.
        Uygulanamayan değişiklik (olmayan satırı güncellemek) FarkHatasi verir.

        ayar varsa yeni modelin bina satırlarındaki 12 hesaplanan sütun (eszamanli, ap, yedek ...)
        yeniden hesaplanır (bina_hesabi.binalari_yenile). Neden? Kullanıcı sayısı değişen binanın
        20:1 hesabı ve yanıttaki bina kaydı eski değerlerle yapılmasın; sonuç, kaydettikten sonra
        SqlDeposu'nun okuyacağı satırla aynıdır.
        """
        bilinmeyen = {v for v, _ in degisiklikler} - VARLIK_ANAHTARI.keys()
        if bilinmeyen:
            raise ValueError(f"bilinmeyen varlık: {sorted(bilinmeyen)}")
        modeller, degisiklikler = _modelleri_ayir(self.cihaz_modelleri, degisiklikler)
        elle_degerler, degisiklikler = _elle_degerleri_ayir(self.elle_degerler, degisiklikler)
        yeni = {}
        for varlik, anahtar in VARLIK_ANAHTARI.items():
            bunlar = [d for v, d in degisiklikler if v == varlik]
            yeni[varlik] = farki_uygula(self.satirlar(varlik), bunlar, anahtar) if bunlar else self.satirlar(varlik)
        kodlar = {b["kod"] for b in yeni["bina"]}
        elle = {k: v for k, v in elle_degerler.items() if k in kodlar}   # silinen binanınki düşer
        ara = AgModeli(yeni["bina"], yeni["cihaz"], yeni["baglanti"], self.ayar, elle, self.katalog, modeller,
                       self.kablolar)
        if self.ayar is None:
            return ara
        return AgModeli(binalari_yenile(ara.binalar, ara.bina_hesabi), ara.cihazlar, ara.baglantilar,
                        self.ayar, elle, self.katalog, modeller, self.kablolar)

    def katalog_modeli(self, model: str) -> dict[str, Any] | None:
        """Adı verilen katalog kaydı; yoksa None."""
        return next((k for k in self.katalog if k["model"] == model), None)

    def cihaz_modeli(self, kod: str) -> str | None:
        """Cihazın katalog modeli: kayıtlı model; yoksa türünün varsayılanı (katalog boşsa None)."""
        cihaz = self.bul("cihaz", kod)
        if cihaz is None:
            return None
        return self.cihaz_modelleri.get(kod) or self.varsayilan_model(cihaz["device_type"])

    @cached_property
    def port_durumu(self) -> dict[str, PortDurumu]:
        """Cihaz kodu → port doluluğu (H2-K6; alan/port_dolulugu.py). Kapasite cihazın modelinden."""
        kullanim = port_kullanimi(self.baglantilar)
        return {d["device_id"]: PortDurumu(kullanim[d["device_id"]],
                                           port_kapasitesi(self.katalog_modeli(self.cihaz_modeli(d["device_id"]) or "")))
                for d in self.cihazlar}

    def kablo_turu(self, l: Satir) -> dict[str, Any] | None:
        """Hattın kablo türü kaydı (alan/kablo_turu.py; veritabanına yazılanla aynı kural). Kablo listesi
        yoksa (CSV deposu, küçük testler) ya da eşleşme yoksa None."""
        if not self.kablolar:
            return None
        binasi = self._cihaz_binasi
        try:
            return kablo_turu_sec(l["link_type"], l["bandwidth_gbps"],
                                  binasi.get(l["source_device"]) == binasi.get(l["target_device"]), self.kablolar,
                                  l.get("fiber_length_m"))
        except (ValueError, KeyError):
            return None

    @cached_property
    def _cihaz_binasi(self) -> dict[str, str]:
        return {d["device_id"]: d["building_id"] for d in self.cihazlar}

    @cached_property
    def kapsam_disi(self) -> frozenset[str]:
        """Ağ kapsamı dışındaki binalar (ADR-035, alan/ag_kapsami.py): analiz uyarılarına ve özet sayaçlarına girmez."""
        return kapsam_disi_kodlar(self.binalar)

    @cached_property
    def spof_listesi(self) -> list[dict[str, Any]]:
        """Tek hata noktaları (alan/senaryolar.py: spof). Özet ve SPOF kuralı paylaşır; model başına bir kez.
        Kapsam dışı binalar listeden çıkarılır (ADR-035); yalnız onları koparan eleman SPOF sayılmaz."""
        if not self.kapsam_disi:
            return spof(self.ctx)
        sonuc = []
        for x in spof(self.ctx):
            binalar = [b for b in x["cevrimdisi_bina"] if b not in self.kapsam_disi]
            if binalar:
                sonuc.append({**x, "cevrimdisi_bina": binalar})
        return sonuc

    @cached_property
    def asiri_abonelik(self) -> list[str]:
        """Aktif-pasif çalışmada 20:1'i aşan binalar (alan/kapasite.py). Özet ve 20:1 kuralı paylaşır."""
        return [b for b in capacity_ext(self.ctx)["ihlal_20_1_aktif_pasif"] if b not in self.kapsam_disi]

    def varsayilan_model(self, tur: str) -> str | None:
        """Türün varsayılan modeli: katalogda o türün İLK kaydı (genel tohum önce gelir). Yoksa None."""
        return next((k["model"] for k in self.katalog if k["tur"] == tur), None)

    @property
    def kural_ayari(self) -> KampusAyarlari:
        """Kuralların kullandığı ayar: modelin ayarı, yoksa varsayılan (Fırat) ayarlar."""
        return self.ayar or KampusAyarlari()

    @cached_property
    def veri_merkezi(self) -> str | None:
        """Veri merkezi binası: tur'u 'Veri merkezi' olan bina (veritabanındaki veri_merkezi_mi işaretiyle
        aynı tanım); yoksa kural (graf.veri_merkezi_bul: en çok çekirdek + sunucu switch'i).
        Neden önce tur? Yeni bir kampüste veri merkezi binası, çekirdek switch'ler eklenmeden önce de
        bellidir; SqlDeposu.binalar() da önce işarete bakar."""
        return (next((b["kod"] for b in self.binalar if b.get("tur") == VERI_MERKEZI_TURU), None)
                or veri_merkezi_bul(self.cihazlar))

    @cached_property
    def bina_hesabi(self) -> dict[str, dict[str, Any]]:
        """Bina kodu → hesaplanan sütunlar + ap_onerilen/sw_onerilen (alan/bina_hesabi.py).

        Yalnız kullanıcı ve kat sayısı olan satırlar hesaplanır (gerçek kampüs satırlarında hep var;
        küçük analiz testlerinin satırlarında yok). Kurallar (K2/K5/K7 uyarıları) ve yanıttaki
        bina kaydı bunu kullanır."""
        girdi = [b for b in self.binalar if b.get("kullanici", "") != "" and b.get("kat", "") != ""]
        if not girdi:
            return {}
        return hesaplanan_sutunlar(girdi, self.elle_degerler, self.cihazlar, self.baglantilar,
                                   self.veri_merkezi, self.kural_ayari)

    @cached_property
    def ctx(self) -> Ctx:
        """Etki analizi bağlamı (alan/graf.py). İlk istekte kurulur, sonra saklanır."""
        return Ctx(self.binalar, self.cihazlar, self.baglantilar)

    @cached_property
    def ozet(self) -> dict[str, Any]:
        """Tasarım özeti: yazma yanıtında önce/sonra karşılaştırılan üç sayı (plan bölüm 5).

        - spof: tek başına arızası bir binayı tamamen çevrimdışı bırakan eleman sayısı
          (alan/senaryolar.py: spof; doğrulama raporundaki 25 ile aynı hesap).
        - yedeksiz_bina: bina hattı (BUILDING_UPLINK) olup birincil ve yedekten biri eksik olan bina
          sayısı (veri merkezi hariç). Neden "biri eksik", "yedeği yok" değil? Birincil hattı silinip
          yalnız yedeği kalan bina da tek hatlıdır (ölçüldü: Fırat'ta L0047 silinince MUH böyle kalır).
          Not: K7'ye göre yedek GEREKİP GEREKMEDİĞİNE bakmaz; o ayrım 2a'da (bina_hesabi) gelecek.
        - asiri_abonelik_20_1: aktif-pasif çalışmada 20:1 eşiğini aşan bina sayısı (en kötü durum).
        - cevrimdisi_bina: arıza OLMADAN da çevrimdışı olan bina sayısı (ör. AP kablosu silinmiş).
          Neden? spof bu binaları saymaz (senaryolar.spof); bu sayı olmasa bir binayı koparan
          değişiklik özette "SPOF azaldı" diye iyileşme gibi görünürdü.
        Fırat'ta ölçüm: spof hesabı ~0,2 sn; cached_property sayesinde model başına bir kez.
        """
        birincil, yedek = uplinks(self.ctx)
        return {
            "spof": len(self.spof_listesi),
            "yedeksiz_bina": sum(1 for b in birincil.keys() ^ yedek.keys()
                                 if b != self.ctx.veri_merkezi and b not in self.kapsam_disi),
            "asiri_abonelik_20_1": len(self.asiri_abonelik),
            "cevrimdisi_bina": sum(1 for b in self.ctx.impact()["cevrimdisi"] if b not in self.kapsam_disi),
        }


def _elle_degerleri_ayir(elle: dict[str, dict[str, int]], degisiklikler: Sequence[VarlikDegisikligi]
                         ) -> tuple[dict[str, dict[str, int]], list[VarlikDegisikligi]]:
    """Bina değişikliklerindeki "elle_degerler" anahtarını satırdan ayırır (ADR-039; "model" ile aynı yaklaşım):
    satır topoloji.csv biçiminde kalır, SqlDeposu aynı anahtarı bina.elle_degerler sütununa yazar."""
    yeni, temiz = dict(elle), []
    for varlik, d in degisiklikler:
        if varlik == "bina" and d.veri and "elle_degerler" in d.veri:
            yeni[d.kod] = d.veri["elle_degerler"]
            d = Degisiklik(d.islem, d.kod, {k: v for k, v in d.veri.items() if k != "elle_degerler"})
        temiz.append((varlik, d))
    return yeni, temiz


def _modelleri_ayir(modeller: dict[str, str], degisiklikler: Sequence[VarlikDegisikligi]
                    ) -> tuple[dict[str, str], list[VarlikDegisikligi]]:
    """Cihaz değişikliklerindeki "model" anahtarını satırdan ayırıp cihaz → model haritasına yazar.
    Silinen cihazın modeli haritadan düşer. Satırlar devices.csv biçiminde kalır (veritabanından
    okunacak satırla aynı). SqlDeposu aynı anahtarı cihaz.katalog_id'ye yazar."""
    yeni = dict(modeller)
    temiz: list[VarlikDegisikligi] = []
    for varlik, d in degisiklikler:
        if varlik == "cihaz":
            if d.islem == "sil":
                yeni.pop(d.kod, None)
            elif d.veri and "model" in d.veri:
                yeni[d.kod] = d.veri["model"]
                d = Degisiklik(d.islem, d.kod, {k: v for k, v in d.veri.items() if k != "model"})
        temiz.append((varlik, d))
    return yeni, temiz
