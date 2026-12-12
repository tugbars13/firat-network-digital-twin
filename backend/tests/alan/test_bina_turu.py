"""alan/bina_turu.py: sabit bina türü listesi ve yazım farkı eşleştirmesi (3 Aralık, /docs bulgu 1).

Bulgu: "Veri Merkezi" yazılan bina veri merkezi sayılmadı, K7 yanlış uyarı verdi. Eşleştirme büyük/küçük harf,
Türkçe karakter ve boşluk farkını tolere eder; listede olmayan tür None döner (API 422, içe aktarma durur).
3 Aralık (2): yaygın türler eklendi (Rektörlük ... Diğer); Fırat'ın dört türü ve yazımı değişmedi.
"""
from pathlib import Path

import pytest

from backend.app.alan.bina_hesabi import VERI_MERKEZI_TURU
from backend.app.alan.bina_turu import ACIKLAMALAR, BinaTuru, _anahtar, bina_turu_bul
from backend.app.depo.csv_deposu import CsvDeposu

VERI = Path(__file__).resolve().parents[3] / "data"


@pytest.mark.parametrize("yazim, beklenen", [
    ("Veri merkezi", "Veri merkezi"), ("Veri Merkezi", "Veri merkezi"), ("VERİ MERKEZİ", "Veri merkezi"),
    ("VERI MERKEZI", "Veri merkezi"), ("  veri   merkezi ", "Veri merkezi"),
    ("Fakülte", "Fakülte"), ("FAKÜLTE", "Fakülte"), ("fakulte", "Fakülte"),
    ("İdari", "İdari"), ("idari", "İdari"), ("IDARI", "İdari"), ("İDARİ", "İdari"),
    ("Destek binası", "Destek binası"), ("Destek Binası", "Destek binası"), ("DESTEK BİNASI", "Destek binası"),
    ("destek binasi", "Destek binası"),
    ("Rektörlük", "Rektörlük"), ("REKTORLUK", "Rektörlük"), ("kutuphane", "Kütüphane"), ("KÜTÜPHANE", "Kütüphane"),
    ("yurt", "Yurt"), ("HASTANE", "Hastane"), ("laboratuvar", "Laboratuvar"), ("Spor Tesisi", "Spor tesisi"),
    ("SPOR TESİSİ", "Spor tesisi"), ("yemekhane", "Yemekhane"), ("diger", "Diğer"), ("DİĞER", "Diğer"),
])
def test_yazim_farki_listedeki_yaziya_eslenir(yazim, beklenen):
    assert bina_turu_bul(yazim) == beklenen and bina_turu_bul(yazim).value == beklenen


@pytest.mark.parametrize("yazim", ["Otopark", "", "   ", "Veri", "Veri merkezi binası", "Fakülteler", "Spor"])
def test_listede_olmayan_tur_none(yazim):
    assert bina_turu_bul(yazim) is None


def test_iki_tur_ayni_anahtara_dusmez_ve_her_turun_aciklamasi_var():
    assert len({_anahtar(t.value) for t in BinaTuru}) == len(BinaTuru)
    assert set(ACIKLAMALAR) == set(BinaTuru)


def test_liste_sirasi_firatin_dort_turu_once_sonra_yaygin_turler():
    assert [t.value for t in BinaTuru] == ["Fakülte", "İdari", "Destek binası", "Veri merkezi", "Rektörlük",
                                           "Kütüphane", "Yurt", "Hastane", "Laboratuvar", "Spor tesisi",
                                           "Yemekhane", "Diğer", "Belirsiz"]


def test_firat_turleri_degismedi_ve_yazimlari_aynen():
    """Fırat'ın 20 binası hâlâ ilk dört türde (yeni türlere taşınmadı; golden master) ve yazım aynen kalır."""
    binalar = CsvDeposu(VERI).binalar()
    turler = {b["tur"] for b in binalar}
    assert turler == {"Fakülte", "İdari", "Destek binası", "Veri merkezi"}
    assert all(bina_turu_bul(t).value == t for t in turler)
    assert {b["kod"]: b["tur"] for b in binalar if b["kod"] in ("REK", "KUT", "YEM", "TIP", "SPB")} == {
        "REK": "İdari", "KUT": "Destek binası", "YEM": "Destek binası", "TIP": "Fakülte", "SPB": "Fakülte"}


def test_veri_merkezi_sabiti_tek_kaynaktan():
    assert VERI_MERKEZI_TURU == BinaTuru.VERI_MERKEZI == "Veri merkezi"
