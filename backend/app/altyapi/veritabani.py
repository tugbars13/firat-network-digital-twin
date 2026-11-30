"""Veritabanı bağlantısı: motor (engine) ve oturum (session).

- Motor: bağlantı havuzunu yöneten tek nesne; uygulama boyunca bir tane yeter.
- Oturum: bir iş birimi (unit of work). Ekle/güncelle işlemleri oturumda toplanır,
  commit ile birlikte tek işlem (transaction) olarak yazılır ya da hiç yazılmaz.

Neden senkron? networkx hesapları zaten CPU'da senkron çalışıyor; tek kullanıcılı
bu prototipte async'in getireceği hız kazancı yok, karmaşıklığı var (plan 3.1).

3 Aralık'tan beri API, DEPO_TURU=sql iken SqlDeposu üzerinden bu motoru kullanır.
oturum() H2'deki yazma uç noktalarında Depends(oturum) olarak kullanılacak.
"""
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, create_engine

from backend.app.altyapi.yapilandirma import ayarlari_getir


def motor_olustur(url: str | None = None) -> Engine:
    """Verilen adrese (yoksa .env'deki asıl veritabanına) bir motor kurar.

    pool_pre_ping: havuzdaki bağlantı kopmuşsa (ör. konteyner yeniden başladıysa)
    kullanmadan önce fark edip yenisini açar.
    connect_timeout: sunucu yanıt vermezse 3 saniyede vazgeçer; API kullanıcıyı uzun süre
    bekletmek yerine hemen 503 ve çözüm mesajı döner.
    """
    return create_engine(url or ayarlari_getir().veritabani_url, pool_pre_ping=True,
                         connect_args={"connect_timeout": 3})


@lru_cache
def motor() -> Engine:
    """Uygulamanın paylaşılan motoru (ilk çağrıda kurulur)."""
    return motor_olustur()


def erisilebilir_mi(m: Engine | None = None) -> bool:
    """Veritabanına bağlanılabiliyor mu? (/api/saglik için; hata fırlatmaz)."""
    try:
        with (m or motor()).connect() as b:
            b.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


def oturum() -> Iterator[Session]:
    """Bir istek boyunca açık kalan oturum. 'with' bloğu bitince oturum kapanır;
    commit edilmemiş değişiklikler geri alınır."""
    with Session(motor()) as s:
        yield s
