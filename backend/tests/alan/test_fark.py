"""alan/fark.py: satir_farki — iki satır listesini ekle/guncelle/sil adımlarına çevirir."""
from backend.app.alan.fark import Degisiklik, satir_farki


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
