"""alan/fark.py: satir_farki (iki listeyi ekle/guncelle/sil adımlarına çevirir) ve tersi farki_uygula."""
import pytest

from backend.app.alan.fark import Degisiklik, FarkHatasi, farki_uygula, satir_farki


def test_ayni_listeler_fark_yok():
    a = [{"id": "A", "x": "1"}]
    assert satir_farki(a, [dict(a[0])], "id") == []


def test_guncellemede_yalniz_degisen_alanlar_yazilir():
    once = [{"id": "A", "x": "1", "y": "2"}]
    sonra = [{"id": "A", "x": "1", "y": "3"}]
    assert satir_farki(once, sonra, "id") == [Degisiklik("guncelle", "A", {"y": "3"})]


def test_ekle_ve_sil():
    once = [{"id": "A"}, {"id": "B"}]
    sonra = [{"id": "B"}, {"id": "C", "x": "9"}]
    assert satir_farki(once, sonra, "id") == [Degisiklik("sil", "A", None),
                                              Degisiklik("ekle", "C", {"id": "C", "x": "9"})]


def test_sira_kararli_once_mevcutlar_sonra_eklenenler():
    once = [{"id": "B", "x": "1"}, {"id": "A", "x": "1"}]
    sonra = [{"id": "Z"}, {"id": "A", "x": "2"}, {"id": "B", "x": "2"}]
    assert [d.kod for d in satir_farki(once, sonra, "id")] == ["B", "A", "Z"]


@pytest.mark.parametrize("once, sonra", [
    ([{"id": "A", "x": "1"}], [{"id": "A", "x": "2"}]),                                  # güncelle
    ([{"id": "A"}, {"id": "B"}], [{"id": "B"}, {"id": "C", "x": "9"}]),                  # sil + ekle
    ([{"id": "A", "x": "1", "y": "2"}], [{"id": "A", "x": "1"}]),                       # sütun kaldır
    ([{"id": "A", "x": "1"}, {"id": "B", "x": "1"}], [{"id": "A", "x": "1"}, {"id": "B", "x": "5"}, {"id": "C"}]),
])
def test_farki_uygula_satir_farkinin_tersidir(once, sonra):
    assert farki_uygula(once, satir_farki(once, sonra, "id"), "id") == sonra


def test_farki_uygula_girdiyi_degistirmez():
    once = [{"id": "A", "x": "1"}]
    farki_uygula(once, [Degisiklik("guncelle", "A", {"x": "2"})], "id")
    assert once == [{"id": "A", "x": "1"}]


@pytest.mark.parametrize("d", [Degisiklik("guncelle", "YOK", {"x": "1"}), Degisiklik("sil", "YOK", None),
                               Degisiklik("ekle", "A", {"id": "A"}), Degisiklik("tasi", "A", None)])
def test_farki_uygula_uygulanamayan_degisiklikte_hata_verir(d):
    with pytest.raises(FarkHatasi):
        farki_uygula([{"id": "A"}], [d], "id")
