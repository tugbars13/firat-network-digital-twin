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

Neden her metot kendi kısa oturumunu açıyor? Depo salt okunur ve tek seferlik okumalar yapar;
oturumu dışarıdan almak, FastAPI dışındaki kullanıcıları (doğrulayıcı, dışa aktarma, testler)
oturum yönetmeye zorlardı. Yazma işleri (H2) servis katmanında, tek işlemde yapılacak.

Örnek:
    depo = SqlDeposu(motor(), "firat")
    depo.cihazlar()[0] → {"device_id": "BIDB-CS01", "device_name": "Çekirdek switch'i 1", ...}
"""
from typing import Any

from sqlalchemy import Engine, select
from sqlalchemy.orm import aliased
from sqlmodel import Session

from backend.app.alan.depo_arayuzu import KampusBulunamadi, Satir
from backend.app.alan.fark import Degisiklik
from backend.app.depo.aktarim_eslemesi import (BAGLANTI_ESLEMI, BINA_ESLEMI, CIHAZ_ESLEMI,
                                               kayittan_satira)
from backend.app.depo.sql_modelleri import (Baglanti, Bina, Cihaz, Kampus, Taslak,
                                            TaslakDegisiklik)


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
        with Session(self.motor) as s:
            kayitlar = s.scalars(select(Bina).where(Bina.kampus_id == self.kampus_id).order_by(Bina.id))
            return [kayittan_satira(b.model_dump(), BINA_ESLEMI, self._basliklar.get("topoloji", []))
                    for b in kayitlar]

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
