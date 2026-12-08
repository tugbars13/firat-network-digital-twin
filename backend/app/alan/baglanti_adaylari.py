"""Bağlanabilir aday cihazlar (ADR-028, H3 P3): bir cihazdan hangi cihazlara kablo çekilebilir?

Neden? Mantıksal ekranda kullanıcı bir cihazdan kablo sürüklerken bağlanamayacak cihazlar soluk görünür;
yanlış yere bırakıp 409/422 almak yerine baştan doğru yeri görür (Packet Tracer'daki boş port seçimi gibi).

Neden backend'de (K8 b)? Kural zaten burada: tür tablosu (baglanti_turu.py), port doluluğu (port_dolulugu.py),
aynı kablo (T5) ve üst hat sınırı (ADR-023). Arayüze kopyalansaydı iki yerde aynı kural olurdu ve biri
değişince öteki sessizce yanlış söylerdi. Bu fonksiyon POST /baglantilar'ın reddedeceği durumları ÖNCEDEN
söyler; hiçbir şey yazmaz. Kanıt: tests/firat/test_firat_adaylar.py (aday → POST 201, elenen → 409/422).

Elenme nedenleri (POST'taki karşılığı):
    tanimsiz-tur    tablo bu iki türü bağlamıyor ya da bakır/halka bina dışına çıkıyor   → 422
    ayni-kablo      iki cihaz arasında aynı türde kablo zaten var (T5, H2-K5)          → 409
    port-dolu       hedefin boş portu yok (H2-K6)                                       → 409
    ust-hat-siniri  üst hat grubunda birincil ve yedek zaten var (ADR-023)              → 409
Kaynağın kendi portu doluysa hiçbir cihaz aday değildir (kaynak_dolu). kaynak_port, kaynağın port doluluğunu
(kullanılan / kapasite) taşır: arayüz "Boş port yok (1/1 dolu)" nedenini kendisi hesaplamadan yazabilsin diye.
Modeli bilinmeyen cihazın kapasitesi yoktur (ör. CSV deposu): port denetlenmez, POST'ta da denetlenmez.
"""
from collections import defaultdict
from dataclasses import dataclass, field

from backend.app.alan.ag_modeli import AgModeli
from backend.app.alan.baglanti_turu import baglanti_turu_bul, eksik_rol, ust_hat_grubu
from backend.app.alan.port_dolulugu import PortDurumu

NEDENLER = ("tanimsiz-tur", "ayni-kablo", "port-dolu", "ust-hat-siniri")


@dataclass(frozen=True)
class Aday:
    kod: str
    baglanti_turu: str
    hiz_gbps: str             # links.csv biçiminde metin (API katmanı sayıya çevirir)
    yedek: bool | None        # üst hatta eklenirse alacağı rol (eksik olan); üst hat değilse None


@dataclass(frozen=True)
class AdayListesi:
    kaynak: str
    kaynak_dolu: bool
    adaylar: list[Aday] = field(default_factory=list)
    elenen: dict[str, list[str]] = field(default_factory=dict)
    kaynak_port: PortDurumu | None = None   # modeli bilinmeyen cihazda (CSV deposu) None


def _bos_port_yok(ag: AgModeli, kod: str) -> bool:
    """Bir kablo daha eklenince port aşılır mı? (PortDolu kuralı: kullanılan + 1 > kapasite)"""
    durum = ag.port_durumu.get(kod)
    return durum is not None and durum.kapasite is not None and durum.kullanilan + 1 > durum.kapasite


def baglanti_adaylari(ag: AgModeli, kaynak: str) -> AdayListesi:
    """kaynak cihazdan kablo çekilebilecek cihazlar (kod sırasıyla) ve elenenler (nedene göre).

    Örnek (Fırat): baglanti_adaylari(ag, "MUH-DS01") → adaylar arasında MUH-AS03 (BUILDING_UPLINK, 10G);
    MUH-AS01 "ayni-kablo"da (L0047 zaten var); BIDB-CS01 "ayni-kablo"da (L0002).
    kaynak yoksa KeyError (servis 404'e çevirir).
    """
    k = ag.bul("cihaz", kaynak)
    if k is None:
        raise KeyError(kaynak)
    kaynak_port = ag.port_durumu.get(kaynak)
    if _bos_port_yok(ag, kaynak):
        return AdayListesi(kaynak, True, kaynak_port=kaynak_port)

    var_olan = {(frozenset((l["source_device"], l["target_device"])), l["link_type"]) for l in ag.baglantilar}
    cihaz_binasi = {d["device_id"]: d["building_id"] for d in ag.cihazlar}
    gruplar: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: {"PRIMARY": [], "BACKUP": []})
    for l in ag.baglantilar:
        g = ust_hat_grubu(l, cihaz_binasi)
        if g is not None:
            gruplar[g].setdefault(l["primary_or_backup"], []).append(l["link_id"])

    adaylar: list[Aday] = []
    elenen: dict[str, list[str]] = {n: [] for n in NEDENLER}
    for d in sorted(ag.cihazlar, key=lambda x: x["device_id"]):
        kod = d["device_id"]
        if kod == kaynak:
            continue
        try:
            bt = baglanti_turu_bul(k, d, ag.kural_ayari)
        except ValueError:
            elenen["tanimsiz-tur"].append(kod)
            continue
        if (frozenset((kaynak, kod)), bt.tur) in var_olan:
            elenen["ayni-kablo"].append(kod)
            continue
        if _bos_port_yok(ag, kod):
            elenen["port-dolu"].append(kod)
            continue
        yedek = None
        if bt.ust_hat_mi:
            grup = ust_hat_grubu({"link_type": bt.tur, "source_device": bt.kaynak}, cihaz_binasi)
            rol = eksik_rol(gruplar[grup])
            if rol is None:
                elenen["ust-hat-siniri"].append(kod)
                continue
            yedek = rol == "BACKUP"
        adaylar.append(Aday(kod, bt.tur, bt.hiz_gbps, yedek))
    return AdayListesi(kaynak, False, adaylar, elenen, kaynak_port)
