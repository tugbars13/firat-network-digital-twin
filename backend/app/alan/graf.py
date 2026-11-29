"""Ağ grafiği ve arıza etki analizi.

Neden burada? Bu kod önceden scripts/topoloji_dogrula.py içindeydi ve backend onu
sys.path hilesiyle import ediyordu. Artık tek kaynak burasıdır: doğrulama raporu
da arayüzdeki arıza sonucu da aynı fonksiyondan çıkar.

"Önce taşı, sonra değiştir" ilkesiyle kod satırı satırına aynen taşındı; adlar
(graph, Ctx, impact, service) da bilerek değiştirilmedi. Türkçeleştirme ve
genelleştirme sonraki adımların işidir (docs/mimari_kararlar.md, ADR-007).

Girdi biçimi: CSV'den okunmuş düz sözlükler (devices.csv / links.csv satırları,
İngilizce sütun adlarıyla). Bu modül dosya okumaz; veriyi depo katmanı getirir.
"""
from collections import defaultdict

import networkx as nx

EDGE_TYPES = ("ACCESS", "SERVER_SWITCH", "AP")   # bina içi uç cihazlar (etki sayımında kullanılır)


def graph(devices, links, drop_nodes=(), drop_links=()):
    """Cihazları düğüm, bağlantıları kenar yapan çoklu grafik (MultiGraph).

    drop_nodes / drop_links: arızalı sayılan cihaz ve bağlantı kimlikleri; grafiğe
    hiç eklenmezler. Neden MultiGraph? İki cihaz arasında birden çok bağlantı
    olabilir (ör. birincil ve yedek); biri koptuğunda diğeri yolu taşımaya devam
    etmelidir. Ucu grafikte olmayan bağlantı atlanır (arızalı cihazın hatları).
    """
    g = nx.MultiGraph()
    for d in devices:
        if d["device_id"] not in drop_nodes:
            g.add_node(d["device_id"])
    for l in links:
        if l["link_id"] in drop_links:
            continue
        a, b = l["source_device"], l["target_device"]
        if a in g and b in g:
            g.add_edge(a, b, key=l["link_id"])
    return g


class Ctx:
    """Bir kampüs modelinin (binalar, cihazlar, bağlantılar) analiz bağlamı.

    Neden bir sınıf? Bina → AP ve bina → uç cihaz listeleri ile çekirdek listesi bir
    kez hesaplanır; her arıza senaryosu (yüzlerce kez) bunları yeniden kullanır.
    """

    def __init__(self, bld, devices, links):
        self.bld, self.devices, self.links = bld, devices, links
        self.dev = {d["device_id"]: d for d in devices}
        self.aps = defaultdict(list)
        for d in devices:
            if d["device_type"] == "AP":
                self.aps[d["building_id"]].append(d["device_id"])
        self.cores = [d["device_id"] for d in devices if d["device_type"] == "CORE"]
        self.edge = defaultdict(list)
        for d in devices:
            if d["device_type"] in EDGE_TYPES:
                self.edge[d["building_id"]].append(d["device_id"])

    def impact(self, drop_nodes=(), drop_links=()):
        """Arızanın etkisi: çevrimdışı/kısmi binalar, kaybedilen AP ve uç cihaz (erişim, sunucu switch'i, AP) sayısı.

        Yöntem: arızalı elemanlar çıkarılmış grafikte çekirdek switch'lerinden
        ulaşılabilen düğümler bulunur. Çekirdeğe ulaşamayan cihaz "kayıp" sayılır.
        Bütün AP'leri kopan bina çevrimdışı, bir kısmı kopan bina kısmidir.
        """
        g = graph(self.devices, self.links, drop_nodes, drop_links)
        reach = set()
        for c in self.cores:
            if c in g:
                reach |= nx.node_connected_component(g, c)
        per = {}
        for b in self.edge:
            aps = self.aps.get(b, [])
            ok = sum(1 for a in aps if a in reach)
            lost_dev = sum(1 for x in self.edge[b] if x not in reach)
            per[b] = dict(ap_ok=ok, ap_n=len(aps), cihaz_kayip=lost_dev)
        off = sorted(b for b, v in per.items() if v["ap_n"] and v["ap_ok"] == 0)
        part = sorted(b for b, v in per.items() if 0 < v["ap_ok"] < v["ap_n"])
        return dict(cevrimdisi=off, kismi=part, ap_kayip=sum(v["ap_n"] - v["ap_ok"] for v in per.values()),
                    cihaz_kayip=sum(v["cihaz_kayip"] for v in per.values()), bina=per)

    def service(self, drop_nodes=(), drop_links=()):
        """Her bina için çekirdeğe ulaşabilen AP oranı."""
        g = graph(self.devices, self.links, drop_nodes, drop_links)
        reach = set()
        for c in self.cores:
            if c in g:
                reach |= nx.node_connected_component(g, c)
        out = {}
        for b, aps in self.aps.items():
            ok = sum(1 for a in aps if a in reach)
            out[b] = (ok, len(aps))
        return out
