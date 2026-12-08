"""Arıza senaryosunun cihaz ve yedek hat ayrıntısı (ADR-032, H3 P4): kim koptu, hangi bina yedeğe geçti?

Neden? /senaryo yalnız bina düzeyinde sonuç veriyordu (ayakta / kısmi / çevrimdışı). Mantıksal ekran arızada
kopan CİHAZLARI kırmızı, yedeğe geçen binaları ve devreye giren yedek hatları vurgulu gösterir. Bunu ekranda
hesaplamak ağ kuralını arayüze kopyalamak olurdu (ADR-028'deki gerekçe); hesap backend'de, tek yerde kalır.

Neden ayrı modül (graf.py değil)? graf.py doğrulayıcıdan "satır satırına aynen" taşındı ve rapor ondan çıkar;
Ctx.impact'e dokunmamak golden master'ı ve 22/22'yi korur. Bu modül aynı graph() fonksiyonunu ve aynı ulaşılabilirlik
tanımını (çekirdekten bağlı bileşen) kullanır; yalnız ek bilgi üretir.

Tanımlar:
    kopan cihaz      : arızalı sayılmayan ama hiçbir çekirdeğe ulaşamayan cihaz (Ctx.impact'teki "kayıp" ile aynı ölçüt).
    yedeğe geçen bina: yedek bina hattı (BUILDING_UPLINK, BACKUP) kopuk değil ve o hat çıkarılınca binanın en az bir
                       uç cihazı çekirdeğe ulaşamaz hâle geliyor; yani şu an o cihazların trafiğini yedek hat taşıyor.
    devreye giren    : yedeğe geçen binaların yedek hatları.
Arıza yoksa birincil yol ayaktadır, hiçbir bina yedekte görünmez.
"""
import networkx as nx

from backend.app.alan.graf import Ctx, graph, uplinks


def _ulasilabilir(g: nx.MultiGraph, cekirdekler: list[str]) -> set[str]:
    """Çekirdeklerden ulaşılabilen düğümler (Ctx.impact ile aynı yöntem)."""
    r: set[str] = set()
    for c in cekirdekler:
        if c in g and c not in r:
            r |= nx.node_connected_component(g, c)
    return r


def yedek_gecisi(ctx: Ctx, drop_nodes=(), drop_links=()) -> dict[str, list[str]]:
    """Senaryonun cihaz/yedek ayrıntısı. Örnek (Fırat): TEK-DS01 arızalı → yedege_gecen_binalar ["TEK"],
    devreye_giren_yedekler TEK'in yedek hattı, kopan_cihazlar SAG/SPB/SUR'un cihazları.
    Dönüş: {kopan_cihazlar, yedege_gecen_binalar, devreye_giren_yedekler} (her biri sıralı)."""
    drop_nodes, drop_links = set(drop_nodes), set(drop_links)
    g = graph(ctx.devices, ctx.links, drop_nodes, drop_links)
    erisim = _ulasilabilir(g, ctx.cores)
    kopan = sorted(d for d in ctx.dev if d not in drop_nodes and d not in erisim)

    _, yedekler = uplinks(ctx)
    gecen, devrede = [], []
    for bina, hat in sorted(yedekler.items()):
        a, b, kod = hat["source_device"], hat["target_device"], hat["link_id"]
        if kod in drop_links or not g.has_edge(a, b, key=kod):
            continue                                    # yedek hat kopuk ya da ucu arızalı: taşıyamaz
        uc = [d for d in ctx.edge.get(bina, []) if d in erisim]
        if not uc:
            continue
        g.remove_edge(a, b, key=kod)
        yedeksiz = _ulasilabilir(g, ctx.cores)
        g.add_edge(a, b, key=kod)
        if any(d not in yedeksiz for d in uc):
            gecen.append(bina)
            devrede.append(kod)
    return {"kopan_cihazlar": kopan, "yedege_gecen_binalar": gecen, "devreye_giren_yedekler": sorted(devrede)}
