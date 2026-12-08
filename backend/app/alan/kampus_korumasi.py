"""Korunan kampüs (ADR-031, H3 P3c): örnek kampüse arayüzden ya da API'den yazılamaz.

Neden? 8 Aralık'ta elle denemede asıl `firat` kampüsünde yanlışlıkla bir kablo (L0577) silindi; kural
("firat'a yazma, firat-deneme'yi kullan") yalnız alışkanlıkla korunuyordu. Örnek kampüs doğrulayıcının,
mutasyon testinin ve golden master'ın dayandığı veridir; kazara değişmemeli.

Neden alan/'da? "Bu kampüse yazılabilir mi?" bir iş kuralıdır: FastAPI'yi ve veritabanını bilmez.
Hangi kampüslerin korunduğu dışarıdan (yapılandırma: KORUNAN_KAMPUSLER) verilir; servis yazmadan önce
denetle()'yi çağırır. Depo bu kuralı bilmez: içe aktarma (ice --yeniden) depoya doğrudan yazar ve
etkilenmez; örnek kampüsü bilerek yenilemenin yolu odur.
"""
from dataclasses import dataclass, field

from backend.app.alan.hatalar import KorunanKampus


@dataclass(frozen=True)
class KampusKorumasi:
    """korunan: yazılamayan kampüs kodları; deneme: denemelerin yapılacağı kampüs (mesajda önerilir).
    Varsayılan boştur: hiçbir kampüs korunmaz (testler ve servisin kendi başına kullanımı)."""
    korunan: frozenset[str] = field(default_factory=frozenset)
    deneme: str | None = None

    def salt_okunur_mu(self, kod: str) -> bool:
        return kod in self.korunan

    def denetle(self, kod: str) -> None:
        """Korunan kampüse yazma istenirse KorunanKampus (API'de 403).

        Örnek: KampusKorumasi(frozenset({"firat"}), "firat-deneme").denetle("firat") → KorunanKampus
        """
        if self.salt_okunur_mu(kod):
            oneri = f"; denemeler için {self.deneme} kullanın" if self.deneme else ""
            raise KorunanKampus(f"Bu örnek kampüs salt okunur{oneri}.", ayrinti={"deneme_kampusu": self.deneme})


def korunan_listesi(metin: str) -> frozenset[str]:
    """Yapılandırmadaki virgüllü listeyi kümeye çevirir: "firat, ornek" → {"firat", "ornek"}; "" → boş küme."""
    return frozenset(k.strip() for k in metin.split(",") if k.strip())
