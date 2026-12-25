"""Ağ kurulumu uyarlayıcısı: kampüsün kapsamdaki binalarını üreticinin (alan/ag_uretici.py) girdisine çevirir (ADR-039).

Neden var? Üretici topoloji.csv satırı bekler (kat, ap, sw, birincil/yedek hedefi). Haritadan kurulan kampüste ise
yalnız kod, konum, kat, kullanıcı ve kritik bilgisi vardır. Uyarlayıcı (Adapter deseni) eksik sütunları kurallarla
doldurur; üretim mantığı ikinci kez yazılmaz.

Fırat örneğinden tek fark K6/K7'nin hedef seçimidir: bölge boylam sınırıyla değil, EN YAKIN dağıtım switch'iyle
belirlenir; yedek hat EN YAKIN İKİNCİ dağıtıma gider. Neden? Boylam sınırları (39,192 / 39,199) yalnız Fırat'ın
koordinatlarına göre yazılmıştı; "en yakın" kuralı her kampüste çalışır ve fiberi kısaltır.

Saf Python; veritabanı bilmez.
"""
from typing import Any

from backend.app.alan.ag_kapsami import kapsamda_mi
from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.ag_profili import ag_bolumu, profil_bul
from backend.app.alan.ag_uretici import DIST_BY_REGION, ag_uret
from backend.app.alan.bina_hesabi import KENDI_BINASI, VERI_MERKEZI_METNI, kural_degerleri, yedek_gerekli_mi
from backend.app.alan.depo_arayuzu import Satir, VarlikDegisikligi
from backend.app.alan.fark import Degisiklik
from backend.app.alan.geo import mesafe
from backend.app.alan.hatalar import Cakisma, GecersizIstek

CEKIRDEK_BOLGESI = "Çekirdek"


def yakin_dagitimlar(bina: Satir, binalar: dict[str, Satir], dagitim: dict[str, str]) -> list[str]:
    """Bölgeler, dağıtım binasına kuş uçuşu uzaklığa göre yakından uzağa (eşitlikte dağıtım binasının kodu).
    Örnek: yakin_dagitimlar(VET, ...) → ["Doğu", "Orta", "Batı"]; dağıtım binasının kendisinde ilk sıra kendi bölgesi."""
    return sorted(dagitim, key=lambda b: (mesafe(bina, binalar[dagitim[b]], 1), dagitim[b]))


def uretici_satirlari(binalar: list[Satir], vm: str, dagitim: dict[str, str], elle: dict[str, dict[str, int]],
                      ayar) -> list[dict[str, Any]]:
    """Kapsamdaki binalar → üreticinin satırları: K1–K5 sayıları (elle değer kuralın yerine geçer), bölge = en yakın
    dağıtım, birincil hat oraya, K7 gerektiriyorsa yedek hat ikinci en yakın dağıtıma; uzunluklar K9."""
    byc = {b["kod"]: b for b in binalar}
    satirlar = []
    for b in binalar:
        k = kural_degerleri(int(b["kullanici"]), int(b["kat"]), elle.get(b["kod"]), ayar)
        s = dict(kod=b["kod"], ad=b["ad"], kat=int(b["kat"]), ap=k["ap_onerilen"], sw=k["sw_onerilen"],
                 enlem=b["enlem"], boylam=b["boylam"])
        if b["kod"] == vm:
            s.update(bolge=CEKIRDEK_BOLGESI, birincil=VERI_MERKEZI_METNI, birincil_m=0, yedek=VERI_MERKEZI_METNI, yedek_m=0)
        else:
            birinci, *digerleri = yakin_dagitimlar(b, byc, dagitim)
            hedef = dagitim[birinci]
            s.update(bolge=birinci, birincil=KENDI_BINASI if hedef == b["kod"] else f"{hedef}-DS01 ({birinci})",
                     birincil_m=0 if hedef == b["kod"] else mesafe(b, byc[hedef], ayar.guzergah_katsayisi),
                     yedek="Yok", yedek_m=0)
            if yedek_gerekli_mi(int(b["kullanici"]), str(b.get("kritik")) == "True", ayar) and digerleri:
                ikinci = dagitim[digerleri[0]]
                s.update(yedek=f"{ikinci}-DS01 ({digerleri[0]})", yedek_m=mesafe(b, byc[ikinci], ayar.guzergah_katsayisi))
                s["sw"] = max(s["sw"], 2)      # yedek hat ikinci switch'ten çıkar (üreticinin kuralı)
        satirlar.append(s)
    return satirlar


def profil_degerleri(binalar: list[Satir], ayar) -> dict[str, dict[str, int]]:
    """Sosyal, teknik ve konut binalarının K2/K3/K5 yerine geçen değerleri (alan/ag_profili.py). Tanınmayan ya da akademik ad: yok.
    Örnek: profil_degerleri([Santral], ayar) → {"B202": {"ap": 0, "kablolu": 4, "sw": 1}}"""
    sonuc = {}
    for b in binalar:
        profil = profil_bul(b["ad"])
        if profil and profil.bagli and (d := profil.donanim(int(b["kullanici"]), int(b["kat"]), ayar)):
            sonuc[b["kod"]] = d
    return sonuc


def switch_modeli(ag: AgModeli, port: int) -> str | None:
    """Port ihtiyacına yeten EN KÜÇÜK erişim switch'i; varsayılan modelse ya da hiçbiri yetmiyorsa None (varsayılan kalır)."""
    uygun = sorted((k for k in ag.katalog if k["tur"] == "ACCESS" and k["port_sayisi"] >= port), key=lambda k: k["port_sayisi"])
    return uygun[0]["model"] if uygun and uygun[0]["model"] != ag.varsayilan_model("ACCESS") else None


def _metin(satir: dict[str, Any]) -> Satir:
    return {k: "" if v is None else str(v) for k, v in satir.items()}


def kurulum_degisiklikleri(ag: AgModeli, elle: dict[str, dict[str, int]] | None = None,
                           dagitim: dict[str, str] | None = None) -> list[VarlikDegisikligi]:
    """Kampüse sıfırdan ağ kuran değişiklik listesi: bina bölgeleri (+ elle değerler), cihazlar, bağlantılar.

    elle: bina kodu → kuralın yerine geçen değerler (veri merkezi: {"ap": 6, "kablolu": 60, "sw": 2}).
    Hatalar: veri merkezi ya da dağıtım binası kapsamda değilse GecersizIstek; kampüste zaten cihaz varsa Cakisma
    (var olan ağın üstüne yazılmaz).
    Örnek: kurulum_degisiklikleri(ag)[0] → ("bina", guncelle IIBF {"bolge": "Orta"})
    """
    dagitim = dagitim or DIST_BY_REGION
    if ag.cihazlar:
        raise Cakisma(f"kampüste zaten {len(ag.cihazlar)} cihaz var; ağ yalnız cihazsız kampüse kurulur")
    kapsamdaki = [b for b in ag.binalar if kapsamda_mi(b)]
    kodlar = {b["kod"] for b in kapsamdaki}
    vm = ag.veri_merkezi
    if vm not in kodlar:
        raise GecersizIstek("ağ kapsamında veri merkezi binası (tür 'Veri merkezi') yok")
    if eksik := sorted(set(dagitim.values()) - kodlar):
        raise GecersizIstek(f"dağıtım switch'inin binası ağ kapsamında değil: {', '.join(eksik)}")
    profil = profil_degerleri(kapsamdaki, ag.kural_ayari)
    elle = {**profil, **{k: v for k, v in (elle or {}).items() if k in kodlar}}
    satirlar = uretici_satirlari(kapsamdaki, vm, dagitim, {**ag.elle_degerler, **elle}, ag.kural_ayari)
    byc = {b["kod"]: b for b in kapsamdaki}
    model = {k: switch_modeli(ag, kural_degerleri(int(byc[k]["kullanici"]), int(byc[k]["kat"]), elle[k], ag.kural_ayari)["port"])
             for k in profil}
    cihazlar, baglantilar = ag_uret(satirlar, vm=vm, dagitim=dagitim, ip_sablonlari={
        b["kod"]: (bolum.erisim_sablonu, bolum.ap_sablonu) for b in kapsamdaki if (bolum := ag_bolumu(b["ad"]))})
    return ([("bina", Degisiklik("guncelle", s["kod"], {"bolge": s["bolge"]}
                                 | ({"elle_degerler": elle[s["kod"]]} if s["kod"] in elle else {}))) for s in satirlar]
            + [("cihaz", Degisiklik("ekle", c["device_id"], _metin(c) | (
                {"model": m} if c["device_type"] == "ACCESS" and (m := model.get(c["building_id"])) else {}))) for c in cihazlar]
            + [("baglanti", Degisiklik("ekle", l["link_id"], _metin(l))) for l in baglantilar])
