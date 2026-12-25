"""Arıza senaryoları: tek ve ikili arızalar, tek hata noktaları (SPOF), fiziksel ortak arıza olayları.

Neden alan katmanında? Arayüzdeki hazır senaryolar, taslak modunda "önce/sonra SPOF"
karşılaştırması ve tasarım uyarıları aynı hesabı kullanacak. Hepsi Ctx.impact /
Ctx.service (alan/graf.py) üzerine kuruludur; böylece rapor ile arayüz aynı sonucu verir.

"Önce taşı, sonra değiştir": fonksiyonlar scripts/topoloji_dogrula.py'den aynen taşındı.
"""
import itertools
import math
from collections import Counter

from backend.app.alan.graf import kisa_ad


def summarize(svc, apsiz=frozenset()):
    """(çevrimdışı binalar, kısmi binalar, kaybedilen AP). apsiz: oranı switch sayısı olan binalar (Ctx.apsiz);
    çevrimdışı sayılırlar ama switch'leri AP kaybına ve "(n/m AP)" metnine karışmaz."""
    off = [b for b, (ok, n) in svc.items() if ok == 0]
    part = [f"{b} ({n - ok}/{n} AP)" for b, (ok, n) in svc.items() if 0 < ok < n and b not in apsiz]
    lost_ap = sum(n - ok for b, (ok, n) in svc.items() if b not in apsiz)
    return off, part, lost_ap


def scenarios(ctx):
    L = ctx.links
    res = {}
    up_primary = {ctx.dev[l["source_device"]]["building_id"]: l["link_id"] for l in L if l["link_type"] == "BUILDING_UPLINK" and l["primary_or_backup"] == "PRIMARY"}
    uplink_sw = {ctx.dev[l["source_device"]]["building_id"]: l["source_device"] for l in L if l["link_type"] == "BUILDING_UPLINK" and l["primary_or_backup"] == "PRIMARY"}

    def run(label, **kw):
        off, part, lost = summarize(ctx.service(**kw), ctx.apsiz)
        return dict(senaryo=label, cevrimdisi_bina=off, kismi_etkilenen=part, kaybedilen_ap=lost)

    res["S1_erisim_switchi"] = [run(f"{b}: birincil yukarı bağlantı switch'i ({s}) arızalı", drop_nodes={s}) for b, s in uplink_sw.items()]
    # Yukarı bağlantısı olmayan sıradan bir erişim switch'i (her binada son switch)
    last_sw = {}
    for d in ctx.devices:
        if d["device_type"] == "ACCESS" and d["role"] == "access":
            last_sw[d["building_id"]] = d["device_id"]
    res["S1b_siradan_erisim_switchi"] = [run(f"{b}: {s} arızalı", drop_nodes={s}) for b, s in last_sw.items()]
    res["S2_birincil_fiber"] = [run(f"{b}: birincil hat ({lid}) koptu", drop_links={lid}) for b, lid in up_primary.items()]
    res["S3_dagitim_switchi"] = [run(f"{d['device_id']} arızalı", drop_nodes={d["device_id"]}) for d in ctx.devices if d["device_type"] == "DISTRIBUTION"]
    res["S4_cekirdek_switchi"] = [run(f"{c} arızalı", drop_nodes={c}) for c in ctx.cores]
    dc_links = [l for l in L if l["link_type"] == "DIST_CORE"]
    res["S5_dagitim_cekirdek_hatti"] = [run(f"{l['source_device']} → {l['target_device']} ({l['primary_or_backup']}) koptu", drop_links={l["link_id"]}) for l in dc_links]
    # Önceki tasarım (D1 öncesi): dağıtım switch'leri yalnızca BIDB-CS01'e bağlı
    old = {l["link_id"] for l in dc_links if l["primary_or_backup"] == "BACKUP"}
    res["S4_onceki_tasarim"] = [run(f"[D1 öncesi tasarım] {c} arızalı", drop_nodes={c}, drop_links=old) for c in ctx.cores]

    # S6: altyapı elemanlarından ikili arızalar
    infra_nodes = ctx.cores + [d["device_id"] for d in ctx.devices if d["device_type"] == "DISTRIBUTION"]
    infra_links = [l["link_id"] for l in L if l["link_type"] in ("BUILDING_UPLINK", "DIST_CORE", "CORE_INTERCONNECT")]
    elems = [("n", x) for x in infra_nodes] + [("l", x) for x in infra_links]
    single_ok = {}  # tek arızada ayakta kalan binalar
    worst, pair_hits = [], Counter()
    base_off = set(summarize(ctx.service(), ctx.apsiz)[0])
    robust = set(ctx.aps) | ctx.apsiz  # her tek arızada ayakta kalan binalar
    for e in elems:
        dn = {e[1]} if e[0] == "n" else set(); dl = {e[1]} if e[0] == "l" else set()
        robust -= set(summarize(ctx.service(drop_nodes=dn, drop_links=dl), ctx.apsiz)[0])
    robust_hit = 0
    lid_desc = {l["link_id"]: f"{l['source_device']}–{l['target_device']}" for l in L}
    name = lambda e: e[1] if e[0] == "n" else f"hat {lid_desc[e[1]]}"
    for e1, e2 in itertools.combinations(elems, 2):
        dn = {e[1] for e in (e1, e2) if e[0] == "n"}
        dl = {e[1] for e in (e1, e2) if e[0] == "l"}
        off, part, lost = summarize(ctx.service(drop_nodes=dn, drop_links=dl), ctx.apsiz)
        if off:
            worst.append((len(off), lost, name(e1), name(e2), off))
            if robust & set(off):
                robust_hit += 1
            for b in off:
                pair_hits[b] += 1
    worst.sort(reverse=True)
    res["S6_ikili_ariza"] = dict(
        incelenen_cift=math.comb(len(elems), 2),
        bina_kaybettiren_cift=len(worst),
        tek_arizaya_dayanikli_binalar=sorted(robust),
        dayanikli_bina_kaybettiren_cift=robust_hit,
        en_kotu_10=[dict(ariza=f"{a} + {b}", cevrimdisi_bina=off, kaybedilen_ap=lost) for _, lost, a, b, off in worst[:10]],
    )
    return res


def spof(ctx):
    """Tek başına arızası en az bir binayı tamamen çevrimdışı bırakan elemanlar.

    Yalnız arıza OLMADAN ayakta olan binalar sayılır (1 Aralık 2026, H2). Neden? Düzenleme
    sırasında bir bina zaten çevrimdışı olabilir (ör. AP'sinin kablosu silinmiş). Eski hâlde o bina
    her arızada "çevrimdışı" göründüğü için ağdaki HER eleman SPOF sayılıyordu (küçük örnek ağda
    3 → 16). Fırat'ta başlangıçta çevrimdışı bina yoktur; sonuç ve rapor değişmez (golden master).
    """
    temel = set(summarize(ctx.service(), ctx.apsiz)[0])     # arızasız durumda zaten çevrimdışı binalar
    out = []
    cand_nodes = [d["device_id"] for d in ctx.devices if d["device_type"] in ("CORE", "DISTRIBUTION", "ACCESS", "SERVER_SWITCH")]
    for n in cand_nodes:
        off, part, lost = summarize(ctx.service(drop_nodes={n}), ctx.apsiz)
        off = [b for b in off if b not in temel]
        own = ctx.dev[n]["building_id"]
        if off:
            out.append(dict(eleman=n, tur="cihaz", cevrimdisi_bina=off, kaybedilen_ap=lost))
    for l in ctx.links:
        if l["link_type"] == "AP_ACCESS":
            continue
        off, part, lost = summarize(ctx.service(drop_links={l["link_id"]}), ctx.apsiz)
        off = [b for b in off if b not in temel]
        if off:
            out.append(dict(eleman=f"{l['link_id']} {l['source_device']}–{l['target_device']} ({l['link_type']})", tur="bağlantı", cevrimdisi_bina=off, kaybedilen_ap=lost))
    return out


def physical_events(ctx):
    """Fiziksel ortak arıza olayları: bir kerede birden çok elemanı düşüren olaylar.

    Ağ mühendisliğindeki karşılığı SRLG'dir (Shared Risk Link Group, ortak riskli hat
    grubu): aynı kanaldan geçen fiberler tek bir kazıda birlikte kesilir; aynı binadaki
    cihazlar tek bir yangında birlikte gider.

    Bütün kodlar veriden bulunur (önceden "BIDB", "BIDB-CS01", ("MUH","TEK","REK") ve
    "SRLG-{ds}-BIDB" koda yazılıydı):
      1. veri merkezi binasının tümüyle kaybı (Ctx.veri_merkezi),
      2. bütün çekirdeklerin aynı anda arızası (Ctx.cores),
      3. her dağıtım switch'i için, veri merkezindeki çekirdeğe giden DIST_CORE hattının
         SRLG'sindeki bütün hatların kesilmesi.
    Fırat'a özel olaylar (KUT binası, BIDB–KUT güzergâhı; Senaryo B) doğrulayıcıda eklenir.
    Dönüş: [(olay açıklaması, dict(drop_nodes=... | drop_links=...)), ...] (Ctx.impact'e verilir).
    """
    E = []
    dc = ctx.veri_merkezi
    site = lambda s: {d["device_id"] for d in ctx.devices if d["building_id"] == s}
    if dc:
        E.append((f"{dc} binası tümüyle devre dışı (enerji, yangın, su baskını)", dict(drop_nodes=site(dc))))
    if ctx.cores:
        E.append((f"{' ve '.join(kisa_ad(c) for c in ctx.cores)} aynı anda arızalı (cihaz arızası)", dict(drop_nodes=set(ctx.cores))))
    for ds in ctx.dagitimlar:
        dc_hatlari = [l for l in ctx.links if l["link_type"] == "DIST_CORE" and l["source_device"] == ds
                      and l["target_device"] in ctx.dev and ctx.dev[l["target_device"]]["building_id"] == dc]
        if not dc_hatlari or not dc_hatlari[0]["srlg"]:
            continue    # veri merkezine doğrudan hattı (ya da SRLG bilgisi) olmayan dağıtım: olay yok
        srlg = dc_hatlari[0]["srlg"]
        ids = {l["link_id"] for l in ctx.links if l["srlg"] == srlg}
        E.append((f"{ctx.dev[ds]['building_id']}–{dc} fiber güzergâhı kazıda kesildi ({srlg}, {len(ids)} hat)", dict(drop_links=ids)))
    return E
