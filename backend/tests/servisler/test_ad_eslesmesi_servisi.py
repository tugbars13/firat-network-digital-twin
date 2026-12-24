"""servisler/ad_eslesmesi_servisi.py (ADR-038 ek 2), test veritabanında, uydurma kampüs (Docker kapalıysa atlanır):
tablo yazmaz; --yaz kodları ve ad düzeltmelerini TEK işlemde yazar; dosyaya çıkar, yeniden kurulumda geri gelir; geri alınır."""
import pytest

from backend.app.alan.hatalar import KorunanKampus
from backend.app.alan.kampus_korumasi import KampusKorumasi
from backend.app.depo.sql_deposu import SqlDeposu
from backend.app.servisler.ad_eslesmesi_servisi import _komut_satiri, yaz
from backend.app.servisler.bina_adlari_servisi import dosyadan_uygula, dosyaya_yaz
from backend.tests.servisler.test_bina_adlari_servisi import adlar, aktar, kod_of, servis


@pytest.fixture
def kampus(oturum, motor):
    aktar(oturum)
    s = servis(motor)
    s.kampus_deposu.kampus_ekle("firat", "Örnek")
    for kod, ad, tur in [("VET", "Veteriner Fakültesi", "Fakülte"), ("BIDB", "Bilgi İşlem", "Veri merkezi"),
                         ("ECZ", "Eczacılık Fakültesi", "Fakülte")]:
        s.bina_ekle("firat", {"kod": kod, "ad": ad, "tur": tur, "kat": "4", "kullanici": "700", "kritik": "True", "bolge": "", "yerleske": "",
                              "enlem": "0.005", "boylam": "0.005"})
    s.bina_guncelle("kurgu", kod_of(motor, "ov-google"), {"ad": "BILGI ISLEM"})
    return s


def test_tablo_yazmaz_yaz_tek_islemde_yazar(kampus, oturum, motor, tmp_path, capsys):
    google, avlulu = kod_of(motor, "ov-google"), kod_of(motor, "ov-avlulu")
    duzeltme = tmp_path / "d.csv"
    duzeltme.write_text(f"kod,ad\n{google},Bilgi İşlem\n{avlulu},Lojman\n", encoding="utf-8")
    komut = ["--kampus", "kurgu", "--duzeltmeler", str(duzeltme)]
    surum = SqlDeposu(motor, "kurgu").surum()
    assert _komut_satiri(komut, kampus) == 0
    assert "ECZ   SORULACAK" in capsys.readouterr().out and SqlDeposu(motor, "kurgu").surum() == surum
    assert _komut_satiri([*komut, "--yaz"], kampus) == 0
    depo = SqlDeposu(motor, "kurgu")
    b = {x["kod"]: x for x in depo.binalar()}
    assert depo.surum() == surum + 1 and google not in b
    assert {k: b["BIDB"][k] for k in ("ad", "tur", "kat", "kullanici", "kritik", "ag_kapsaminda", "ad_kaynagi")} == {
        "ad": "Bilgi İşlem", "tur": "Veri merkezi", "kat": "4", "kullanici": "700", "kritik": "True",
        "ag_kapsaminda": "True", "ad_kaynagi": "elle + ad eşleşmesi"}
    assert b["VET"]["ad"] == "Kurgu Üniversitesi Veteriner Fakültesi" and b[avlulu]["ad"] == "Lojman"

    once, dosya = adlar(motor), tmp_path / "adlar.csv"                    # kodlar da dosyayla geri gelir
    assert dosyaya_yaz(servis(motor), "kurgu", dosya) == 3
    aktar(oturum, yeniden=True)
    assert dosyadan_uygula(servis(motor), "kurgu", dosya).bulunamayan == [] and adlar(motor) == once


def test_korunan_kampuse_yazilmaz(kampus, motor):
    with pytest.raises(KorunanKampus):
        yaz(servis(motor, KampusKorumasi(frozenset({"kurgu"}))), "kurgu", {})
