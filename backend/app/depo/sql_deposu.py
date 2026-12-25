"""SQL deposu: bir kampüsün verisini PostgreSQL'den okur ve CsvDeposu ile AYNI biçimde verir.

Neden var? ADR-008 (Repository): API ve doğrulayıcı "veri nereden geliyor" sorusunu bilmez,
yalnız DepoArayuzu'nu bilir. CsvDeposu dosyadan, SqlDeposu veritabanından okur; ikisi de
aynı sözlükleri (CSV sütun adları, metin değerler, aynı sıra) döndürür. Böylece analiz kodu
(alan/graf.py) ve API hiç değişmeden veritabanına geçer.

"Aynı biçim" nasıl sağlanıyor?
- Ters eşleme tek yerde: depo/aktarim_eslemesi.kayittan_satira (içe aktarmanın tersi).
  Burada sütun adı ya da tür dönüşümü yeniden yazılmaz (kod tekrarı yok).
- Sütun sırası: içe aktarırken kampus.ek.csv_basliklari'na yazılan asıl CSV başlıkları.
- Satır sırası: id sırası. İçe aktarma satırları CSV sırasıyla eklediği için id sırası = CSV sırası.
  (veri_merkezi_bul gibi kurallar eşitlikte sıraya baktığı için bu önemlidir.)

Neden her metot kendi kısa oturumunu açıyor? Okumalar tek seferliktir; oturumu dışarıdan almak,
FastAPI dışındaki kullanıcıları (doğrulayıcı, dışa aktarma, testler) oturum yönetmeye zorlardı.
Yazma (H2, ADR-017) da tek metottur: uygula(değişiklik listesi) kendi oturumunu açar ve listenin
tamamını TEK işlemde yazar; servis işlem sınırını düşünmek zorunda kalmaz.

Örnek:
    depo = SqlDeposu(motor(), "firat")
    depo.cihazlar()[0] → {"device_id": "BIDB-CS01", "device_name": "Çekirdek switch'i 1", ...}
"""
import logging
from decimal import Decimal
from collections.abc import Sequence
from typing import Any

from psycopg import errors as pg_hatalari
from sqlalchemy import Engine, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased
from sqlmodel import Session

from backend.app.alan.bina_hesabi import HESAPLANAN_SUTUNLAR, VERI_MERKEZI_TURU, hesaplanan_sutunlar
from backend.app.alan.bina_eslesme import ONCEKI_DEGER
from backend.app.alan.bina_sekli import sekli_adlandir, sekli_kaydir, sekli_yukselt
from backend.app.alan.depo_arayuzu import KampusBulunamadi, Satir, VarlikDegisikligi
from backend.app.alan.graf import veri_merkezi_bul
from backend.app.alan.fark import Degisiklik
from backend.app.alan.hatalar import Cakisma, GecersizIstek, KayitBulunamadi
from backend.app.alan.kablo_turu import kablo_turu_sec
from backend.app.alan.kampus_ayarlari import KampusAyarlari
from backend.app.depo.aktarim_eslemesi import (BAGLANTI_ESLEMI, BINA_ESLEMI, CIHAZ_ESLEMI,
                                               CIHAZ_KATALOGU, FIYAT_KAYNAGI, KABLO_TURLERI,
                                               VARSAYILAN_BASLIKLAR, AktarimHatasi, Eslem,
                                               kablo_kaydi, katalog_kaydi, kayittan_satira,
                                               satirdan_kayda)
from backend.app.depo.sql_modelleri import (Baglanti, Bina, Cihaz, CihazKatalogu, KabloTuru, Kampus,
                                            Taslak, TaslakDegisiklik)

_log = logging.getLogger(__name__)

# Varlık → (tablo, CSV ⇄ tablo eşlemesi). Değişiklik verisi CSV sütun adlarıyla gelir (alan dili).
_VARLIKLAR: dict[str, tuple[type, Eslem]] = {
    "bina": (Bina, BINA_ESLEMI), "cihaz": (Cihaz, CIHAZ_ESLEMI), "baglanti": (Baglanti, BAGLANTI_ESLEMI)}
_VARLIK_ADI = {"bina": "Bina", "cihaz": "Cihaz", "baglanti": "Bağlantı"}
# Kod ile tutulan referans alanı → tablodaki kimlik sütunu ve hangi varlığın kodu olduğu
_REFERANSLAR = {"bina_kod": ("bina_id", "bina"), "kaynak_kod": ("kaynak_cihaz_id", "cihaz"),
                "hedef_kod": ("hedef_cihaz_id", "cihaz")}


def tohum_ekle(oturum: Session) -> tuple[int, int]:
    """Sentetik katalog ve kablo türlerinden EKSİK olanları ekler (genel: kampus_id boş).
    Ad zaten varsa dokunmaz; böylece tekrar çalıştırmak kopya üretmez (0002 göçündeki
    UNIQUE NULLS NOT DISTINCT bunu veritabanında da garanti eder). Commit etmez.
    (1 Aralık'ta servisler/aktarim_servisi.py'den taşındı: API'den kampüs eklerken de gerekiyor.)"""
    var_model = set(oturum.scalars(select(CihazKatalogu.model).where(CihazKatalogu.kampus_id.is_(None))))
    var_kablo = set(oturum.scalars(select(KabloTuru.ad).where(KabloTuru.kampus_id.is_(None))))
    yeni_m = [CihazKatalogu(**m, fiyat_kaynagi=FIYAT_KAYNAGI) for m in CIHAZ_KATALOGU if m["model"] not in var_model]
    yeni_k = [KabloTuru(**k, fiyat_kaynagi=FIYAT_KAYNAGI) for k in KABLO_TURLERI if k["ad"] not in var_kablo]
    oturum.add_all(yeni_m + yeni_k)
    oturum.flush()
    return len(yeni_m), len(yeni_k)


def _veritabani_hatasi(h: IntegrityError, islem: str) -> Exception | None:
    """YALNIZ bilinen kısıt ihlallerini alan hatasına çevirir (H2-K10); tanımadığı her şey için None
    döner ve çağıran asıl hatayı yükseltir (500, loglanır). Neden dar? Her veritabanı hatasını
    409/422'ye çevirmek, kod hatalarını (ör. eksik zorunlu alan = NOT NULL) "kullanıcı hatası" gibi
    gösterip gizlerdi. Bağlantı hataları (OperationalError) buraya hiç gelmez: main.py'de 503'tür.

        UNIQUE                        → 409  kod/IP zaten var
        FOREIGN KEY, ekle/güncelle    → 422  gövdedeki referans (bina, cihaz) yok
        FOREIGN KEY, sil              → 409  silinen kayda bağlı kayıtlar var (binada cihaz)
        CHECK                         → 422  değer kuralı (kat ≥ 1, kendine bağlantı ...)

    islem: hatanın oluştuğu değişikliğin işlemi ('ekle' | 'guncelle' | 'sil'). FK ihlalinin iki
    anlamı yalnız buna bakılarak ayrılır (her adımdan sonra flush yapıldığı için hata o adımdadır).
    Normalde servis/depo bunları önceden yakalar; bu, son savunma hattıdır."""
    mesaj = f"Veritabanı kuralı reddetti: {str(h.orig).splitlines()[0]}"
    if isinstance(h.orig, pg_hatalari.UniqueViolation):
        return Cakisma(mesaj)
    if isinstance(h.orig, pg_hatalari.ForeignKeyViolation):
        return Cakisma(mesaj) if islem == "sil" else GecersizIstek(mesaj)
    if isinstance(h.orig, pg_hatalari.CheckViolation):
        return GecersizIstek(mesaj)
    return None


class SqlDeposu:
    """Veritabanındaki tek bir kampüsten okuyan depo (DepoArayuzu'na uyar).

    motor      : SQLAlchemy motoru (asıl uygulamada altyapi/veritabani.motor(), testte test motoru).
    kampus_kod : URL'deki kampüs kodu ('firat'). Yoksa KampusBulunamadi (API'de 404).
    """

    def __init__(self, motor: Engine, kampus_kod: str):
        self.motor = motor
        self.kampus_kod = kampus_kod
        with Session(motor) as s:
            kampus = s.scalars(select(Kampus).where(Kampus.kod == kampus_kod)).one_or_none()
            if kampus is None:
                raise KampusBulunamadi(f"'{kampus_kod}' kodlu kampüs yok")
            self.kampus_id: int = kampus.id
            self._basliklar: dict[str, list[str]] = dict((kampus.ek or {}).get("csv_basliklari", {}))

    def basliklar(self) -> dict[str, list[str]]:
        """Asıl CSV'lerin sütun sırası: {'topoloji': [...], 'devices': [...], 'links': [...]}.
        Dışa aktarma, satır olmasa bile başlık satırını bunla yazar."""
        return {k: list(v) for k, v in self._basliklar.items()}

    def binalar(self) -> list[Satir]:
        """topoloji.csv satırları. Saklanan sütunlar tablodan; hesaplanan 12 sütun (eszamanli … deger_turu)
        SAKLANMAZ, burada alan/bina_hesabi.py ile cihaz ve bağlantılardan hesaplanır (H2-K3, ADR-019).
        Böylece bir AP ya da yedek hat eklenince 'ap', 'yedek' sütunları kendiliğinden güncel olur.
        Fırat'ta hesap = asıl CSV (Kanıt 1: dışa aktarılan dosya bayt bayt aynı)."""
        basliklar = self._basliklar.get("topoloji", [])
        with Session(self.motor) as s:
            kayitlar = list(s.scalars(select(Bina).where(Bina.kampus_id == self.kampus_id).order_by(Bina.id)))
            ayar = KampusAyarlari(**(s.get(Kampus, self.kampus_id).ayarlar or {}))
        satirlar = [kayittan_satira(b.model_dump(), BINA_ESLEMI, basliklar) for b in kayitlar]
        if not kayitlar:
            return satirlar
        cihazlar = self.cihazlar()
        girdi = [{"kod": b.kod, "kat": str(b.kat), "kullanici": str(b.kullanici), "kritik": str(b.kritik),
                  "bolge": b.bolge or ""} for b in kayitlar]
        # Veri merkezi: işaretli bina; işaret yoksa kural (graf.veri_merkezi_bul), içe aktarmayla aynı
        vm = next((b.kod for b in kayitlar if b.veri_merkezi_mi), None) or veri_merkezi_bul(cihazlar)
        hesap = hesaplanan_sutunlar(girdi, {b.kod: b.elle_degerler for b in kayitlar}, cihazlar,
                                    self.baglantilar(), vm, ayar)
        for satir, b in zip(satirlar, kayitlar):
            satir.update({s: hesap[b.kod][s] for s in HESAPLANAN_SUTUNLAR if s in satir})
        return satirlar

    def cihazlar(self) -> list[Satir]:
        with Session(self.motor) as s:
            sorgu = (select(Cihaz, Bina.kod).join(Bina, Cihaz.bina_id == Bina.id)
                     .where(Cihaz.kampus_id == self.kampus_id).order_by(Cihaz.id))
            return [kayittan_satira(c.model_dump() | {"bina_kod": bina_kod}, CIHAZ_ESLEMI,
                                    self._basliklar.get("devices", []))
                    for c, bina_kod in s.execute(sorgu)]

    def baglantilar(self) -> list[Satir]:
        kaynak, hedef = aliased(Cihaz), aliased(Cihaz)
        with Session(self.motor) as s:
            sorgu = (select(Baglanti, kaynak.kod, hedef.kod)
                     .join(kaynak, Baglanti.kaynak_cihaz_id == kaynak.id)
                     .join(hedef, Baglanti.hedef_cihaz_id == hedef.id)
                     .where(Baglanti.kampus_id == self.kampus_id).order_by(Baglanti.id))
            return [kayittan_satira(l.model_dump() | {"kaynak_kod": k, "hedef_kod": h}, BAGLANTI_ESLEMI,
                                    self._basliklar.get("links", []))
                    for l, k, h in s.execute(sorgu)]

    def bina_sekilleri(self) -> dict[str, Any] | None:
        """GeoJSON FeatureCollection; hiçbir binanın şekli yoksa None (CsvDeposu'nda dosya yok = None).
        Not: JSONB anahtar sırasını saklamaz; içerik aynıdır, anahtarların yazılış sırası farklı olabilir."""
        with Session(self.motor) as s:
            hepsi = s.scalars(select(Bina.sekil).where(Bina.kampus_id == self.kampus_id).order_by(Bina.id))
            # Python'da süzülür: şekli olmayan bina JSONB'de SQL NULL değil JSON 'null' olarak durur
            # (SQLAlchemy'nin JSON varsayılanı), bu yüzden SQL'de "IS NOT NULL" onu elemez.
            sekiller = [x for x in hepsi if x is not None]
        if not sekiller:
            return None
        return {"type": "FeatureCollection", "features": sekiller}

    def sinir(self) -> dict[str, Any] | None:
        """Kampüs sınırı (göç 0005, ADR-034) GeoJSON Feature olarak; yoksa None."""
        with Session(self.motor) as s:
            k = s.get(Kampus, self.kampus_id)
            if not k.sinir:
                return None
            return {"type": "Feature", "properties": {"kampus": self.kampus_kod, "kaynak": k.sinir_kaynagi},
                    "geometry": k.sinir}

    def zemin(self) -> dict[str, Any] | None:
        """Kampüs zemini: kampus.ek["zemin"] (servisler/zemin_aktarim_servisi.py yazar); yoksa None."""
        with Session(self.motor) as s:
            return (s.get(Kampus, self.kampus_id).ek or {}).get("zemin")

    # --- yazma (H2, ADR-017) -------------------------------------------------------------------

    def uygula(self, degisiklikler: Sequence[VarlikDegisikligi]) -> None:
        """Değişiklik listesini TEK İŞLEMDE uygular; sonunda kampus.surum 1 artar.

        Değişiklik verisi CSV sütun adlarıyla gelir ('device_id', 'building_id' ...), içe aktarmadaki
        eşleme (satirdan_kayda) ile tablo alanlarına çevrilir; bilinmeyen sütun "ek"e gider.
        Kodlar kimliğe (id) yalnız BU kampüs içinde çevrilir: başka kampüsün binası/cihazı
        "yok" sayılır → GecersizIstek (ADR-014, kampüsler arası tutarlılık).
        Her adımdan sonra flush: aynı listede önce eklenen binaya sonra cihaz eklenebilsin.

        Hatalar: GecersizIstek (422), Cakisma (409), KayitBulunamadi (404); hangi kısıtın hangisine
        çevrildiği _veritabani_hatasi'nda. Bağlantı hatası (OperationalError → 503) ve tanınmayan
        her veritabanı hatası olduğu gibi yükselir (500; tanınmayan loglanır). Hiçbirinde hiçbir şey
        yazılmaz (geri alma).

        Örnek: depo.uygula([("cihaz", Degisiklik("guncelle", "BIDB-CS02", {"building_id": "KUT"}))])
        """
        islem = ""
        with Session(self.motor) as s:
            try:
                for sira, (varlik, d) in enumerate(degisiklikler, 1):
                    islem = d.islem
                    self._uygula_bir(s, sira, varlik, d)
                kampus = s.get(Kampus, self.kampus_id)
                kampus.surum += 1
                s.commit()
            except IntegrityError as h:
                s.rollback()
                alan_hatasi = _veritabani_hatasi(h, islem)
                if alan_hatasi is None:          # bilinmeyen kısıt: kod hatası, gizlenmez (500)
                    _log.exception("'%s' kampüsünde beklenmeyen veritabanı hatası", self.kampus_kod)
                    raise
                raise alan_hatasi from None
            except AktarimHatasi as h:          # geçersiz değer (sayı değil, IP değil ...): veritabanına gitmeden
                s.rollback()
                raise GecersizIstek(str(h)) from None
            except Exception:
                # OperationalError (bağlantı → main.py'de 503) ve diğerleri olduğu gibi yükselir; oturum geri alınır
                s.rollback()
                raise

    def ayarlar(self) -> KampusAyarlari:
        """Kampüsün kural katsayıları (kampus.ayarlar JSONB → KampusAyarlari)."""
        with Session(self.motor) as s:
            return KampusAyarlari(**(s.get(Kampus, self.kampus_id).ayarlar or {}))

    def elle_degerler(self) -> dict[str, dict[str, int]]:
        """Bina kodu → elle değerler; yalnız elle değeri olan binalar (Fırat'ta BIDB)."""
        with Session(self.motor) as s:
            return {kod: elle for kod, elle in s.execute(
                select(Bina.kod, Bina.elle_degerler).where(Bina.kampus_id == self.kampus_id)) if elle}

    def katalog(self) -> list[dict[str, Any]]:
        """Genel + bu kampüse özel cihaz modelleri, kimlik sırasıyla (ilk kayıt = türün varsayılanı)."""
        with Session(self.motor) as s:
            return [katalog_kaydi(k) for k in s.scalars(select(CihazKatalogu).where(
                or_(CihazKatalogu.kampus_id.is_(None), CihazKatalogu.kampus_id == self.kampus_id))
                .order_by(CihazKatalogu.id))]

    def katalog_ekle(self, kayit: dict[str, Any]) -> dict[str, Any]:
        """Bu kampüse özel cihaz modeli (ADR-033). Sürüm artmaz (katalog topoloji değildir). Kurallar serviste
        çalışmış olmalı; benzersizlik kısıtı (uq_cihaz_katalogu_model) son savunma hattıdır → 409."""
        alanlar = ("model", "tur", "port_sayisi", "port_hizi_gbps", "uplink_sayisi", "uplink_hizi_gbps", "birim_fiyat")
        with Session(self.motor) as s:
            ondalik = ("port_hizi_gbps", "uplink_hizi_gbps", "birim_fiyat")   # float → Decimal metinden (2.5 kayıpsız)
            nesne = CihazKatalogu(kampus_id=self.kampus_id, fiyat_kaynagi=kayit["fiyat_kaynagi"],
                                  **{a: (Decimal(str(kayit[a])) if a in ondalik and kayit[a] is not None else kayit[a])
                                     for a in alanlar})
            s.add(nesne)
            try:
                s.commit()
            except IntegrityError as h:
                s.rollback()
                hata = _veritabani_hatasi(h, "ekle")
                if hata is None:
                    raise
                raise hata from None
            s.refresh(nesne)
            return katalog_kaydi(nesne)

    def kablo_turu_ekle(self, kayit: dict[str, Any]) -> None:
        """Bu kampüse ÖZEL kablo türü (ADR-039); aynı adlı tür zaten görünüyorsa dokunmaz (tekrarı zararsız).
        Sürüm artmaz: katalog topoloji değildir (katalog_ekle ile aynı karar)."""
        if any(k["ad"] == kayit["ad"] for k in self.kablolar()):
            return
        with Session(self.motor) as s:
            s.add(KabloTuru(kampus_id=self.kampus_id, fiyat_kaynagi=FIYAT_KAYNAGI, **kayit))
            s.commit()

    def baglanti_sutunu_ekle(self, sutun: str) -> None:
        """Bağlantı satırlarına ek sütun başlığı (ADR-040: "route"); varsa dokunmaz. Değerler baglanti.ek'te durur,
        satırlar kampus.ek.csv_basliklari'na göre kurulduğu için başlık olmadan geri okunmazlardı. Sürüm artmaz."""
        with Session(self.motor) as s:
            kampus = s.get(Kampus, self.kampus_id)
            basliklar = dict((kampus.ek or {})["csv_basliklari"])
            if sutun in basliklar["links"]:
                return
            basliklar["links"] = [*basliklar["links"], sutun]
            kampus.ek = {**kampus.ek, "csv_basliklari": basliklar}      # yeni sözlük: JSONB değişikliği görünsün
            s.commit()

    def cihaz_modelleri(self) -> dict[str, str]:
        """Cihaz kodu → katalog modeli (cihaz.katalog_id üzerinden)."""
        with Session(self.motor) as s:
            return dict(s.execute(select(Cihaz.kod, CihazKatalogu.model)
                                  .join(CihazKatalogu, Cihaz.katalog_id == CihazKatalogu.id)
                                  .where(Cihaz.kampus_id == self.kampus_id)).all())

    # --- bina eşleşmesi (ADR-038): notlar kampus.ek["eslesme"]'de, eski değerler bina.ek'te ---

    def eslesme_kararlari(self) -> dict[str, str]:
        with Session(self.motor) as s:
            return dict((s.get(Kampus, self.kampus_id).ek or {}).get("eslesme", {}))

    def eslesme_karari_yaz(self, kod: str, karar: str | None) -> None:
        with Session(self.motor) as s:
            kampus = s.get(Kampus, self.kampus_id)
            kararlar = {k: v for k, v in (kampus.ek or {}).get("eslesme", {}).items() if k != kod}
            if karar is not None:
                kararlar[kod] = karar
            kampus.ek = {**(kampus.ek or {}), "eslesme": kararlar}   # yeni sözlük: JSONB değişikliği görünsün
            s.commit()

    def eslesme_oncesi(self) -> dict[str, str]:
        with Session(self.motor) as s:
            return {kod: ek[ONCEKI_DEGER] for kod, ek in s.execute(
                select(Bina.kod, Bina.ek).where(Bina.kampus_id == self.kampus_id)) if ek and ONCEKI_DEGER in ek}

    def surum(self) -> int:
        """Kampüsün güncel sürümü (her başarılı uygula'da +1; H4'te taslak çakışma kontrolü)."""
        with Session(self.motor) as s:
            return s.get(Kampus, self.kampus_id).surum

    def _bul(self, s: Session, varlik: str, kod: str):
        tablo, _ = _VARLIKLAR[varlik]
        nesne = s.scalars(select(tablo).where(tablo.kampus_id == self.kampus_id, tablo.kod == kod)).one_or_none()
        if nesne is None:
            raise KayitBulunamadi(f"{_VARLIK_ADI[varlik]} '{kod}' bu kampüste yok")
        return nesne

    def _referans_id(self, s: Session, varlik: str, kod: str) -> int:
        """İstek gövdesindeki bir referans (bina/cihaz kodu) → kimlik. Yoksa 422: adresteki kayıt
        değil gövdedeki referans bulunamadı; istek kendi başına geçersiz (H2-K10)."""
        tablo, _ = _VARLIKLAR[varlik]
        id_ = s.scalar(select(tablo.id).where(tablo.kampus_id == self.kampus_id, tablo.kod == kod))
        if id_ is None:
            raise GecersizIstek(f"{_VARLIK_ADI[varlik]} '{kod}' '{self.kampus_kod}' kampüsünde yok")
        return id_

    def _uygula_bir(self, s: Session, sira: int, varlik: str, d: Degisiklik) -> None:
        if varlik not in _VARLIKLAR:
            raise GecersizIstek(f"bilinmeyen varlık: '{varlik}'")
        tablo, eslem = _VARLIKLAR[varlik]
        if varlik == "bina" and d.veri:
            # Hesaplanan sütunlar saklanmaz (H2-K3): okumada cihaz/bağlantılardan yeniden hesaplanır.
            # Hata değil yok sayma, çünkü iki CSV arasındaki farktan gelen taslakta (H4) bu sütunlar
            # bir cihaz/bağlantı değişikliğinin SONUCU olarak değişmiş görünür; asıl değişiklik oradadır.
            d = Degisiklik(d.islem, d.kod, {k: v for k, v in d.veri.items() if k not in HESAPLANAN_SUTUNLAR})
        elle = None
        if varlik == "bina" and d.veri and "elle_degerler" in d.veri:
            # CSV sütunu değil, bina.elle_degerler (ADR-019, ADR-039); "ek"e düşmesin
            elle = d.veri["elle_degerler"]
            d = Degisiklik(d.islem, d.kod, {k: v for k, v in d.veri.items() if k != "elle_degerler"})
        model = None
        if varlik == "cihaz" and d.veri and "model" in d.veri:
            # "model" satır sütunu değil, katalog seçimi: cihaz.katalog_id'ye yazılır ("ek"e düşmesin)
            model = d.veri["model"]
            d = Degisiklik(d.islem, d.kod, {k: v for k, v in d.veri.items() if k != "model"})
        if d.islem == "ekle":
            kayit = satirdan_kayda(d.veri or {}, eslem, f"{varlik} değişikliği", sira)
            for ref_alani, (id_alani, ref_varlik) in _REFERANSLAR.items():
                if ref_alani in kayit:
                    kayit[id_alani] = self._referans_id(s, ref_varlik, kayit.pop(ref_alani))
            if varlik == "cihaz":
                kayit["katalog_id"] = self._katalog_id(s, kayit.get("tur", ""), model)
            if varlik == "baglanti":
                kayit["kablo_turu_id"] = self._kablo_turu_id(s, kayit)
            if varlik == "bina":
                # İşaret tur'dan türer (içe aktarmadaki kuralın aynısı); ikinci veri merkezini kural
                # (TekVeriMerkezi, 409) yakalar, kısmi benzersiz indeks son savunma hattıdır (UNIQUE → 409).
                kayit["veri_merkezi_mi"] = kayit.get("tur") == VERI_MERKEZI_TURU
                kayit["elle_degerler"] = elle
            s.add(tablo(kampus_id=self.kampus_id, **kayit))
        elif d.islem == "guncelle":
            nesne = self._bul(s, varlik, d.kod)
            eski_konum = (nesne.enlem, nesne.boylam) if varlik == "bina" else None
            eski_kat = nesne.kat if varlik == "bina" else None
            for sutun, metin in (d.veri or {}).items():
                # Kod yalnız eşleşme onayında (geri alınabilir değişiklik) değişir; başka her yerde reddedilir (ADR-038)
                if varlik == "bina" and sutun == "kod" and ONCEKI_DEGER in d.veri:
                    self._binayi_yeniden_kodla(s, nesne, metin)
                else:
                    self._alani_guncelle(s, nesne, eslem, sutun, metin)
            if varlik == "bina" and "kod" in (d.veri or {}):
                nesne.sekil = sekli_adlandir(nesne.sekil, nesne.kod, nesne.ad)
            if eski_konum is not None and eski_konum != (nesne.enlem, nesne.boylam) and nesne.sekil is not None:
                # ADR-029: taşınan binanın şekli aynı işlemde aynen ötelenir (alan/bina_sekli.py). Şekil
                # CSV satırında değil ayrı sütunda olduğu için değişiklik listesinde değil burada uygulanır
                # (taşımada kablo türünün yenilenmesiyle aynı yol). Şekilsiz binada yalnız nokta değişir.
                nesne.sekil = sekli_kaydir(nesne.sekil, nesne.enlem - eski_konum[0], nesne.boylam - eski_konum[1])
            if eski_kat is not None and eski_kat != nesne.kat and nesne.sekil is not None:
                # ADR-034: kat değişince 3B yüksekliği de aynı işlemde aynı oranda değişir (alan/bina_sekli.py)
                nesne.sekil = sekli_yukselt(nesne.sekil, eski_kat, nesne.kat)
            if varlik == "bina" and "tur" in (d.veri or {}):
                nesne.veri_merkezi_mi = nesne.tur == VERI_MERKEZI_TURU
            if elle is not None:
                nesne.elle_degerler = elle
            if model is not None:
                nesne.katalog_id = self._katalog_id(s, nesne.tur, model)
            if varlik == "cihaz" and "building_id" in (d.veri or {}):
                self._kablo_turlerini_yenile(s, nesne)
        elif d.islem == "sil":
            s.delete(self._bul(s, varlik, d.kod))
        else:
            raise GecersizIstek(f"bilinmeyen işlem: '{d.islem}'")
        s.flush()

    def _binayi_yeniden_kodla(self, s: Session, bina: Bina, yeni_kod: str) -> None:
        """Eşleşme onayında bina kodu değişir (ADR-038: B177 → VET). Yalnız CİHAZSIZ binada: cihaz kodları binanın
        koduyla başlar (VET-AS01), kod değişse adlandırma bozulurdu. API'nin PATCH'inde 'kod' alanı yine yoktur."""
        if s.scalar(select(Cihaz.id).where(Cihaz.bina_id == bina.id).limit(1)) is not None:
            raise GecersizIstek(f"kod değiştirilemez: '{bina.kod}' binasında cihaz var")
        bina.kod = yeni_kod

    def _alani_guncelle(self, s: Session, nesne, eslem: Eslem, sutun: str, metin: str | None) -> None:
        """Tek sütunu günceller. Tabloda karşılığı varsa o alan, yoksa "ek" (kayıpsızlık ilkesi).
        metin None: sütunu kaldır (alan/fark.py'deki anlamla aynı)."""
        if sutun not in eslem:
            ek = dict(nesne.ek or {})           # yeni sözlük: JSONB değişikliği SQLAlchemy'ye görünsün
            if metin is None:
                ek.pop(sutun, None)
            else:
                ek[sutun] = metin
            nesne.ek = ek or None
            return
        alan, cevir = eslem[sutun]
        if alan == "kod":
            raise GecersizIstek(f"kod değiştirilemez ('{sutun}'); silip yeniden ekleyin")
        try:
            deger = None if metin is None else cevir(metin)
        except ValueError as h:
            raise GecersizIstek(f"'{sutun}': {h}") from None
        if alan in _REFERANSLAR:
            id_alani, ref_varlik = _REFERANSLAR[alan]
            setattr(nesne, id_alani, self._referans_id(s, ref_varlik, deger))
        else:
            setattr(nesne, alan, deger)

    def _katalog_id(self, s: Session, tur: str, model: str | None = None) -> int:
        """Cihazın katalog kaydı (genel ya da bu kampüse özel). model verilmezse türün varsayılanı:
        o türün kimlik sırasıyla ilk kaydı (içe aktarmanın seçtiği tohum modeli). Model yoksa ya da
        başka türdense GecersizIstek (422). Servis bunu önceden denetler; bu son savunma hattıdır."""
        sorgu = select(CihazKatalogu).where(
            or_(CihazKatalogu.kampus_id.is_(None), CihazKatalogu.kampus_id == self.kampus_id))
        if model is None:
            k = s.scalars(sorgu.where(CihazKatalogu.tur == tur).order_by(CihazKatalogu.id)).first()
            if k is None:
                raise GecersizIstek(f"katalogda '{tur}' türünde model yok")
            return k.id
        k = s.scalars(sorgu.where(CihazKatalogu.model == model).order_by(CihazKatalogu.id)).first()
        if k is None:
            raise GecersizIstek(f"katalogda '{model}' modeli yok")
        if k.tur != tur:
            raise GecersizIstek(f"'{model}' bir {k.tur} modeli; cihazın türü {tur}")
        return k.id

    def _kablo_turlerini_yenile(self, s: Session, cihaz: Cihaz) -> None:
        """Cihaz başka binaya taşındı: ona bağlı her hattın kablo türünü yeniden seçer (aynı işlemde).
        Neden? Bina içi hat çok modlu fiber, binalar arası hat tek modlu fiberdir (alan/kablo_turu.py);
        BIDB-CS02 KUT'a taşınınca L0001/L0009/L0011 binalar arası olur, kablo türü de değişmeli.
        Kablo türü CSV'de yoktur; bu yüzden değişiklik listesinde değil, burada türetilir (eklemedeki
        _kablo_turu_id kuralının aynısı). Önce flush: cihazın yeni bina_id'si sorguda görünsün."""
        s.flush()
        hatlar = s.scalars(select(Baglanti).where(Baglanti.kampus_id == self.kampus_id, or_(
            Baglanti.kaynak_cihaz_id == cihaz.id, Baglanti.hedef_cihaz_id == cihaz.id)))
        for l in hatlar:
            l.kablo_turu_id = self._kablo_turu_id(s, {"kaynak_cihaz_id": l.kaynak_cihaz_id,
                                                      "hedef_cihaz_id": l.hedef_cihaz_id,
                                                      "tur": l.tur, "hiz_gbps": l.hiz_gbps})

    def baglanti_kablo_turleri(self) -> dict[str, str]:
        """Bağlantı kodu → kablo türü adı (maliyet ve taşıma testleri için; CSV'de yok)."""
        with Session(self.motor) as s:
            return dict(s.execute(select(Baglanti.kod, KabloTuru.ad)
                                  .join(KabloTuru, Baglanti.kablo_turu_id == KabloTuru.id)
                                  .where(Baglanti.kampus_id == self.kampus_id)).all())

    def _kablo_turu_id(self, s: Session, kayit: dict[str, Any]) -> int:
        """Bağlantının kablo türü: alan/kablo_turu.py: kablo_turu_sec (tek kaynak; kablo–mesafe kuralı da onu
        kullanır), bu kampüsün kablo listesi (genel + kampüse özel, kimlik sırası) üzerinde."""
        eksik = [a for a in ("kaynak_cihaz_id", "hedef_cihaz_id", "tur", "hiz_gbps") if a not in kayit]
        if eksik:
            raise GecersizIstek(f"bağlantıda eksik alan: {eksik}")
        binalar = {s.get(Cihaz, kayit[u]).bina_id for u in ("kaynak_cihaz_id", "hedef_cihaz_id")}
        kablolar = list(s.scalars(select(KabloTuru).where(
            or_(KabloTuru.kampus_id.is_(None), KabloTuru.kampus_id == self.kampus_id)).order_by(KabloTuru.id)))
        try:
            secilen = kablo_turu_sec(kayit["tur"], kayit["hiz_gbps"], len(binalar) == 1,
                                     [kablo_kaydi(k) | {"id": k.id} for k in kablolar], kayit.get("uzunluk_m"))
        except ValueError as h:
            raise GecersizIstek(f"kablo türü tanımlı değil: {h}") from None
        return secilen["id"]

    def kablolar(self) -> list[dict[str, Any]]:
        """Bu kampüsün kablo türleri (genel + kampüse özel, kimlik sırasıyla); kablo–mesafe kuralı için."""
        with Session(self.motor) as s:
            return [kablo_kaydi(k) for k in s.scalars(select(KabloTuru).where(
                or_(KabloTuru.kampus_id.is_(None), KabloTuru.kampus_id == self.kampus_id)).order_by(KabloTuru.id))]

    def taslak_degisiklikleri(self, taslak_ad: str) -> list[tuple[str, Degisiklik]]:
        """Adı verilen taslağın değişiklikleri, uygulama sırasıyla: [(varlik, Degisiklik), ...].
        varlik: 'bina' | 'cihaz' | 'baglanti'. Taslak yoksa LookupError (mesajda var olanlar)."""
        with Session(self.motor) as s:
            taslak = s.scalars(select(Taslak).where(Taslak.kampus_id == self.kampus_id,
                                                    Taslak.ad == taslak_ad)).one_or_none()
            if taslak is None:
                adlar = list(s.scalars(select(Taslak.ad).where(Taslak.kampus_id == self.kampus_id)))
                raise LookupError(f"'{self.kampus_kod}' kampüsünde '{taslak_ad}' adlı taslak yok; var olanlar: {adlar}")
            satirlar = s.scalars(select(TaslakDegisiklik).where(TaslakDegisiklik.taslak_id == taslak.id)
                                 .order_by(TaslakDegisiklik.sira))
            return [(d.varlik, Degisiklik(d.islem, d.kod, d.veri)) for d in satirlar]


def _kampus_bilgisi(k: Kampus) -> dict[str, Any]:
    return {"kod": k.kod, "ad": k.ad, "aciklama": k.aciklama, "sentetik": k.sentetik, "surum": k.surum}


class SqlKampusDeposu:
    """Veritabanındaki kampüslerin listesi ve yeni kampüs ekleme (KampusDeposu'na uyar, UC-15).

    Neden SqlDeposu'ndan ayrı? SqlDeposu TEK bir kampüsün içini okur/yazar ve kurulurken kampüsün
    var olmasını ister; kampüs eklemek ise henüz olmayan bir kampüs üzerinde iştir.
    """

    def __init__(self, motor: Engine):
        self.motor = motor

    def kampusler(self) -> list[dict[str, Any]]:
        with Session(self.motor) as s:
            return [_kampus_bilgisi(k) for k in s.scalars(select(Kampus).order_by(Kampus.kod))]

    def katalog(self, kampus_kod: str) -> list[dict[str, Any]]:
        """Genel + o kampüse özel modeller, kimlik sırasıyla (H2-K13). Kampüs yoksa KampusBulunamadi (404)."""
        return SqlDeposu(self.motor, kampus_kod).katalog()

    def kablolar(self, kampus_kod: str) -> list[dict[str, Any]]:
        """Kablo türleri: genel + o kampüse özel, kimlik sırasıyla (H2-K13). Kampüs yoksa KampusBulunamadi."""
        kampus_id = SqlDeposu(self.motor, kampus_kod).kampus_id
        with Session(self.motor) as s:
            return [kablo_kaydi(k) for k in s.scalars(select(KabloTuru).where(
                or_(KabloTuru.kampus_id.is_(None), KabloTuru.kampus_id == kampus_id)).order_by(KabloTuru.id))]

    def kampus_ekle(self, kod: str, ad: str, aciklama: str | None = None) -> dict[str, Any]:
        """Boş kampüs: Fırat varsayılan ayarları (KampusAyarlari) ve data/ biçimindeki sütun başlıkları.
        Genel katalog/kablo tohumu eksikse eklenir (veritabanına ilk kez API'den kampüs ekleniyorsa
        cihaz ekleyebilmek için katalog gerekir). Kod varsa Cakisma (409)."""
        with Session(self.motor) as s:
            if s.scalar(select(Kampus.id).where(Kampus.kod == kod)) is not None:
                raise Cakisma(f"'{kod}' kodlu kampüs zaten var")
            tohum_ekle(s)
            kampus = Kampus(kod=kod, ad=ad, aciklama=aciklama, sentetik=True,
                            ayarlar=KampusAyarlari().model_dump(),
                            ek={"csv_basliklari": {k: list(v) for k, v in VARSAYILAN_BASLIKLAR.items()}})
            s.add(kampus)
            try:
                s.commit()
            except IntegrityError as h:        # aynı anda iki istek aynı kodu eklerse (UNIQUE → 409)
                s.rollback()
                alan_hatasi = _veritabani_hatasi(h, "ekle")
                if alan_hatasi is None:
                    _log.exception("kampüs eklenirken beklenmeyen veritabanı hatası")
                    raise
                raise alan_hatasi from None
            s.refresh(kampus)
            return _kampus_bilgisi(kampus)
