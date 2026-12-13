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
from backend.app.api.semalar import OKUMA_HATALARI, HataYaniti, Senaryo, baglanti_yaniti, cihaz_yaniti
from backend.app.servisler import kampus_servisi as servis
from backend.app.servisler.kampus_servisi import BilinmeyenOge, KampusModeli


def okuma_router(model_bagimliligi: Callable[..., KampusModeli], *, onek: str = "",
                 eski: bool = False) -> APIRouter:
    """Okuma uç noktalarını verilen model bağımlılığıyla kurar.
    eski=True: OpenAPI'de 'deprecated' görünür ve etiketler 'Eski adresler' olur."""
    r = APIRouter(prefix=onek, deprecated=eski or None)
    # Her biri bir etiket LİSTESİ olmalı (2 Aralık düzeltmesi: eskiden düz metin veriliyordu ve /docs'ta
    # eski adreslerin etiketi harf harf bölünüyordu).
    topo, analiz, genel = ([["Eski adresler (16 Aralık'ta kalkar)"]] * 3 if eski
                           else (["Topoloji"], ["Analiz"], ["Genel"]))
    Model = Depends(model_bagimliligi)

    @r.get("/ozet", tags=genel, summary="Envanter özeti", responses=OKUMA_HATALARI)
    def ozet(m: KampusModeli = Model):
        """Bina, cihaz ve bağlantı sayıları; cihaz ve bağlantı türlerine göre dağılım (Fırat: 20 / 733 / 763)."""
        return servis.ozet(m)

    @r.get("/binalar", tags=topo, summary="Binalar ve konumları", responses=OKUMA_HATALARI)
    def binalar(m: KampusModeli = Model):
        """Her bina: kod, ad, tür, kat, kullanıcı, AP ve switch sayısı (bağlantılardan sayılır, ADR-019),
        bölge, yerleşke, yedek hat var mı, enlem/boylam. Konumlar kamuya açık kaynaktan; diğer her şey sentetik."""
        return servis.binalar_gorunumu(m)

    @r.get("/cihazlar", tags=topo, summary="Cihazlar (bina ve türe göre süzülebilir)", responses=OKUMA_HATALARI)
    def cihazlar(bina: str | None = Query(None, description="Bina kodu, örn. MUH"),
                 tur: str | None = Query(None, description="CORE, DISTRIBUTION, ACCESS, SERVER_SWITCH, AP"),
                 m: KampusModeli = Model):
        """Cihaz kayıtları (sentetik): kod, ad, tur, bina, kat (sayı ya da null), yonetim_ip (null = IP'siz),
        rol, bolge, katman, durum, sentetik. Tek cihazın modeli ve port doluluğu için
        GET /api/kampusler/{kod}/cihazlar/{cihaz_kod}."""
        return [cihaz_yaniti(d) for d in servis.cihazlari_suz(m, bina, tur)]

    @r.get("/baglantilar", tags=topo, summary="Bağlantılar (varsayılan: yalnızca omurga)", responses=OKUMA_HATALARI)
    def baglantilar(hepsi: bool = Query(False, description="true: bina içi bağlantılar dahil tamamı"),
                    m: KampusModeli = Model):
        """Varsayılan olarak binalar arası omurga (bina hattı, dağıtım–çekirdek, çekirdek arası, sunucu hattı);
        hepsi=true ile AP ve halka bağlantıları dahil. Kayıt: kod, kaynak, hedef, tur, hiz_gbps (sayı),
        uzunluk_m (sayı; bina içiyse null), yedek (bool), uzunluk_dayanagi, srlg, kablo_turu, durum, sentetik.
        Uzunluklar ölçüm değil K9 tahminidir."""
        return [baglanti_yaniti(l) for l in servis.baglantilari_suz(m, hepsi)]

    @r.get("/bina-sekilleri", tags=topo, summary="Bina taban şekilleri (GeoJSON; 3B görünüm için)",
           responses={**OKUMA_HATALARI, 404: {"model": HataYaniti,
                                              "description": "Kampüs yok ya da bu kampüs için bina şekli yok"}})
    def bina_sekilleri(m: KampusModeli = Model):
        """3B görünümün taban şekilleri (OpenStreetMap'ten ya da temsilî)."""
        if m.bina_sekilleri is None:
            raise HTTPException(404, detail="Bu kampüs için bina şekli yok (CSV deposunda data/bina_sekilleri.geojson "
                                            "üretilmemiş ya da içe aktarılmamış; scripts/bina_sekilleri_birlestir.py)")
        return m.bina_sekilleri

    @r.get("/sinir", tags=topo, summary="Kampüs sınırı (GeoJSON; Harita'da yeşil çizgi)",
           responses={**OKUMA_HATALARI, 404: {"model": HataYaniti,
                                              "description": "Kampüs yok ya da bu kampüsün sınırı bilinmiyor"}})
    def sinir(m: KampusModeli = Model):
        """Kampüs sınırı: GeoJSON Feature; geometri Polygon ya da MultiPolygon ([boylam, enlem]), properties.kaynak
        atıf ve veri tarihidir (ör. "OpenStreetMap way/438269427, veri tarihi …; © OpenStreetMap katkıcıları (ODbL)").
        Yalnız OSM'den içe aktarılan kampüslerde vardır (ADR-034); diğerlerinde 404."""
        if m.sinir is None:
            raise HTTPException(404, detail="Bu kampüsün sınırı bilinmiyor (yalnız OpenStreetMap'ten içe aktarılan "
                                            "kampüslerde vardır: servisler/osm_aktarim_servisi.py)")
        return m.sinir

    @r.get("/zemin", tags=topo, summary="Kampüs zemini (GeoJSON; 3B'de yol, yeşil alan, orman, saha, otopark, su)",
           responses={**OKUMA_HATALARI, 404: {"model": HataYaniti,
                                              "description": "Kampüs yok ya da bu kampüsün zemini aktarılmamış"}})
    def zemin(m: KampusModeli = Model):
        """3B sahnenin zemini: GeoJSON FeatureCollection. Her öğede properties.sinif (yesil, orman, saha, otopark, su,
        yol) ve çizgilerde properties.genislik (m; yol sınıfından görsel varsayım). properties.kaynak atıftır
        ("OpenStreetMap, veri tarihi …; © OpenStreetMap katkıcıları (ODbL)"). Yalnız görüntüdür; ağ hesaplarına girmez.
        Zemini aktarılmamış kampüste 404 (servisler/zemin_aktarim_servisi.py)."""
        if m.zemin is None:
            raise HTTPException(404, detail="Bu kampüsün zemini yok (servisler/zemin_aktarim_servisi.py ile eklenir)")
        return m.zemin

    @r.post("/senaryo", tags=analiz, summary="Arıza senaryosunun etkisini hesapla",
            responses={**OKUMA_HATALARI, 400: {"description": "Senaryoda kampüste olmayan cihaz ya da bağlantı kodu "
                                                              "var (gövde: bilinmeyen_cihaz, bilinmeyen_baglanti)"}})
    def senaryo(s: Senaryo, m: KampusModeli = Model):
        """Verilen cihazlar arızalı ve bağlantılar kopuk sayılır; çekirdeğe ulaşamayan AP'lere göre her binanın
        durumu (ayakta / kısmi / çevrimdışı), kaybedilen AP ve uç cihaz sayısı. Hesap doğrulayıcıyla aynıdır
        (alan/graf.py: Ctx.impact). Ek olarak kopan_cihazlar, yedege_gecen_binalar (yedek hat olmasa cihazları kopacak
        binalar) ve devreye_giren_yedekler (ADR-032). Hiçbir şey yazmaz; korunan kampüste de çalışır."""
        try:
            return servis.senaryo_etkisi(m, s.arizali_cihazlar, s.kopan_baglantilar)
        except BilinmeyenOge as h:
            raise HTTPException(400, detail=h.ayrinti) from None

    return r


kampus_router = okuma_router(kampus_modeli, onek="/api/kampusler/{kod}")
eski_router = okuma_router(eski_adres_modeli, onek="/api", eski=True)
