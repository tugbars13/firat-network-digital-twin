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
from collections import Counter, defaultdict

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


VERI_MERKEZI_TURLERI = ("CORE", "SERVER_SWITCH")


def veri_merkezi_bul(devices):
    """Veri merkezi binası: en çok çekirdek + sunucu switch'i barındıran bina.

    Neden bu kural? Önceden veri merkezi koda "BIDB" olarak yazılıydı. "Çekirdeklerin
    binası" demek yetmez: Senaryo B'de çekirdeklerden biri (CS02) Kütüphane'dedir ve
    iki bina eşit kalır. Sunucu switch'leri de sayılınca karar netleşir (A: BIDB 4,
    B: BIDB 3 – KUT 1). Eşitlikte veri sırasında ilk gelen bina seçilir (belirlenimci).
    Hiç çekirdek/sunucu switch'i yoksa None döner (ör. yeni, boş kampüs).
    Veritabanında bina.veri_merkezi_mi işareti vardır (30 Kasım); içe aktarma işaretin bu
    kuralla aynı binayı gösterdiğini denetler (servisler/aktarim_servisi.py).
    """
    sayim = Counter(d["building_id"] for d in devices if d["device_type"] in VERI_MERKEZI_TURLERI)
    # most_common eşit sayılarda ilk karşılaşılanı öne koyar (Python belgesiyle garanti)
    return sayim.most_common(1)[0][0] if sayim else None


def kisa_ad(cihaz_kodu):
    """Cihaz kodundan bina önekini atar: "BIDB-CS01" -> "CS01".

    Neden? Rapor metinleri ("CS01 ve CS02 aynı anda arızalı") ve JSON anahtarları
    (cekirdek_CS01) kısa adı kullanır; veriden üretilince metin değişmesin. Önek
    yoksa kodun kendisi döner.
    """
    return cihaz_kodu.split("-", 1)[-1]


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
        # Rol kodları veriden bulunur (önceden "BIDB-CS01", ("MUH","TEK","REK") gibi Fırat'a özel sabitlerdi)
        self.sunucu_switchleri = [d["device_id"] for d in devices if d["device_type"] == "SERVER_SWITCH"]
        self.dagitimlar = [d["device_id"] for d in devices if d["device_type"] == "DISTRIBUTION"]
        self.veri_merkezi = veri_merkezi_bul(devices)
        self.edge = defaultdict(list)
        for d in devices:
            if d["device_type"] in EDGE_TYPES:
                self.edge[d["building_id"]].append(d["device_id"])
        # AP'si olmayan ama switch'i olan binalar (ADR-044; ör. santral): durumları switch'lerinden anlaşılır
        self.apsiz = frozenset(b for b in self.edge if b not in self.aps)

    def impact(self, drop_nodes=(), drop_links=()):
        """Arızanın etkisi: çevrimdışı/kısmi binalar, kaybedilen AP ve uç cihaz (erişim, sunucu switch'i, AP) sayısı.

        Yöntem: arızalı elemanlar çıkarılmış grafikte çekirdek switch'lerinden
        ulaşılabilen düğümler bulunur. Çekirdeğe ulaşamayan cihaz "kayıp" sayılır.
        Bütün AP'leri kopan bina çevrimdışı, bir kısmı kopan bina kısmidir. Hiç AP'si olmayan binada (Ctx.apsiz)
        aynı ölçüt switch'lere uygulanır; yoksa santralın hattı kopsa kimse görmezdi (ADR-044).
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
        ayakta = {b: (v["ap_ok"], v["ap_n"]) if v["ap_n"] else (len(self.edge[b]) - v["cihaz_kayip"], len(self.edge[b]))
                  for b, v in per.items()}
        off = sorted(b for b, (ok, n) in ayakta.items() if n and ok == 0)
        part = sorted(b for b, (ok, n) in ayakta.items() if 0 < ok < n)
        return dict(cevrimdisi=off, kismi=part, ap_kayip=sum(v["ap_n"] - v["ap_ok"] for v in per.values()),
                    cihaz_kayip=sum(v["cihaz_kayip"] for v in per.values()), bina=per)

    def service(self, drop_nodes=(), drop_links=()):
        """Her bina için çekirdeğe ulaşabilen AP oranı (AP'siz binada switch oranı, Ctx.apsiz)."""
        g = graph(self.devices, self.links, drop_nodes, drop_links)
        reach = set()
        for c in self.cores:
            if c in g:
                reach |= nx.node_connected_component(g, c)
        out = {}
        for b, aps in [*self.aps.items(), *((b, self.edge[b]) for b in self.edge if b in self.apsiz)]:
            ok = sum(1 for a in aps if a in reach)
            out[b] = (ok, len(aps))
        return out


def uplinks(ctx):
    """Bina -> (birincil hat, yedek hat ya da None).

    Neden burada? Kapasite hesabı (alan/kapasite.py), doğrulayıcı ve bina bazında
    yedeklilik testi aynı sorguyu kullanır; modelin ortak bir sorgusudur.
    Taşındı: scripts/topoloji_dogrula.py (metin aynen).
    """
    p, b = {}, {}
    for l in ctx.links:
        if l["link_type"] != "BUILDING_UPLINK" or l["source_device"] not in ctx.dev:
            continue
        k = ctx.dev[l["source_device"]]["building_id"]
        (p if l["primary_or_backup"] == "PRIMARY" else b)[k] = l
    return p, b
