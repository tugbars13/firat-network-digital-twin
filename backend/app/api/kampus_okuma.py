"""Kampüs okuma uç noktaları: /api/kampusler/{kod}/... ve eski kampüs kodsuz adresler (/api/...).

Neden bir router fabrikası? Yeni adresler (karar 10: /api/kampusler/firat/binalar) ile eski
adresler (karar 9: /api/binalar, firat'a yönlenir, 16 Aralık'ta kaldırılır) AYNI işi yapar;
fark yalnız modelin nereden geldiğidir (adresteki {kod} ya da sabit 'firat'). Fonksiyonları
iki kez yazmak yerine tek tanım, iki farklı bağımlılıkla iki kez bağlanır. Böylece eski ve
yeni adresin yanıtı yapısı gereği aynıdır; eski adresler kaldırılınca yalnız bir satır silinir.

Router iş kuralı içermez: her uç nokta servis fonksiyonunu çağırır (servisler/kampus_servisi.py).
"""
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.api.bagimliliklar import eski_adres_modeli, kampus_modeli
from backend.app.api.semalar import Senaryo
from backend.app.servisler import kampus_servisi as servis
from backend.app.servisler.kampus_servisi import BilinmeyenOge, KampusModeli


def okuma_router(model_bagimliligi: Callable[..., KampusModeli], *, onek: str = "",
                 eski: bool = False) -> APIRouter:
    """Okuma uç noktalarını verilen model bağımlılığıyla kurar.
    eski=True: OpenAPI'de 'deprecated' görünür ve etiketler 'Eski adresler' olur."""
    r = APIRouter(prefix=onek, deprecated=eski or None)
    topo, analiz, genel = (["Eski adresler (16 Aralık'ta kalkar)"] * 3 if eski
                           else (["Topoloji"], ["Analiz"], ["Genel"]))
    Model = Depends(model_bagimliligi)

    @r.get("/ozet", tags=genel, summary="Envanter özeti")
    def ozet(m: KampusModeli = Model):
        return servis.ozet(m)

    @r.get("/binalar", tags=topo, summary="Binalar ve konumları")
    def binalar(m: KampusModeli = Model):
        return servis.binalar_gorunumu(m)

    @r.get("/cihazlar", tags=topo, summary="Cihazlar (bina ve türe göre süzülebilir)")
    def cihazlar(bina: str | None = Query(None, description="Bina kodu, örn. MUH"),
                 tur: str | None = Query(None, description="CORE, DISTRIBUTION, ACCESS, SERVER_SWITCH, AP"),
                 m: KampusModeli = Model):
        return servis.cihazlari_suz(m, bina, tur)

    @r.get("/baglantilar", tags=topo, summary="Bağlantılar (varsayılan: yalnızca omurga)")
    def baglantilar(hepsi: bool = Query(False, description="true: bina içi bağlantılar dahil tamamı"),
                    m: KampusModeli = Model):
        return servis.baglantilari_suz(m, hepsi)

    @r.get("/bina-sekilleri", tags=topo, summary="Bina taban şekilleri (GeoJSON; 3B görünüm için)")
    def bina_sekilleri(m: KampusModeli = Model):
        if m.bina_sekilleri is None:
            raise HTTPException(404, detail="Bu kampüs için bina şekli yok (CSV deposunda data/bina_sekilleri.geojson "
                                            "üretilmemiş ya da içe aktarılmamış; scripts/bina_sekilleri_birlestir.py)")
        return m.bina_sekilleri

    @r.post("/senaryo", tags=analiz, summary="Arıza senaryosunun etkisini hesapla")
    def senaryo(s: Senaryo, m: KampusModeli = Model):
        try:
            return servis.senaryo_etkisi(m, s.arizali_cihazlar, s.kopan_baglantilar)
        except BilinmeyenOge as h:
            raise HTTPException(400, detail=h.ayrinti) from None

    return r


kampus_router = okuma_router(kampus_modeli, onek="/api/kampusler/{kod}")
eski_router = okuma_router(eski_adres_modeli, onek="/api", eski=True)
