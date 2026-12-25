"""Bina adları servisi: elle verilen ve onaylanan bina adlarını depodaki dosyaya yazar, dosyadan kampüse geri uygular
(ADR-038 ek, 24 Aralık). Kurallar alan/bina_adlari.py'dedir.

Uygulama, API'nin yazma yolundan geçer (TopolojiServisi): korunan kampüs reddedilir, kurallar çalışır, hepsi TEK İŞLEM.

Komut satırı (depo kökünden):
  python -m backend.app.servisler.bina_adlari_servisi disa   --kampus firat-osm --dosya data/firat_bina_adlari.csv
  python -m backend.app.servisler.bina_adlari_servisi uygula --kampus firat-osm --dosya data/firat_bina_adlari.csv
Ad verdikten sonra 'disa' (sonra commit); kampüs yeniden içe aktarıldıktan sonra 'uygula'. Tekrar çalıştırmak zararsızdır.
"""
import argparse
import csv
import sys
from pathlib import Path

from backend.app.alan.bina_adlari import SUTUNLAR, BinaAdlariHatasi, UygulamaPlani, dosya_satirlari, uygulama_plani
from backend.app.alan.depo_arayuzu import KampusBulunamadi, Satir
from backend.app.alan.hatalar import AlanHatasi
from backend.app.servisler.topoloji_servisi import TopolojiServisi

BASLIK_NOTU = """\
# Bina adları: haritadan kurulan kampüste ağ yöneticisinin elle verdiği ("elle") ya da onay ekranında onayladığı
# ("onaylı eşleşme") adlar. Üretilir: python -m backend.app.servisler.bina_adlari_servisi disa ... (ADR-038)
# Kaynak: bina kimliği ve konumu (enlem, boylam) Overture Maps Foundation'dan ({surum}); alt kaynak sekil_kaynagi sütununda.
# Atıf: (c) OpenStreetMap contributors, Overture Maps Foundation, Microsoft ML Buildings. Lisans: ODbL 1.0.
# Ad, tür ve kat ağ yöneticisinin girdisidir; resmî kayıt değildir. Kat 2 varsayılandır (tasarım varsayımı).
# Kullanıcı sayısı ve kritiklik sentetiktir (0 = girilmedi; B… kodlu binada alandan hesaplanır, ADR-044). Gerçek ağ altyapısı bilgisi içermez.
"""


def dosyaya_yaz(servis: TopolojiServisi, kampus_kod: str, dosya: Path) -> int:
    """Kampüsteki adları dosyaya yazar; satır sayısını döner. Hiç ad yoksa hata: yeni içe aktarılmış (adları henüz
    uygulanmamış) kampüs, dolu dosyanın üstüne boş yazmasın."""
    m = servis.onbellek.getir(kampus_kod)
    satirlar = dosya_satirlari(m.binalar, m.bina_sekilleri)
    if not satirlar:
        raise BinaAdlariHatasi(f"'{kampus_kod}' kampüsünde elle verilmiş ya da onaylanmış ad yok; dosya yazılmadı")
    satirlari_yaz(satirlar, dosya, m.bina_sekilleri)
    return len(satirlar)


def satirlari_yaz(satirlar: list[Satir], dosya: Path, sekiller: dict | None) -> None:
    """Kaynak/atıf notu + satırlar. Sürüm, şekillerin atıf metninden okunur."""
    surumler = {str((f["properties"].get("atif") or "")) for f in (sekiller or {}).get("features", [])}
    surum = next((a.split("(")[1].split(")")[0] for a in sorted(surumler) if "Overture" in a and "(" in a), "sürüm bilinmiyor")
    with Path(dosya).open("w", encoding="utf-8", newline="") as f:
        f.write(BASLIK_NOTU.format(surum=surum))
        yazici = csv.DictWriter(f, SUTUNLAR, lineterminator="\n")
        yazici.writeheader()
        yazici.writerows(satirlar)


def dosyadan_oku(dosya: Path) -> list[Satir]:
    """CSV satırları; '#' ile başlayan kaynak/atıf notu atlanır."""
    with Path(dosya).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(s for s in f if not s.startswith("#")))


def dosyadan_uygula(servis: TopolojiServisi, kampus_kod: str, dosya: Path) -> UygulamaPlani:
    """Dosyadaki adları kampüse uygular (tek işlem). Bulunamayan binalar planda döner, diğerleri yazılır.
    Örnek: dosyadan_uygula(servis, "firat-osm", Path("data/firat_bina_adlari.csv")).ayni → 43 (zaten uygulanmışsa)"""
    satirlar = dosyadan_oku(dosya)
    planlar: list[UygulamaPlani] = []

    def uret(ag):
        m = servis.onbellek.getir(kampus_kod)
        planlar.append(uygulama_plani(satirlar, ag.binalar, m.bina_sekilleri))
        return [("bina", d) for d in planlar[-1].degisiklikler]
    servis.uretileni_isle(kampus_kod, uret)
    return planlar[-1]


def _servis() -> TopolojiServisi:
    from backend.app.alan.kampus_korumasi import KampusKorumasi, korunan_listesi
    from backend.app.altyapi.veritabani import motor
    from backend.app.altyapi.yapilandirma import ayarlari_getir
    from backend.app.depo.sql_deposu import SqlDeposu, SqlKampusDeposu
    from backend.app.servisler.kampus_servisi import KampusOnbellegi
    return TopolojiServisi(KampusOnbellegi(lambda kod: SqlDeposu(motor(), kod)), SqlKampusDeposu(motor()),
                           koruma=KampusKorumasi(korunan_listesi(ayarlari_getir().korunan_kampusler)))


def _komut_satiri(argv: list[str] | None = None, servis: TopolojiServisi | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m backend.app.servisler.bina_adlari_servisi",
                                description="Elle verilen ve onaylanan bina adlarını dosyaya yazar ya da dosyadan uygular.")
    p.add_argument("islem", choices=("disa", "uygula"), help="disa: kampüs → dosya; uygula: dosya → kampüs")
    p.add_argument("--kampus", required=True)
    p.add_argument("--dosya", required=True, type=Path)
    a = p.parse_args(argv)
    try:
        servis = servis or _servis()
        if a.islem == "disa":
            print(f"{dosyaya_yaz(servis, a.kampus, a.dosya)} bina adı yazıldı: {a.dosya}")
            return 0
        plan = dosyadan_uygula(servis, a.kampus, a.dosya)
    except (BinaAdlariHatasi, KampusBulunamadi, AlanHatasi, OSError) as h:
        print(f"HATA: {h}\nHiçbir şey değişmedi.", file=sys.stderr)
        return 1
    print(f"'{a.kampus}': {len(plan.degisiklikler)} bina güncellendi, {plan.ayni} bina zaten aynıydı.")
    for x in plan.konumla:
        print(f"  Kimliği bulunamadı, konumuyla eşlendi (haritada kontrol edin): {x}")
    for x in plan.bulunamayan:
        print(f"  BULUNAMADI, adı uygulanmadı: {x}", file=sys.stderr)
    if plan.degisiklikler:
        print("API çalışıyorsa uvicorn'u yeniden başlatın (önbellek).")
    return 1 if plan.bulunamayan else 0


if __name__ == "__main__":
    sys.exit(_komut_satiri())
