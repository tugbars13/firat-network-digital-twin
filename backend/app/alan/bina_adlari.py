"""Bina adları dosyası: ağ yöneticisinin verdiği adları kampüsten bağımsız, taşınabilir satırlara çevirir ve geri uygular
(ADR-038 ek, 24 Aralık; data/firat_bina_adlari.csv).

Neden var? Haritadan kurulan kampüs veritabanındadır; yeniden içe aktarılınca (--yeniden) ya da veritabanı sıfırdan kurulunca
elle verilen adlar ve onaylı eşleşmeler silinir. Bu bilgi emek ister, tekrar üretilemez: depoda dosya olarak durur.

Bina neyle tanınır? Sistem koduyla (B012) DEĞİL: kod içe aktarma sırasından gelir, bir bina eklense kayar. Sırayla:
  1. Overture kimliği   2. OpenStreetMap kimliği (way/…; kampüs OSM'den kurulduysa da tutar)
  3. Konum: dosyadaki nokta tek bir binanın şeklinin içindeyse (Overture yeni sürümde kimliği değiştirmiş olabilir)
Hiçbiri tutmazsa bina "bulunamadı" diye bildirilir; tahmin edilmez (yanlış ad, adsız binadan kötüdür).

Saf Python: dosya, veritabanı yok. İş akışı servisler/bina_adlari_servisi.py'dedir.
"""
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from backend.app.alan.ad_eslesmesi import AD_ESLESMESI_EKI
from backend.app.alan.bina_eslesme import AD_ONAYLI, ONCEKI_DEGER, YAZILAN_ALANLAR
from backend.app.alan.bina_turu import VERI_MERKEZI_TURU, bina_turu_bul
from backend.app.alan.depo_arayuzu import Satir
from backend.app.alan.fark import Degisiklik
from backend.app.alan.harita_kaynakli_kampus import AD_ELLE, AD_VARSAYILAN, parcalarda_mi
from backend.app.alan.overture_kampus import geojson_parcalari

SUTUNLAR = ("overture_kimlik", "osm_kimlik", "kod", "ad", "tur", "kat", "kullanici", "kritik", "veri_merkezi",
            "ag_kapsaminda", "ad_kaynagi", "sekil_kaynagi", "enlem", "boylam")
_SAKLANAN_KAYNAKLAR = (AD_ONAYLI, AD_ELLE)      # açık veriden gelen adlar içe aktarmada kendiliğinden gelir
_UYGULANAN = (*YAZILAN_ALANLAR, "ag_kapsaminda", "ad_kaynagi")
SISTEM_KODU = re.compile(r"^B\d+$")            # içe aktarmanın verdiği kod (B012); ağ binası kodu değil (VET)


def _saklanir(s: Satir) -> bool:
    """Elle, onaylı eşleşme ya da kodu ad eşleşmesiyle atanmış ("… + ad eşleşmesi") bina dosyaya girer. Adı açık veriden
    gelen bina da ağ kapsamındaysa girer (ADR-044; Acil Servis): adı kendiliğinden gelir ama kapsam kararı gelmez."""
    k = s.get("ad_kaynagi") or ""
    return (k in _SAKLANAN_KAYNAKLAR or k.endswith(AD_ESLESMESI_EKI)
            or (k not in ("", AD_VARSAYILAN) and s.get("ag_kapsaminda") == "True"))


class BinaAdlariHatasi(ValueError):
    """Dosya geçersiz (eksik sütun, yinelenen kimlik, bilinmeyen tür …). Hiçbir şey uygulanmaz."""


@dataclass
class UygulamaPlani:
    """Dosyanın bir kampüse uygulanışı. konumla: kimliği değil yalnız konumu tutan binalar (gözle bakılmalı)."""
    degisiklikler: list[Degisiklik] = field(default_factory=list)
    ayni: int = 0
    konumla: list[str] = field(default_factory=list)
    bulunamayan: list[str] = field(default_factory=list)


def _ozellikler(sekiller: dict | None) -> dict[str, dict]:
    return {f["properties"]["kod"]: f for f in (sekiller or {}).get("features", [])}


def dosya_satiri(b: Satir, ozellik: dict) -> Satir:
    """Bir bina + şeklinin özellikleri (kimlikler, kaynak) → dosya satırı."""
    return {"overture_kimlik": ozellik.get("overture", ""), "osm_kimlik": ozellik.get("osm", ""),
            **{a: b[a] for a in ("kod", "ad", "tur", "kat", "kullanici", "kritik")},
            "veri_merkezi": str(b["tur"] == VERI_MERKEZI_TURU), "ag_kapsaminda": b.get("ag_kapsaminda") or "True",
            "ad_kaynagi": b["ad_kaynagi"], "sekil_kaynagi": ozellik.get("kaynak", ""),
            "enlem": b["enlem"], "boylam": b["boylam"]}


def dosya_satirlari(binalar: Iterable[Satir], sekiller: dict | None) -> list[Satir]:
    """Adı elle verilmiş ya da onaylanmış binalar → dosya satırları (koda göre sıralı: git farkı okunur kalsın).
    Örnek: dosya_satirlari([B174 "MURAT CAMİ" (elle), B001 "Adsız yapı"], ...) → [{"overture_kimlik": "…", "kod": "B174", …}]"""
    sekil = _ozellikler(sekiller)
    satirlar = [dosya_satiri(b, sekil.get(b["kod"], {}).get("properties", {})) for b in binalar if _saklanir(b)]
    return sorted(satirlar, key=lambda s: s["kod"])


def satirlari_dogrula(satirlar: list[Satir]) -> None:
    """Dosya elle de düzenlenebilir: bozuk satır veritabanına gitmeden, satırı söyleyerek reddedilir."""
    gorulen: set[str] = set()
    for i, s in enumerate(satirlar, 1):
        yer = f"{i}. kayıt ({s.get('kod') or '?'})"
        if eksik := [a for a in SUTUNLAR if s.get(a) is None]:
            raise BinaAdlariHatasi(f"{yer}: eksik sütun: {', '.join(eksik)}")
        if not s["ad"].strip():
            raise BinaAdlariHatasi(f"{yer}: ad boş")
        if not _saklanir(s):
            raise BinaAdlariHatasi(f"{yer}: ad kaynağı '{s['ad_kaynagi']}' geçersiz ({' / '.join(_SAKLANAN_KAYNAKLAR)})")
        if bina_turu_bul(s["tur"]) is None:
            raise BinaAdlariHatasi(f"{yer}: bilinmeyen bina türü '{s['tur']}'")
        if (s["veri_merkezi"] == "True") != (s["tur"] == VERI_MERKEZI_TURU):
            raise BinaAdlariHatasi(f"{yer}: veri_merkezi ile tür çelişiyor (veri merkezi, türü '{VERI_MERKEZI_TURU}' olandır)")
        for kimlik in filter(None, (s["overture_kimlik"], s["osm_kimlik"])):
            if kimlik in gorulen:
                raise BinaAdlariHatasi(f"{yer}: '{kimlik}' kimliği dosyada iki kez var")
            gorulen.add(kimlik)


def uygulama_plani(satirlar: list[Satir], binalar: list[Satir], sekiller: dict | None) -> UygulamaPlani:
    """Dosya satırlarını kampüsün binalarıyla eşler ve gereken değişiklikleri üretir. Zaten aynı olan bina atlanır: komut
    ikinci kez çalışınca hiçbir şey yazılmaz.
    Örnek: uygulama_plani(satirlar, yeni içe aktarılan binalar, şekiller).degisiklikler
           → [Degisiklik("guncelle", "B170", {"ad": "MURAT CAMİ", …})]   (bina eskiden B174 idi; kimliği aynı)"""
    satirlari_dogrula(satirlar)
    sekil = _ozellikler(sekiller)
    kimlikten = {sekil[k]["properties"][a]: k for a in ("osm", "overture") for k in sekil if sekil[k]["properties"].get(a)}
    var = {b["kod"]: b for b in binalar}
    parcalar = {k: geojson_parcalari(f.get("geometry")) for k, f in sekil.items()}
    plan = UygulamaPlani()
    hedefler = [kimlikten.get(s["overture_kimlik"]) or kimlikten.get(s["osm_kimlik"]) for s in satirlar]
    alinan = {h for h in hedefler if h}
    for s, hedef in zip(satirlar, hedefler):
        if hedef is None:
            icinde = [k for k, p in parcalar.items() if parcalarda_mi((float(s["boylam"]), float(s["enlem"])), p)]
            if len(icinde) != 1 or icinde[0] in alinan:
                plan.bulunamayan.append(f"{s['kod']} – {s['ad']}")
                continue
            hedef = icinde[0]
            alinan.add(hedef)
            plan.konumla.append(f"{s['kod']} – {s['ad']} → {hedef}")
        bina = var[hedef]
        veri = {a: s[a] for a in _UYGULANAN if bina.get(a) != s[a]}
        if not SISTEM_KODU.match(s["kod"]) and s["kod"] != hedef:
            # Ağ binasının kodu da geri gelir (B177 → VET); eski değerler saklanır ki onay ekranındaki "Geri al" çalışsın
            veri["kod"] = s["kod"]
            veri[ONCEKI_DEGER] = json.dumps({a: bina.get(a, "") for a in ("kod", *YAZILAN_ALANLAR, "ad_kaynagi", "ag_kapsaminda")},
                                            ensure_ascii=False)
        if veri:
            plan.degisiklikler.append(Degisiklik("guncelle", hedef, veri))
        else:
            plan.ayni += 1
    return plan
