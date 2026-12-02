"""Kapasite değerlendirmesi: teorik oran (20:1), beklenen kullanım, aktif-pasif / aktif-aktif.

Neden alan katmanında? Bu hesap önceden yalnız doğrulayıcı betikteydi. Taslak modunda
"önce/sonra 20:1 aşımı" karşılaştırması ve tasarım uyarıları (UC-07) aynı hesabı
kullanacak; tek kaynak burası olmalı.

"Önce taşı, sonra değiştir": capacity_ext scripts/topoloji_dogrula.py'den satır satır
aynen taşındı. Sabit adları (STUDENT_SHARE ...) bilerek korundu: mutasyon testi M12 bu
dosyadaki aktif-aktif satırını metin olarak arar ve bozar.

Bütün trafik değerleri sentetik tasarım parametreleridir (ölçüm değildir); değerlerin
tek kaynağı KampusAyarlari'dır (varsayılan = Fırat). Kampüse göre ayar geçirme H2'de
servis katmanıyla gelecek.
"""
import math
from collections import Counter

from backend.app.alan.graf import uplinks
from backend.app.alan.kampus_ayarlari import KampusAyarlari

AYAR = KampusAyarlari()
OVERSUB_TARGET = AYAR.asiri_abonelik_hedefi            # Cisco (2013): erişim katmanı 20:1 aşırı abonelik
EDGE_PORT_GBPS = AYAR.uc_port_gbps                     # tasarım parametresi: uç port hızı
MBPS_PER_WIRELESS_DEVICE = AYAR.kablosuz_cihaz_mbps    # tasarım parametresi: eşzamanlı kablosuz cihaz başına ortalama trafik
MBPS_PER_WIRED_ENDPOINT = AYAR.kablolu_uc_mbps         # tasarım parametresi: kablolu uç başına ortalama trafik
UPLINK_GBPS = AYAR.bina_hatti_gbps                     # K8: bina -> dağıtım
DIST_CORE_GBPS = AYAR.dagitim_cekirdek_gbps            # K8: dağıtım -> çekirdek
STUDENT_SHARE = AYAR.ogrenci_payi                      # tasarım varsayımı: eşzamanlı kablosuz cihazların öğrenci payı


def etkin_hatlar(birincil, yedek):
    """Kapasite hesabında binanın hatları: (birincil, yedek) sözlükleri, bina kodu → hat satırı.

    Birincili olmayan ama yedeği olan binada yedek hat BİRİNCİL sayılır ve binanın yedeği yok kabul edilir
    (bina fiilen tek hatlıdır; trafik o hatta biner). Hiç hattı olmayan bina iki sözlükte de yoktur.
    Örnek: ({"X": L6}, {"X": L7, "Y": L12}) → ({"X": L6, "Y": L12}, {"X": L7})
    """
    etkin_birincil = {b: birincil.get(b) or yedek[b] for b in birincil.keys() | yedek.keys()}
    etkin_yedek = {b: l for b, l in yedek.items() if b in birincil}
    return etkin_birincil, etkin_yedek


def capacity_ext(ctx):
    """Bina ve dağıtım switch'i kapasite tablosu (20:1, aktif-pasif / aktif-aktif, dağıtım arızası).

    İki davranış 1 Aralık 2026'da bilinçli olarak değişti (H2, plan bölüm 10 "8 Ara (ek)"):
    - Dağıtım tablosu, yalnız yedek hattı bağlı dağıtım switch'lerini de içerir. Neden? Aktif-aktif
      bölüşümde yedek hatta da yük (hat 2) düşer; tabloda görünmezse o yük raporlanmaz.
      Fırat'ta her dağıtımın birincil binası olduğu için rapor değişmez (golden master).
    - HİÇ bina hattı olmayan bina atlanır. Neden? Düzenlemede yeni eklenen bina, kablo çekilene kadar
      hatsızdır; hesaplanacak hat yoktur ve eski kod KeyError ile çökerdi. "Bina omurgaya bağlı değil"
      durumu hesap değil uyarıdır (alan/kurallar.py; çevrimdışı bina özette ayrıca sayılır).
    - (2 Aralık, H2 4c) Yalnız YEDEK hattı kalan bina atlanmaz: kalan hat birincil sayılır, bina tek hatlı
      kabul edilir (etkin_hatlar). Neden? Trafik gerçekte o hatta biner. Önceden birincili silinen bina 20:1
      listesinden düşüyor, özet bunu "iyileşme" gibi gösteriyordu (L0047 silinince MUH). Fırat'ta her
      binanın birincili olduğu için rapor değişmez (golden master).
    """
    prim, back = etkin_hatlar(*uplinks(ctx))
    rows = []
    ds_ap, ds_aa = Counter(), Counter()
    for r in ctx.bld:
        b = r["kod"]
        if b == ctx.veri_merkezi:   # veri merkezi bina hattıyla değil, çekirdeğe doğrudan bağlıdır
            continue
        if b not in prim:           # hiç bina hattı yok (yeni, henüz kablosuz): hesaplanacak hat yok
            continue
        ap, kab, cihaz = int(r["ap"]), int(r["kablolu"]), int(r["cihaz"])
        edge = (ap + kab) * EDGE_PORT_GBPS
        n_up = 2 if b in back else 1
        wl = cihaz * MBPS_PER_WIRELESS_DEVICE / 1000
        wd = kab * MBPS_PER_WIRED_ENDPOINT / 1000
        tot = wl + wd
        s1 = math.ceil(cihaz * STUDENT_SHARE) * MBPS_PER_WIRELESS_DEVICE / 1000      # VLAN 100 -> AS01
        s2 = tot - s1                                                                # VLAN 110 + 200 -> AS02
        row = dict(bina=b, yedek_hat=b in back, uc_port_gbps=edge,
                   oran_aktif_pasif=round(edge / UPLINK_GBPS, 1),
                   oran_aktif_aktif=round(edge / (UPLINK_GBPS * n_up), 1),
                   beklenen_gbps=round(tot, 2), kullanim_aktif_pasif=round(tot / UPLINK_GBPS * 100, 1))
        if b in back:
            row.update(aa_hat1_gbps=round(s1, 2), aa_hat2_gbps=round(s2, 2),
                       aa_hat1_kullanim=round(s1 / UPLINK_GBPS * 100, 1), aa_hat2_kullanim=round(s2 / UPLINK_GBPS * 100, 1),
                       n1_kullanim=round(tot / UPLINK_GBPS * 100, 1))
            ds_aa[prim[b]["target_device"]] += s1
            ds_aa[back[b]["target_device"]] += s2
        else:
            row.update(aa_hat1_gbps=None, aa_hat2_gbps=None, aa_hat1_kullanim=None, aa_hat2_kullanim=None, n1_kullanim=None)
            ds_aa[prim[b]["target_device"]] += tot
        ds_ap[prim[b]["target_device"]] += tot
        rows.append(row)
    dsl = []
    # ds_ap ∪ ds_aa: yalnız yedek hattı bağlı dağıtım switch'i de tabloya girer (aktif-aktifte ona da yük düşer).
    # Bilinçli değişiklik (1 Aralık 2026); önceden yalnız ds_ap (birincil hattı olan dağıtımlar) listeleniyordu.
    for d in sorted(set(ds_ap) | set(ds_aa)):
        dsl.append(dict(dagitim=d, ap_gbps=round(ds_ap[d], 2), ap_kullanim=round(ds_ap[d] / DIST_CORE_GBPS * 100, 1),
                        aa_gbps=round(ds_aa[d], 2), aa_kullanim=round(ds_aa[d] / (2 * DIST_CORE_GBPS) * 100, 1)))
    # Dağıtım switch'i arızası: yedekli binaların tüm yükü yedek dağıtıma geçer, yedeksiz binalar düşer
    shift = []
    tot_by_b = {x["bina"]: x["beklenen_gbps"] for x in rows}
    for d in sorted(ds_ap):
        load = Counter()
        lost = []
        for b, t in tot_by_b.items():
            pd_ = prim[b]["target_device"]
            bd = back[b]["target_device"] if b in back else None
            if pd_ != d:
                load[pd_] += t       # birincil dağıtım ayakta: bina yükünün tamamı orada
            elif bd:
                load[bd] += t
            else:
                lost.append(b)
        for o in sorted(load):
            shift.append(dict(arizali=d, kalan=o, yuk_gbps=round(load[o], 2),
                              kullanim_tek_hat=round(load[o] / DIST_CORE_GBPS * 100, 1),
                              kullanim_ecmp=round(load[o] / (2 * DIST_CORE_GBPS) * 100, 1),
                              servis_disi_bina=lost))
    toplam = sum(tot_by_b.values())
    return dict(binalar=rows, dagitim=dsl, dagitim_arizasi=shift, kampus_toplam_gbps=round(toplam, 2),
                ihlal_20_1_aktif_pasif=[x["bina"] for x in rows if x["oran_aktif_pasif"] > OVERSUB_TARGET],
                ihlal_20_1_aktif_aktif=[x["bina"] for x in rows if x["oran_aktif_aktif"] > OVERSUB_TARGET])
