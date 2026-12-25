"""Bina işlemlerinin yan etkileri: bir kullanıcı isteğinden DİĞER kayıtlara düşen değişiklikler.

Neden var? (H2 2b) Bazı bina işlemleri yalnız binanın satırını değiştirmez:
- Bina taşınınca (enlem/boylam) ona bağlı binalar arası hatların fiber uzunluğu K9 ile değişir.
- Binada cihaz varsa silme, o cihazları ve onlara bağlı bütün bağlantıları da siler (karar 7).
Bu fonksiyonlar mevcut modele bakıp bu ek değişiklikleri listeler. Servis bunları kullanıcının
değişikliğiyle TEK listede birleştirir; liste tek işlemde yazılır (ADR-017: ya hepsi ya hiçbiri).

Neden alan/'da ve saf? Kural (K9, "hangi kayıtlar birlikte silinir") ağ modelinin bilgisidir;
veritabanı ve HTTP bilmeden küçük bir ağla test edilir (tests/alan/test_bina_degisiklikleri.py).
"""
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.depo_arayuzu import Satir, VarlikDegisikligi
from backend.app.alan.fark import Degisiklik
from backend.app.alan.geo import mesafe
from backend.app.alan.guzergah import guzergahi_temizle


def binalar_arasi_mi(l: Satir, cihaz_binasi: dict[str, str]) -> bool:
    """İki ucu farklı binalarda olan hat (fiber; uzunluğu K9 ile hesaplanır)."""
    return cihaz_binasi.get(l["source_device"]) != cihaz_binasi.get(l["target_device"])


def k9_degisiklikleri(model: AgModeli, bina_kod: str, yeni_bina: Satir, katsayi: float) -> list[VarlikDegisikligi]:
    """Bina 'yeni_bina' konumuna taşınırsa uzunluğu değişen hatlar: [("baglanti", guncelle fiber_length_m)].

    Hangi hatlar? Bir ucu bu binada, öbür ucu başka binada olan ve uzunluğu K9 ile tutulan hatlar
    (fiber_length_m dolu ya da length_basis "K9" ile başlıyor). Doğrulayıcının T14 testi tam bu
    hatları sınar; bina içi hatların uzunluğu tanımsızdır ve dokunulmaz (T20: uzunluk yalnız K9 hatlarında).
    Yol ağından güzergâhı olan hat (ADR-040) K9'a döner: eski güzergâh yeni konuma uymaz.
    Uzunluğu değişmeyen hat listeye girmez (gereksiz yazma ve sürüm farkı olmasın).

    Örnek: MUH 100 m doğuya taşınırsa → MUH-DS01'in çekirdek hatları ve MUH'a bağlı bina hatları.
    """
    cihaz_binasi = {d["device_id"]: d["building_id"] for d in model.cihazlar}
    binalar = {b["kod"]: b for b in model.binalar} | {bina_kod: yeni_bina}
    sonuc: list[VarlikDegisikligi] = []
    for l in model.baglantilar:
        a, c = cihaz_binasi.get(l["source_device"]), cihaz_binasi.get(l["target_device"])
        if bina_kod not in (a, c) or a == c or a not in binalar or c not in binalar:
            continue
        if not (l.get("fiber_length_m") or str(l.get("length_basis", "")).startswith("K9")):
            continue
        yeni = {"fiber_length_m": str(mesafe(binalar[a], binalar[c], katsayi)), **guzergahi_temizle(l)}
        degisen = {k: v for k, v in yeni.items() if l.get(k) != v}
        if degisen:
            sonuc.append(("baglanti", Degisiklik("guncelle", l["link_id"], degisen)))
    return sonuc


def bina_baglilari(model: AgModeli, bina_kod: str) -> tuple[list[str], list[str]]:
    """Bina silinirse birlikte silinmesi gerekenler: (cihaz kodları, bağlantı kodları), veri sırasıyla.
    Bağlantılar: bir ucu bu binanın cihazlarından biri olan HER hat (başka binadan gelen bina hattı dahil;
    ucu kalmayan bir hat anlamsızdır ve veritabanı FK'si de buna izin vermez)."""
    cihazlar = [d["device_id"] for d in model.cihazlar if d["building_id"] == bina_kod]
    kume = set(cihazlar)
    baglantilar = [l["link_id"] for l in model.baglantilar
                   if l["source_device"] in kume or l["target_device"] in kume]
    return cihazlar, baglantilar


def silme_degisiklikleri(bina_kod: str, cihazlar: list[str], baglantilar: list[str]) -> list[VarlikDegisikligi]:
    """Zincirli silme listesi. Sıra önemlidir: önce bağlantılar, sonra cihazlar, en son bina.
    Neden? Veritabanında bağlantı → cihaz → bina yabancı anahtarları var; ters sırada her adım
    FK ihlali (409) verirdi. Bellekteki modelde sıra sonucu değiştirmez."""
    return ([("baglanti", Degisiklik("sil", k, None)) for k in baglantilar]
            + [("cihaz", Degisiklik("sil", k, None)) for k in cihazlar]
            + [("bina", Degisiklik("sil", bina_kod, None))])
