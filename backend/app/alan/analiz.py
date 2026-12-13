"""Analiz panosunun hesapları (H3 P8a): bina başına 20:1 tablosu ve N-1 (tek switch arızası) sıralaması.

Neden ayrı modül? Pano, tasarım kurallarının ÖZETİNİ değil AYRINTISINI ister: her binanın oranı (grafik) ve her
dağıtım/çekirdek switch'inin tek başına arızasının sonucu (tablo). Hesabın kendisi YENİ DEĞİLDİR:
    - 20:1 oranı ve aşım ölçütü alan/kapasite.py: capacity_ext'ten okunur (/uyarilar'daki 20:1 kuralının ve doğrulama
      raporunun kullandığı satırların aynısı; oran = uç port toplamı / bir bina hattı, aktif-pasif).
    - N-1 sonucu servisteki senaryo_etkisi'nden gelir (/senaryo ile aynı fonksiyon: Ctx.impact + yedek_gecisi).
Burada yalnız satırlar seçilir, adlandırılır ve sıralanır. Ctx.impact ve doğrulayıcının kodu değişmez (22/22, golden master).

Eşik: capacity_ext'in kullandığı değerdir (alan/kapasite.py: OVERSUB_TARGET = KampusAyarlari varsayılanı, 20). Neden
kampüsün kendi ayarı değil? capacity_ext henüz kampüs ayarı almıyor; grafik ile /uyarilar aynı ölçütü kullanmalı
(aksi hâlde çubuk kırmızı olup uyarı listesinde olmayabilirdi). Kampüse özel eşik Ayarlar ekranıyla (H4) gelir.
"""
from collections.abc import Iterable
from typing import Any

from backend.app.alan.graf import Ctx, uplinks
from backend.app.alan.kapasite import OVERSUB_TARGET, UPLINK_GBPS, capacity_ext

# N-1 analizinde tek tek arızalı sayılan switch türleri: bina hatlarının bağlandığı dağıtım katmanı, omurga ve
# veri merkezindeki sunucu switch'leri (8 Aralık: Tuğba'nın kararıyla eklendi). Ad: tablodaki "switch türü" sütunu.
N1_TURLERI = ("DISTRIBUTION", "CORE", "SERVER_SWITCH")
N1_TUR_ADI = {"DISTRIBUTION": "Dağıtım", "CORE": "Çekirdek", "SERVER_SWITCH": "Sunucu"}
# Kaynak: Florwick & Whiteaker (2013), Cisco: "erişim katmanı 20:1 aşırı abonelikle tasarlanır" (docs/kaynaklar.md, K8).
# Rehber bir tasarım ilkesi verir, kesin sınır değil; bu araçta eşik olarak uygulanması tasarım varsayımıdır.
ESIK_DAYANAGI = "Florwick & Whiteaker (2013, Cisco) tasarım ilkesi; eşik olarak uygulanması tasarım varsayımı"


def kapasite_tablosu(ctx: Ctx, adlar: dict[str, str] | None = None,
                     kapsam_disi: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Bina başına 20:1 (aktif-pasif) oranı, büyükten küçüğe. Hesaplanamayan binalar nedeniyle ayrı listede.

    Dönüş: {esik, esik_dayanagi, hat_gbps, binalar: [{bina, ad, oran, uc_port_gbps, asim, yedek_hat}],
            asan_sayisi, hesaplanamayan: [{bina, ad, neden}]}
    Örnek (küçük örnek ağ): Y 25,1 (aşım), X 1,2; DC veri merkezi olduğu için hesaplanamayan listesinde.
    asim, capacity_ext'in ihlal listesiyle aynı ölçüttür (oran > eşik): sayısı /uyarilar'daki 20:1 bulgularına eşittir.
    kapsam_disi: ağ kapsamı dışındaki binalar tabloya hiç girmez (ADR-035; yoksa her biri "bina hattı yok" olurdu).
    """
    adlar = adlar or {}
    kap = capacity_ext(ctx)
    ihlal = set(kap["ihlal_20_1_aktif_pasif"])
    satirlar = [{"bina": r["bina"], "ad": adlar.get(r["bina"], r["bina"]), "oran": r["oran_aktif_pasif"],
                 "uc_port_gbps": r["uc_port_gbps"], "asim": r["bina"] in ihlal, "yedek_hat": r["yedek_hat"]}
                for r in kap["binalar"] if r["bina"] not in kapsam_disi]
    satirlar.sort(key=lambda s: (-s["oran"], s["bina"]))
    hesaplanan = {s["bina"] for s in satirlar}
    birincil, yedek = uplinks(ctx)
    hesaplanamayan = []
    for b in ctx.bld:
        kod = b["kod"]
        if kod in hesaplanan or kod in kapsam_disi:
            continue
        neden = ("veri merkezi; bina hattı yok" if kod == ctx.veri_merkezi   # çekirdeğe doğrudan bağlı
                 else "bina hattı yok (omurgaya bağlı değil)" if kod not in birincil and kod not in yedek
                 else "hesaplanmadı")
        hesaplanamayan.append({"bina": kod, "ad": adlar.get(kod, kod), "neden": neden})
    return {"esik": OVERSUB_TARGET, "esik_dayanagi": ESIK_DAYANAGI, "hat_gbps": UPLINK_GBPS,
            "binalar": satirlar, "asan_sayisi": sum(s["asim"] for s in satirlar), "hesaplanamayan": hesaplanamayan}


def n1_adaylari(ctx: Ctx) -> list[str]:
    """N-1'de tek tek arızalı sayılacak switch'ler: dağıtımlar, çekirdekler, sonra sunucu switch'leri (veri sırasıyla)."""
    return [d["device_id"] for t in N1_TURLERI for d in ctx.devices if d["device_type"] == t]


def n1_sirasi(satir: dict[str, Any]) -> tuple:
    """En kötüden iyiye sıralama ölçütü: önce kopan bina sayısı, sonra erişilemeyen cihaz, sonra kısmi etkilenen bina,
    sonra yedeğe geçen bina (yedek hattın gerçekten iş gördüğü durum, kopmaktan iyi ama sıfırdan kötü), en son kod.
    Neden backend'de? Ekran hesap yapmaz; "en kötü" tanımı tek yerde ve testli kalır."""
    return (-len(satir["kopan_binalar"]), -satir["erisilemeyen_cihaz"], -len(satir["kismi_binalar"]),
            -len(satir["yedege_gecen_binalar"]), satir["arizali"])


def etkisiz_mi(satir: dict[str, Any]) -> bool:
    """Arıza hiçbir şeyi etkilemiyor mu? Kopan, kısmi ve yedeğe geçen bina yok, erişilemeyen cihaz 0. Yedeğe geçen
    bina "etki" sayılır: o binanın trafiği artık yedek hatta, ikinci bir arızaya karşı korumasız. Ekran bunu soluk ve
    "✓ etkisiz" etiketiyle gösterir; kararı kendisi vermez (8 Aralık, P8b)."""
    return not (satir["kopan_binalar"] or satir["kismi_binalar"] or satir["yedege_gecen_binalar"]
                or satir["erisilemeyen_cihaz"])


def n1_tablosu(satirlar: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """N-1 satırlarını n1_sirasi ile sıralar ve her satıra etkisiz bilgisini ekler."""
    return [{**s, "etkisiz": etkisiz_mi(s)} for s in sorted(satirlar, key=n1_sirasi)]
