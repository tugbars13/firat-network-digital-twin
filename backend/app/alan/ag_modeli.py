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
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from backend.app.alan.depo_arayuzu import DepoArayuzu, Satir, VarlikDegisikligi
from backend.app.alan.fark import farki_uygula
from backend.app.alan.graf import Ctx, uplinks
from backend.app.alan.kapasite import capacity_ext
from backend.app.alan.senaryolar import spof

# Varlık → satırlardaki anahtar sütun (kod). Değişiklik listesi bu anahtarla satır bulur.
VARLIK_ANAHTARI = {"bina": "kod", "cihaz": "device_id", "baglanti": "link_id"}


@dataclass(frozen=True)
class AgModeli:
    """Bir kampüsün binaları, cihazları ve bağlantıları (değişmez; değiştirmek = yeni model).

    Neden frozen? Önbellekteki "önce" modeli bir yazmada yanlışlıkla değiştirilirse
    karşılaştırma ve uyarılar sessizce yanlış olurdu. uygula() hep yeni nesne döndürür.
    """
    binalar: list[Satir]
    cihazlar: list[Satir]
    baglantilar: list[Satir]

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
        """
        bilinmeyen = {v for v, _ in degisiklikler} - VARLIK_ANAHTARI.keys()
        if bilinmeyen:
            raise ValueError(f"bilinmeyen varlık: {sorted(bilinmeyen)}")
        yeni = {}
        for varlik, anahtar in VARLIK_ANAHTARI.items():
            bunlar = [d for v, d in degisiklikler if v == varlik]
            yeni[varlik] = farki_uygula(self.satirlar(varlik), bunlar, anahtar) if bunlar else self.satirlar(varlik)
        return AgModeli(yeni["bina"], yeni["cihaz"], yeni["baglanti"])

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
            "spof": len(spof(self.ctx)),
            "yedeksiz_bina": sum(1 for b in birincil.keys() ^ yedek.keys() if b != self.ctx.veri_merkezi),
            "asiri_abonelik_20_1": len(capacity_ext(self.ctx)["ihlal_20_1_aktif_pasif"]),
            "cevrimdisi_bina": len(self.ctx.impact()["cevrimdisi"]),
        }
