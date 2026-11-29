"""Alan katmanı testlerinin ortak küçük sentetik ağı (Fırat verisi DEĞİL).

Neden ayrı dosya? Grafik, kapasite ve senaryo testleri aynı ağı kullanır; kopyalamak
yerine tek yerde tutulur. Ağ kâğıt üzerinde hesaplanabilecek kadar küçüktür:

    C1 ═ C2                (iki çekirdek, DC binasında, birbirine bağlı)
    ║ ╲╱ ║
    D1   D2                (iki dağıtım: D1 B1'de, D2 B2'de; ikisi de iki çekirdeğe bağlı)
    │ ╲   ╲
    │  Y    X-AS02         X binası: AS01 → D1 (birincil), AS02 → D2 (yedek), AS01–AS02 halka
    X-AS01                 Y binası: yalnız Y-AS01 → D1 (yedeksiz)

SRLG: D1'in iki çekirdek hattı aynı güzergâhta (SRLG-D1-DC), D2'ninkiler de (SRLG-D2-DC).

Kapasite için bina satırları (varsayılan Fırat ayarlarıyla: 1 Gbps uç port, 10 Gbps bina
hattı, kablosuz 2 Mbps, kablolu 5 Mbps, öğrenci payı 0,85):
    X: 2 AP + 10 kablolu = 12 Gbps uç port → 12/10 = 1,2:1 (aktif-aktif 0,6:1)
       yük = 100 cihaz × 2 + 10 × 5 = 250 Mbps; hat 1 = ceil(85) × 2 = 170 Mbps, hat 2 = 80 Mbps
    Y: 1 AP + 250 kablolu = 251 Gbps → 25,1:1 (20:1 aşımı)
       yük = 50 × 2 + 250 × 5 = 1.350 Mbps
"""
from backend.app.alan.graf import Ctx


def cihaz(id_, tur, bina, rol=""):
    return {"device_id": id_, "device_type": tur, "building_id": bina, "role": rol}


def hat(id_, a, b, tur="", yon="PRIMARY", srlg=""):
    return {"link_id": id_, "source_device": a, "target_device": b,
            "link_type": tur, "primary_or_backup": yon, "srlg": srlg}


CIHAZLAR = [
    cihaz("C1", "CORE", "DC", "core"), cihaz("C2", "CORE", "DC", "core"),
    cihaz("D1", "DISTRIBUTION", "B1", "distribution"), cihaz("D2", "DISTRIBUTION", "B2", "distribution"),
    cihaz("X-AS01", "ACCESS", "X", "uplink-primary"), cihaz("X-AS02", "ACCESS", "X", "uplink-backup"),
    cihaz("X-AP1", "AP", "X", "wireless"), cihaz("X-AP2", "AP", "X", "wireless"),
    cihaz("Y-AS01", "ACCESS", "Y", "uplink-primary"), cihaz("Y-AP1", "AP", "Y", "wireless"),
]
HATLAR = [
    hat("L1", "C1", "C2", "CORE_INTERCONNECT", srlg="SITE-DC"),
    hat("L2", "D1", "C1", "DIST_CORE", "PRIMARY", "SRLG-D1-DC"), hat("L3", "D1", "C2", "DIST_CORE", "BACKUP", "SRLG-D1-DC"),
    hat("L4", "D2", "C1", "DIST_CORE", "PRIMARY", "SRLG-D2-DC"), hat("L5", "D2", "C2", "DIST_CORE", "BACKUP", "SRLG-D2-DC"),
    hat("L6", "X-AS01", "D1", "BUILDING_UPLINK", "PRIMARY", "SRLG-X-D1"),
    hat("L7", "X-AS02", "D2", "BUILDING_UPLINK", "BACKUP", "SRLG-X-D2"),
    hat("L8", "X-AS01", "X-AS02", "ACCESS_RING", srlg="SITE-X"),
    hat("L9", "X-AP1", "X-AS01", "AP_ACCESS"), hat("L10", "X-AP2", "X-AS02", "AP_ACCESS"),
    hat("L11", "Y-AS01", "D1", "BUILDING_UPLINK", "PRIMARY", "SRLG-Y-D1"),
    hat("L12", "Y-AP1", "Y-AS01", "AP_ACCESS"),
]
BINALAR = [
    {"kod": "DC", "ap": "0", "kablolu": "0", "cihaz": "0"},       # veri merkezi: kapasite tablosuna girmez
    {"kod": "X", "ap": "2", "kablolu": "10", "cihaz": "100"},
    {"kod": "Y", "ap": "1", "kablolu": "250", "cihaz": "50"},
]


def ctx():
    return Ctx(BINALAR, CIHAZLAR, HATLAR)
