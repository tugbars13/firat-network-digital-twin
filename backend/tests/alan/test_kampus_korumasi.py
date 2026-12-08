"""KampusKorumasi (ADR-031): saf kural; hangi kampüsün korunduğu dışarıdan verilir."""
import pytest

from backend.app.alan.hatalar import KorunanKampus
from backend.app.alan.kampus_korumasi import KampusKorumasi, korunan_listesi


def test_korunan_kampus_denetimi():
    k = KampusKorumasi(frozenset({"firat"}), "firat-deneme")
    assert k.salt_okunur_mu("firat") and not k.salt_okunur_mu("firat-deneme")
    with pytest.raises(KorunanKampus) as h:
        k.denetle("firat")
    assert h.value.mesaj == "Bu örnek kampüs salt okunur; denemeler için firat-deneme kullanın."
    k.denetle("firat-deneme")                                  # korunmayan: hata yok


def test_varsayilan_hicbirini_korumaz():
    KampusKorumasi().denetle("firat")
    with pytest.raises(KorunanKampus) as h:
        KampusKorumasi(frozenset({"x"})).denetle("x")
    assert h.value.mesaj == "Bu örnek kampüs salt okunur."     # deneme kampüsü yoksa öneri yok


def test_yapilandirma_listesi():
    assert korunan_listesi("firat") == {"firat"}
    assert korunan_listesi(" firat, ornek ,") == {"firat", "ornek"}
    assert korunan_listesi("") == frozenset()
