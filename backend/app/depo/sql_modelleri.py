"""Veritabanı tabloları (SQLModel): plan bölüm 3.2'deki şema.

Neden depo/ katmanında? Tablo sınıfları veritabanı ayrıntısıdır. alan/ katmanı bunları
import ETMEZ (ADR-003, ADR-006); alan düz Python sözlükleriyle çalışır, SqlDeposu (3 Aralık)
satırları sözlüğe çevirir. Böylece doğrulayıcı CSV ile de veritabanı ile de aynı sonucu verir.

Kurallar veritabanında da korunur (ADR-004): yabancı anahtar, UNIQUE ve CHECK kısıtları.
Uygulama kodunda bir hata olsa bile bozuk kayıt (ör. var olmayan cihaza bağlantı, T4
kendine bağlantı, T8 aynı IP) tabloya giremez.

Silme kuralları:
- kampus silinince bina, cihaz, bağlantı, taslak CASCADE ile silinir.
- bina → cihaz ve cihaz → bağlantı FK'leri NO ACTION'dır (PostgreSQL varsayılanı; planın
  ilk taslağında RESTRICT yazıyordu). İçinde cihaz olan bina tek başına silinemez; kampüs
  silinince ise zincir tamamlanır, çünkü cihaz ve bağlantı da kampüse CASCADE ile bağlıdır
  ve NO ACTION denetimi ifadenin (statement) sonunda yapar. İkisi de testle kanıtlanır.
  Not (30 Kasım deneyi, PostgreSQL 18.4): bu şemada RESTRICT da kampüs silmeyi engellemiyor;
  fark yalnız cihazın kampüse doğrudan bağı olmasaydı ortaya çıkardı. NO ACTION seçildi,
  çünkü varsayılandır ve tek ifadede birden çok adım içeren silmelerde gereksiz hata vermez.

"ek" (JSONB) alanları hakkında: YALNIZ CSV'den gelip tabloda karşılığı olmayan sütunlar
içindir (ör. devices.csv'deki region, layer; links.csv'deki synthetic_data). Amaç kayıpsız
aktarımdır: veritabanından geri dışa aktarılan CSV asıl dosyayla birebir aynı olmalı.
Tabloda sütunu olan bir değer "ek"e yazılmaz; yeni bir alana gerçekten ihtiyaç olursa
Alembic göçüyle sütun eklenir.

Adlar Türkçe ve ASCII; tablo adları açıkça yazılır (__tablename__), kısıtlara ad verilir
ki hata mesajında ve Alembic göçünde hangisinin çiğnendiği okunabilsin.
"""
from datetime import datetime
from decimal import Decimal
from ipaddress import IPv4Address, IPv6Address
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Index, Numeric, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlmodel import Field, SQLModel

# Cihaz ve bağlantı türleri ileride kataloğa göre genişleyebileceği için CHECK ile
# kısıtlanmadı (modüler katalog); yalnız değişmeyecek iki değerli alanlar CHECK'lidir.


def _zaman(**ek: Any) -> Any:
    """Veritabanının 'şimdi'si ile dolan zaman damgası alanı (TIMESTAMPTZ)."""
    return Field(default=None, sa_type=DateTime(timezone=True),
                 sa_column_kwargs={"server_default": func.now(), **ek}, nullable=False)


class Kampus(SQLModel, table=True):
    """Bir üniversite kampüsü. Kodu URL'de kullanılır ('firat', 'ornek-b')."""
    __tablename__ = "kampus"

    id: int | None = Field(default=None, primary_key=True)
    kod: str = Field(unique=True)
    ad: str
    aciklama: str | None = None
    sentetik: bool = Field(default=True, sa_column_kwargs={"server_default": text("true")})  # arayüzde "sentetik" rozeti
    ayarlar: dict = Field(default_factory=dict, sa_type=JSONB)        # KampusAyarlari
    surum: int = Field(default=1, sa_column_kwargs={"server_default": text("1")})  # onaylı her değişiklikte +1 (taslak çakışması)
    # Kampüs sınırı (göç 0005, ADR-034): GeoJSON Polygon/MultiPolygon [boylam, enlem]; boş = bilinmiyor.
    sinir: dict | None = Field(default=None, sa_type=JSONB)
    sinir_kaynagi: str | None = None           # atıf + veri tarihi: "OpenStreetMap way/…; © OpenStreetMap katkıcıları (ODbL)"
    olusturma: datetime | None = _zaman()
    guncelleme: datetime | None = _zaman(onupdate=func.now())
    ek: dict | None = Field(default=None, sa_type=JSONB)


class Bina(SQLModel, table=True):
    """Kampüsteki bir bina. Kod kampüs içinde benzersizdir; 'MUH' iki kampüste ayrı ayrı olabilir.

    veri_merkezi_mi: kampüsün veri merkezi bu bina mı? (30 Kasım kararı)
      Kampüs tablosunda bina kodu tutmak yerine binada işaret tutulur: döngüsel FK
      (kampus → bina → kampus) olmaz ve bina kodu değişse de bozulmaz. Kampüs başına en
      fazla bir bina işaretlenebilir (kısmi benzersiz indeks). Hiçbiri işaretli değilse
      alan/graf.py: veri_merkezi_bul kuralı geçerlidir (en çok çekirdek + sunucu switch'i).
    """
    __tablename__ = "bina"
    __table_args__ = (
        UniqueConstraint("kampus_id", "kod", name="uq_bina_kampus_kod"),
        CheckConstraint("kat >= 1", name="ck_bina_kat"),
        CheckConstraint("kullanici >= 0", name="ck_bina_kullanici"),
        Index("uq_bina_tek_veri_merkezi", "kampus_id", unique=True,
              postgresql_where=text("veri_merkezi_mi")),
    )

    id: int | None = Field(default=None, primary_key=True)
    kampus_id: int = Field(foreign_key="kampus.id", ondelete="CASCADE", index=True)
    kod: str
    ad: str
    tur: str                                   # 'Fakülte', 'Veri merkezi', 'Destek binası', 'İdari'
    kat: int
    kullanici: int                             # tepe kullanıcı (K1 girdisi)
    kritik: bool = Field(default=False, sa_column_kwargs={"server_default": text("false")})  # K7
    veri_merkezi_mi: bool = Field(default=False, sa_column_kwargs={"server_default": text("false")})
    enlem: float
    boylam: float
    bolge: str | None = None                   # 'Batı' / 'Orta' / 'Doğu' / 'Çekirdek'
    yerleske: str | None = None
    konum_kaynagi: str | None = None
    deger_turu: str | None = None              # 'hesaplanan' ya da elle girilen alanların listesi
    elle_degerler: dict | None = Field(default=None, sa_type=JSONB)   # ör. BIDB: {"ap":6,"kablolu":60,"sw":2}
    sekil: dict | None = Field(default=None, sa_type=JSONB)           # 3B taban parçaları, şablon, çatı türü
    sekil_kaynagi: str | None = None           # 'OpenStreetMap' / 'Microsoft ML Buildings' / 'temsilî' / ...
    # ADR-035 (göç 0006): ağ kapsamı (kapsam dışı bina analize girmez, cihaz eklenemez; eski satırlar true) ve
    # adın kaynağı ('OpenStreetMap', 'Meta (Overture yerleri)', 'varsayılan', 'elle'; CSV'den gelen kampüste boş)
    ag_kapsaminda: bool = Field(default=True, sa_column_kwargs={"server_default": text("true")})
    ad_kaynagi: str | None = None
    ek: dict | None = Field(default=None, sa_type=JSONB)


class CihazKatalogu(SQLModel, table=True):
    """Cihaz modeli (switch/AP). Koda dokunmadan yeni model eklenir (modüler katalog).
    kampus_id boşsa model bütün kampüslerde kullanılabilir. Fiyatlar TL, kaynağı yoksa
    'Kasım 2026 tasarım varsayımı' (değişmez kural 2)."""
    __tablename__ = "cihaz_katalogu"
    # NULLS NOT DISTINCT (PostgreSQL 15+): kampus_id boş (genel) kayıtlarda da model adı tekrar
    # edemez. Olmasaydı NULL'lar birbirinden "farklı" sayılır, tohum iki kez eklenebilirdi.
    __table_args__ = (
        UniqueConstraint("kampus_id", "model", name="uq_cihaz_katalogu_model",
                         postgresql_nulls_not_distinct=True),
    )

    id: int | None = Field(default=None, primary_key=True)
    kampus_id: int | None = Field(default=None, foreign_key="kampus.id", ondelete="CASCADE")
    model: str                                 # sentetik ad: 'Erişim-48G-4X'
    tur: str                                   # CORE / DISTRIBUTION / ACCESS / SERVER_SWITCH / AP
    port_sayisi: int                           # erişim portları
    port_hizi_gbps: Decimal = Field(sa_type=Numeric)
    uplink_sayisi: int = Field(default=0, sa_column_kwargs={"server_default": text("0")})
    uplink_hizi_gbps: Decimal | None = Field(default=None, sa_type=Numeric)
    birim_fiyat: Decimal | None = Field(default=None, sa_type=Numeric(12, 2))
    para_birimi: str = Field(default="TRY", sa_column_kwargs={"server_default": "TRY"})
    fiyat_kaynagi: str = Field(default="Kasım 2026 tasarım varsayımı",
                               sa_column_kwargs={"server_default": "Kasım 2026 tasarım varsayımı"})


class KabloTuru(SQLModel, table=True):
    """Kablo türü (fiber/bakır, hız, metre fiyatı). Maliyet = metre × fiyat + sabit maliyet."""
    __tablename__ = "kablo_turu"
    __table_args__ = (
        UniqueConstraint("kampus_id", "ad", name="uq_kablo_turu_ad", postgresql_nulls_not_distinct=True),
    )

    id: int | None = Field(default=None, primary_key=True)
    kampus_id: int | None = Field(default=None, foreign_key="kampus.id", ondelete="CASCADE")
    ad: str                                    # 'Tek modlu fiber 10G'
    ortam: str                                 # 'fiber' / 'bakır'
    hiz_gbps: Decimal = Field(sa_type=Numeric)
    metre_fiyati: Decimal | None = Field(default=None, sa_type=Numeric(12, 2))   # TL / metre
    sabit_maliyet: Decimal | None = Field(default=None, sa_type=Numeric(12, 2))  # TL; iki uç modül + işçilik
    azami_uzunluk_m: int | None = None         # H2-K7 / ADR-022 (göç 0004); boş = sınır bilinmiyor, denetlenmez
    para_birimi: str = Field(default="TRY", sa_column_kwargs={"server_default": "TRY"})
    fiyat_kaynagi: str = Field(default="Kasım 2026 tasarım varsayımı",
                               sa_column_kwargs={"server_default": "Kasım 2026 tasarım varsayımı"})


class Cihaz(SQLModel, table=True):
    """Ağ cihazı (switch, AP). Kod ve yönetim IP'si kampüs içinde benzersizdir (T8).
    yonetim_ip INET türündedir: geçersiz IP veritabanına hiç giremez. Boş bırakılabilir (H2-K12, göç 0003):
    IP'siz cihaz; birden çok IP'siz cihaz olabilir (UNIQUE'te NULL'lar eşit sayılmaz)."""
    __tablename__ = "cihaz"
    __table_args__ = (
        UniqueConstraint("kampus_id", "kod", name="uq_cihaz_kampus_kod"),
        UniqueConstraint("kampus_id", "yonetim_ip", name="uq_cihaz_kampus_ip"),
    )

    id: int | None = Field(default=None, primary_key=True)
    kampus_id: int = Field(foreign_key="kampus.id", ondelete="CASCADE", index=True)
    kod: str                                   # 'MUH-AS02'
    ad: str
    tur: str                                   # CORE / DISTRIBUTION / ACCESS / SERVER_SWITCH / AP
    rol: str | None = None                     # core / distribution / uplink-primary / ...
    bina_id: int = Field(foreign_key="bina.id", index=True)          # NO ACTION (yukarıdaki not)
    katalog_id: int | None = Field(default=None, foreign_key="cihaz_katalogu.id")
    kat: int | None = None
    yonetim_ip: IPv4Address | IPv6Address | None = Field(default=None, sa_type=INET)   # IP nesnesi; None = IP'siz
    durum: str = Field(default="up", sa_column_kwargs={"server_default": "up"})
    ek: dict | None = Field(default=None, sa_type=JSONB)              # region, layer gibi CSV sütunları


class Baglanti(SQLModel, table=True):
    """İki cihaz arasındaki kablo. Kendine bağlantı yasak (T4); birincil/yedek iki değerlidir."""
    __tablename__ = "baglanti"
    __table_args__ = (
        UniqueConstraint("kampus_id", "kod", name="uq_baglanti_kampus_kod"),
        CheckConstraint("kaynak_cihaz_id <> hedef_cihaz_id", name="ck_baglanti_kendine_degil"),
        CheckConstraint("birincil_yedek IN ('PRIMARY', 'BACKUP')", name="ck_baglanti_birincil_yedek"),
    )

    id: int | None = Field(default=None, primary_key=True)
    kampus_id: int = Field(foreign_key="kampus.id", ondelete="CASCADE", index=True)
    kod: str                                   # 'L0047'
    kaynak_cihaz_id: int = Field(foreign_key="cihaz.id", index=True)  # NO ACTION
    hedef_cihaz_id: int = Field(foreign_key="cihaz.id", index=True)   # NO ACTION
    tur: str                                   # BUILDING_UPLINK / DIST_CORE / ... / AP_ACCESS
    kablo_turu_id: int | None = Field(default=None, foreign_key="kablo_turu.id")
    hiz_gbps: Decimal = Field(sa_type=Numeric)
    uzunluk_m: int | None = None               # yalnız binalar arası; K9 ile hesaplanır
    uzunluk_dayanagi: str | None = None
    birincil_yedek: str                        # 'PRIMARY' / 'BACKUP'
    srlg: str | None = None
    durum: str = Field(default="up", sa_column_kwargs={"server_default": "up"})
    ek: dict | None = Field(default=None, sa_type=JSONB)


class Taslak(SQLModel, table=True):
    """Onaylanmamış değişiklikler kümesi (ADR-009). salt_okunur=True ise karşılaştırılabilir
    ama onaylanamaz/değiştirilemez (Senaryo B). temel_surum: açıldığı andaki kampus.surum;
    onayda eşit değilse çakışma var demektir."""
    __tablename__ = "taslak"
    __table_args__ = (
        CheckConstraint("durum IN ('acik', 'onaylandi', 'vazgecildi')", name="ck_taslak_durum"),
    )

    id: int | None = Field(default=None, primary_key=True)
    kampus_id: int = Field(foreign_key="kampus.id", ondelete="CASCADE", index=True)
    ad: str
    aciklama: str | None = None
    durum: str = Field(default="acik", sa_column_kwargs={"server_default": "acik"})
    salt_okunur: bool = Field(default=False, sa_column_kwargs={"server_default": text("false")})
    temel_surum: int
    olusturma: datetime | None = _zaman()
    kapanis: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))


class TaslakDegisiklik(SQLModel, table=True):
    """Taslaktaki tek bir değişiklik (Command deseni): ekle / guncelle / sil + yeni değerler.
    sira, değişikliklerin uygulanma sırasıdır; taslak içinde benzersizdir."""
    __tablename__ = "taslak_degisiklik"
    __table_args__ = (
        UniqueConstraint("taslak_id", "sira", name="uq_taslak_degisiklik_sira"),
        CheckConstraint("islem IN ('ekle', 'guncelle', 'sil')", name="ck_taslak_degisiklik_islem"),
        CheckConstraint("varlik IN ('bina', 'cihaz', 'baglanti')", name="ck_taslak_degisiklik_varlik"),
    )

    id: int | None = Field(default=None, primary_key=True)
    taslak_id: int = Field(foreign_key="taslak.id", ondelete="CASCADE", index=True)
    sira: int
    islem: str
    varlik: str
    kod: str                                   # etkilenen kaydın kodu
    veri: dict | None = Field(default=None, sa_type=JSONB)            # yeni değerler (sil için boş)
