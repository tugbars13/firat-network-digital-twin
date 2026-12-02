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


# --- bina işlemleri için "tam" kampüs (H2 2b) -----------------------------------------------------
# Yukarıdaki ağın aynısı, ama bina satırları gerçek bir kampüsteki gibi TAM: kullanıcı, kat, konum,
# kritik; binalar arası hatların uzunluğu K9 ile. Neden ayrı? Yukarıdaki BINALAR kapasite testleri için
# elle seçilmiş sayılar içerir (K1–K4'e uymaz); bina kuralları (K2/K5/K7) ve K9 ise tam satır ister.
#   DC: veri merkezi · B1: D1'in binası · B2: D2'nin binası
#   X : 1.600 kullanıcı → K7 gereği iki hat; iki hattı var (L6 birincil, L7 yedek)
#   Y : 400 kullanıcı, kritik değil → tek hat yeterli (L11)
#   IP planı Fırat'ınki gibi: X = bina 4 (10.1.4.x / 10.2.4.x), Y = bina 5

def tam_bina(kod, tur="Fakülte", kat=1, kullanici=0, enlem=38.0, boylam=39.0, kritik=False, bolge="Orta"):
    return {"kod": kod, "ad": f"{kod} binası", "tur": tur, "kat": str(kat), "kullanici": str(kullanici),
            "yerleske": "Örnek yerleşke", "bolge": bolge, "enlem": str(enlem), "boylam": str(boylam),
            "konum_kaynagi": "sentetik", "kritik": str(kritik)}


HIZ = {"CORE_INTERCONNECT": "40", "DIST_CORE": "40", "BUILDING_UPLINK": "10", "ACCESS_RING": "10", "AP_ACCESS": "1"}


def tam_kampus():
    """(binalar, cihazlar, hatlar): hesaplanan bina sütunları da dolu (SqlDeposu'nun okuduğu gibi)."""
    from backend.app.alan.ag_modeli import AgModeli
    from backend.app.alan.bina_hesabi import binalari_yenile
    from backend.app.alan.geo import mesafe
    from backend.app.alan.kampus_ayarlari import KampusAyarlari

    binalar = [tam_bina("DC", "Veri merkezi", 2, 0, 38.000, 39.000, True, "Çekirdek"),
               tam_bina("B1", "Destek binası", 1, 0, 38.002, 38.998),
               tam_bina("B2", "Destek binası", 1, 0, 38.002, 39.002),
               tam_bina("X", kat=3, kullanici=1600, enlem=38.004, boylam=38.999),
               tam_bina("Y", kat=2, kullanici=400, enlem=38.004, boylam=39.003)]
    yer = {b["kod"]: b for b in binalar}
    bina_of = {d["device_id"]: d["building_id"] for d in CIHAZLAR}
    hatlar = []
    for h in HATLAR:
        a, c = bina_of[h["source_device"]], bina_of[h["target_device"]]
        hatlar.append({**h, "bandwidth_gbps": HIZ[h["link_type"]],
                       "fiber_length_m": str(mesafe(yer[a], yer[c])) if a != c else "",
                       "length_basis": "K9 (bina koordinatlarından)" if a != c else "bina içi – uzunluk tanımlanmadı"})
    # Yönetim IP'leri (T8) ve katlar: gerçek satırlar gibi. Altyapı 10.0.0.x, X ve Y kendi ağlarında.
    ip = {"C1": "10.0.0.1", "C2": "10.0.0.2", "D1": "10.0.0.11", "D2": "10.0.0.12",
          "X-AS01": "10.1.4.1", "X-AS02": "10.1.4.2", "X-AP1": "10.2.4.1", "X-AP2": "10.2.4.2",
          "Y-AS01": "10.1.5.1", "Y-AP1": "10.2.5.1"}
    cihazlar = [{**d, "device_name": d["device_id"], "management_ip": ip[d["device_id"]],
                 "floor": "1" if d["building_id"] in ("X", "Y") else ""} for d in CIHAZLAR]
    m = AgModeli(binalar, cihazlar, hatlar, KampusAyarlari())
    return binalari_yenile(binalar, m.bina_hesabi), cihazlar, hatlar
