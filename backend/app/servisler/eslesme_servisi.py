"""Eşleşme servisi: 20 ağ binasını haritadaki binalarla onaylatarak eşler (ADR-038).

Neden TopolojiServisi'nin içinde değil? Bu iş İKİ kampüse bakar (bilgi örnek kampüsten, yazma haritadan kurulan kampüse)
ve tek ekranın işidir. Yazma yolu yine tektir: onay ve geri alma TopolojiServisi'nin boru hattından geçer (koruma 403,
kurallar, tek işlem, önbellek temizliği); burada yalnız değişiklik listesi üretilir.

"Eşleşti" bilgisi ayrıca saklanmaz: hedef kampüste ağ binasının koduyla (VET) bina varsa eşleşmiştir. Böylece not ile
veri hiçbir zaman çelişmez. "Haritada yok" ve "emin değilim" kampus.ek'te nottur.
"""
from typing import Any

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.bina_eslesme import (Karar, adaylari_oner, eslesme_degisikligi, geri_alma_degisikligi,
                                           kampus_uygun_mu)
from backend.app.alan.bina_turu import VERI_MERKEZI_TURU
from backend.app.alan.depo_arayuzu import EslesmeDeposu, KampusBulunamadi, Satir, VarlikDegisikligi, YazilabilirDepo
from backend.app.alan.hatalar import Cakisma, GecersizIstek, KayitBulunamadi
from backend.app.alan.overture_kampus import geojson_parcalari
from backend.app.servisler.kampus_servisi import KampusModeli
from backend.app.servisler.topoloji_servisi import TopolojiServisi, YazmaSonucu, bina_kaydi


class EslesmeServisi:
    """topoloji: yazma servisi (önbellek ve koruma ondan); ornek_kampus: bilginin geldiği kampüs ('firat')."""

    def __init__(self, topoloji: TopolojiServisi, ornek_kampus: str):
        self.topoloji = topoloji
        self.ornek_kampus = ornek_kampus

    def durum(self, kampus_kod: str) -> dict[str, Any]:
        """Onay ekranının verisi: uygun mu, ilerleme ve her ağ binası için durum + aday. Yazmaz.

        uygun=False (ekran görünmez): korunan ya da salt okunur kampüs, örnek kampüsün kendisi, sınırı bilinmeyen kampüs,
        ağ binalarının çoğu sınırının dışında kalan kampüs (başka üniversite).
        Örnek: durum("firat-osm") → {"uygun": True, "toplam": 20, "karar_verilen": 8, "binalar": [...]}"""
        m = self.topoloji.onbellek.getir(kampus_kod)
        referanslar = self._referanslar(m)
        if not referanslar:
            return {"uygun": False, "toplam": 0, "karar_verilen": 0, "binalar": []}
        kararlar, oncesi = m.depo.eslesme_kararlari(), m.depo.eslesme_oncesi()
        var = {b["kod"]: b for b in m.binalar}
        kalan = [r for r in referanslar if r["kod"] not in var]
        sekiller = {f["properties"]["kod"]: geojson_parcalari(f.get("geometry"))
                    for f in (m.bina_sekilleri or {}).get("features", [])}
        kodlar = {r["kod"] for r in referanslar}
        adaylar = adaylari_oner(kalan, [b for b in m.binalar if b["kod"] not in kodlar], sekiller)
        liste = []
        for r in referanslar:
            kod = r["kod"]
            aday = adaylar.get(kod)
            liste.append({
                "kod": kod, "ad": r["ad"], "tur": r["tur"], "kat": int(r["kat"]), "kullanici": int(r["kullanici"]),
                "kritik": r.get("kritik") == "True", "veri_merkezi": r["tur"] == VERI_MERKEZI_TURU,
                "enlem": float(r["enlem"]), "boylam": float(r["boylam"]),
                "durum": "eslesti" if kod in var else kararlar.get(kod, "bekliyor"),
                "geri_alinabilir": kod in oncesi or (kod not in var and kod in kararlar),
                "aday": vars(aday) if aday else None})
        return {"uygun": True, "toplam": len(liste), "binalar": liste,
                "karar_verilen": sum(x["durum"] != "bekliyor" for x in liste)}

    def karar_ver(self, kampus_kod: str, kod: str, karar: Karar, bina: str | None = None) -> YazmaSonucu:
        """Bir ağ binası için kararı uygular. EVET: 'bina' binasına bilgi yazılır (tek işlem); YOK / EMIN_DEGIL: not;
        GERI_AL: eşleşme ya da not geri alınır.

        Örnek: karar_ver("firat-osm", "VET", Karar.EVET, "B177") → kayit = {"kod": "VET", "ad": "Veteriner Fakültesi", …}
        Hatalar: korunan kampüs 403; bina yok 404; zaten eşleşmiş ya da cihazlı bina 409; bilinmeyen ağ binası 422."""
        self.topoloji.koruma.denetle(kampus_kod)
        referanslar = {r["kod"]: r for r in self._referanslar(self.topoloji.onbellek.getir(kampus_kod))}
        referans = referanslar.get(kod)
        if referans is None:
            raise GecersizIstek(f"'{kod}' bu kampüste eşleştirilecek bir ağ binası değil")
        if karar is Karar.EVET:
            return self.topoloji.uretileni_isle(kampus_kod, lambda ag: _onay(ag, referans, bina, set(referanslar)),
                                                lambda sonra: bina_kaydi(sonra, kod))
        if karar is Karar.GERI_AL:
            oncesi = self.topoloji.onbellek.getir(kampus_kod).depo.eslesme_oncesi().get(kod)
            if oncesi is not None:
                return self.topoloji.uretileni_isle(kampus_kod, lambda ag: _geri_al(ag, kod, oncesi))
            return self.topoloji.not_yaz(kampus_kod, lambda depo: depo.eslesme_karari_yaz(kod, None))

        def yaz(depo: EslesmeDeposu) -> None:
            if any(b["kod"] == kod for b in depo.binalar()):
                raise Cakisma(f"'{kod}' zaten eşleşmiş; önce geri alın")
            depo.eslesme_karari_yaz(kod, karar.value)
        return self.topoloji.not_yaz(kampus_kod, yaz)

    def _referanslar(self, m: KampusModeli) -> list[Satir]:
        """Bu kampüste sorulacak ağ binaları; kampüs uygun değilse boş liste."""
        if (m.kod == self.ornek_kampus or self.topoloji.koruma.salt_okunur_mu(m.kod) or m.sinir is None
                or not (isinstance(m.depo, YazilabilirDepo) and isinstance(m.depo, EslesmeDeposu))):
            return []
        try:
            referanslar = self.topoloji.onbellek.getir(self.ornek_kampus).binalar
        except KampusBulunamadi:
            return []
        return referanslar if kampus_uygun_mu(referanslar, geojson_parcalari(m.sinir["geometry"])) else []


def _cihazsiz(ag: AgModeli, kod: str) -> None:
    if any(d["building_id"] == kod for d in ag.cihazlar):
        raise Cakisma(f"'{kod}' binasında cihaz var; kodu değişemez (cihaz kodları binanın koduyla başlar)")


def _onay(ag: AgModeli, referans: Satir, bina_kod: str | None, referans_kodlari: set[str]) -> list[VarlikDegisikligi]:
    bina = ag.bul("bina", bina_kod or "")
    if bina is None:
        raise KayitBulunamadi(f"Bina '{bina_kod}' bu kampüste yok")
    if ag.bul("bina", referans["kod"]) is not None:
        raise Cakisma(f"'{referans['kod']}' zaten eşleşmiş; önce geri alın")
    if bina["kod"] in referans_kodlari:      # ad kaynağına bakılmaz: ad sonradan elle değişmiş olabilir
        raise Cakisma(f"Bu bina zaten {bina['kod']} – {bina['ad']} ile eşleşmiş; başka bir bina seçin")
    _cihazsiz(ag, bina["kod"])
    return [("bina", eslesme_degisikligi(referans, bina))]


def _geri_al(ag: AgModeli, kod: str, oncesi: str) -> list[VarlikDegisikligi]:
    _cihazsiz(ag, kod)
    return [("bina", geri_alma_degisikligi(kod, oncesi))]
