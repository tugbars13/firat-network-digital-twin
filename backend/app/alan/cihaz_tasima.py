"""Cihaz taşıma: cihaz başka binaya geçince ona bağlı hatlarda neler değişir (H2 3a, ayrı commit; 2 Aralık).

Örnek: Senaryo B'de çekirdek switch'i BIDB-CS02, BIDB'den Kütüphane'ye (KUT) taşınır. Bunun sonucu:
- cihaz satırı: building_id KUT, region = KUT'un bölgesi (Orta);
- her hattı için: iki ucun binası artık farklıysa uzunluk K9 ile hesaplanır, aynıysa uzunluk boşalır
  (bina içi); uzunluk dayanağı (length_basis) ve SRLG buna göre yeniden yazılır;
- kablo türü (bina içi → çok modlu, binalar arası → tek modlu) veritabanında aynı işlemde yenilenir
  (depo/sql_deposu.py; kablo türü devices/links CSV'sinde yok).
Hepsi tek değişiklik listesidir: cihaz ve hatları birlikte yazılır ya da hiçbiri (ADR-017).

Kurallar veriden doğrulandı (2 Aralık; Fırat A ve Senaryo B, 763 hattın hepsi):
- SRLG: binalar arası hat "SRLG-{kaynağın binası}-{hedefin binası}", bina içi hat "SITE-{bina}".
  Neden? SRLG (ortak risk grubu) aynı güzergâhı paylaşan hatları gruplar; cihaz taşınınca güzergâh değişir.
  Hattın SRLG'si bu adlandırmaya uymuyorsa (kullanıcı elle başka bir grup vermişse) DOKUNULMAZ.
- Bina içi uzunluk dayanağı metni hat türüne göredir (BINA_ICI_DAYANAK; ag_modeli_uret.py ile aynı).
- Binalar arası dayanak: "K9 (bina koordinatlarından)": uzunluk artık koordinatlardan hesaplandı.
  Bilinen fark: data/senaryo_b/ bu hatlara "K9 – senaryo B sentetik varsayımı" yazar (senaryoya özgü not);
  genel taşıma bu notu üretmez. Kabul testi bu farkı ayrıca raporlar.
"""
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.depo_arayuzu import Satir, VarlikDegisikligi
from backend.app.alan.fark import Degisiklik
from backend.app.alan.geo import mesafe

K9_DAYANAGI = "K9 (bina koordinatlarından)"
BINA_ICI_DAYANAK = {
    "AP_ACCESS": "bina içi bakır kablo – uzunluk tanımlanmadı",
    "ACCESS_RING": "bina içi katlar arası – uzunluk tanımlanmadı",
    "BUILDING_UPLINK": "bina içi (dağıtım switch'i aynı binada) – uzunluk tanımlanmadı",
    "CORE_INTERCONNECT": "bina içi (veri merkezi) – uzunluk tanımlanmadı",
}
BINA_ICI_VARSAYILAN = "bina içi – uzunluk tanımlanmadı"     # SERVER_UPLINK ve diğerleri


def beklenen_srlg(kaynak_bina: str, hedef_bina: str) -> str:
    """Verideki SRLG adlandırması: binalar arası "SRLG-A-B", bina içi "SITE-A"."""
    return f"SITE-{kaynak_bina}" if kaynak_bina == hedef_bina else f"SRLG-{kaynak_bina}-{hedef_bina}"


def hat_ozellikleri(l: Satir, kaynak_bina: str, hedef_bina: str, binalar: dict[str, Satir],
                    katsayi: float) -> dict[str, str]:
    """Uçlarının binası verilen hattın uzunluğu ve uzunluk dayanağı."""
    if kaynak_bina != hedef_bina:
        return {"fiber_length_m": str(mesafe(binalar[kaynak_bina], binalar[hedef_bina], katsayi)),
                "length_basis": K9_DAYANAGI}
    return {"fiber_length_m": "", "length_basis": BINA_ICI_DAYANAK.get(l["link_type"], BINA_ICI_VARSAYILAN)}


def tasima_degisiklikleri(model: AgModeli, cihaz_kod: str, yeni_bina: str, katsayi: float,
                          ek_alanlar: dict[str, str] | None = None) -> list[VarlikDegisikligi]:
    """Cihazı 'yeni_bina'ya taşıyan değişiklik listesi: önce cihaz, sonra değişen hatları (veri sırasıyla).

    ek_alanlar: aynı PATCH'teki diğer alanlar (ör. floor); cihaz değişikliğine eklenir.
    Yalnız gerçekten değişen alanlar yazılır. Bina aynıysa yalnız ek alanlar (varsa) döner.
    Hedef bina yoksa ValueError (servis 422'ye çevirir).

    Örnek (Fırat): tasima_degisiklikleri(m, "BIDB-CS02", "KUT", 1.3)
        → [("cihaz", guncelle BIDB-CS02 {building_id: KUT, region: Orta}),
           ("baglanti", guncelle L0001 {fiber_length_m: 841, length_basis: K9 (...), srlg: SRLG-BIDB-KUT}), ...]
    """
    binalar = {b["kod"]: b for b in model.binalar}
    if yeni_bina not in binalar:
        raise ValueError(f"Bina '{yeni_bina}' bu kampüste yok")
    cihaz_binasi = {d["device_id"]: d["building_id"] for d in model.cihazlar}
    eski_bina = cihaz_binasi[cihaz_kod]
    cihaz_veri = dict(ek_alanlar or {})
    if yeni_bina == eski_bina:
        cihaz_veri.pop("building_id", None)
        return [("cihaz", Degisiklik("guncelle", cihaz_kod, cihaz_veri))] if cihaz_veri else []
    cihaz_veri.update(building_id=yeni_bina, region=binalar[yeni_bina].get("bolge", ""))
    liste: list[VarlikDegisikligi] = [("cihaz", Degisiklik("guncelle", cihaz_kod, cihaz_veri))]
    yeni_binasi = cihaz_binasi | {cihaz_kod: yeni_bina}
    for l in model.baglantilar:
        if cihaz_kod not in (l["source_device"], l["target_device"]):
            continue
        a_eski, c_eski = cihaz_binasi[l["source_device"]], cihaz_binasi[l["target_device"]]
        a, c = yeni_binasi[l["source_device"]], yeni_binasi[l["target_device"]]
        yeni = hat_ozellikleri(l, a, c, binalar, katsayi)
        if l.get("route"):               # eski güzergâh artık bu hattın değil (ADR-040; alan/guzergah.py)
            yeni["route"] = ""
        if l.get("srlg", "") == beklenen_srlg(a_eski, c_eski):
            yeni["srlg"] = beklenen_srlg(a, c)
        degisen = {k: v for k, v in yeni.items() if l.get(k) != v}
        if degisen:
            liste.append(("baglanti", Degisiklik("guncelle", l["link_id"], degisen)))
    return liste
