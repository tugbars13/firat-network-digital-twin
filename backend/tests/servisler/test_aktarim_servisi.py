"""servisler/aktarim_servisi.py: genel davranış, küçük sentetik bir kampüsle (Docker kapalıysa atlanır).

Fırat'a özel sayılar tests/firat/test_firat_aktarim.py'dedir; burada "her kampüs için"
geçerli olması gereken kurallar sınanır: tek işlem, tekrar çalıştırma, veri merkezi.
"""
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlmodel import Session

from backend.app.depo.sql_modelleri import Baglanti, Bina, Cihaz, CihazKatalogu, KabloTuru, Kampus
from backend.app.depo.aktarim_eslemesi import AktarimHatasi
from backend.app.servisler.aktarim_servisi import KampusZatenVar, ice_aktar

TOPOLOJI = ["kod,ad,tur,kat,kullanici,enlem,boylam,bolge",
            "VM,Veri merkezi binası,Veri merkezi,2,50,38.10,39.10,Çekirdek",
            "FAK,Örnek fakülte,Fakülte,3,500,38.11,39.11,Batı"]
CIHAZLAR = ["device_id,device_name,device_type,building_id,management_ip,status,role,floor",
            "VM-CS01,Çekirdek 1,CORE,VM,10.9.0.1,up,core,",
            "FAK-AS01,Erişim 1,ACCESS,FAK,10.9.1.1,up,access,1"]
BAGLANTILAR = ["link_id,source_device,target_device,link_type,bandwidth_gbps,fiber_length_m,"
               "primary_or_backup,status,length_basis,srlg",
               "L1,FAK-AS01,VM-CS01,BUILDING_UPLINK,10,150,PRIMARY,up,K9,S1"]


def yaz(klasor: Path, topoloji=TOPOLOJI, cihazlar=CIHAZLAR, baglantilar=BAGLANTILAR) -> Path:
    klasor.mkdir(parents=True, exist_ok=True)
    for ad, satirlar in [("topoloji.csv", topoloji), ("devices.csv", cihazlar), ("links.csv", baglantilar)]:
        (klasor / ad).write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    return klasor


def say(s: Session) -> dict[str, int]:
    return {m.__tablename__: s.scalar(select(func.count()).select_from(m))
            for m in (Kampus, Bina, Cihaz, Baglanti, CihazKatalogu, KabloTuru)}


def test_kucuk_kampus_aktarilir_ve_eslemeler_dolar(oturum, tmp_path):
    o = ice_aktar(oturum, yaz(tmp_path), "ornek")
    assert (o.bina, o.cihaz, o.baglanti) == (2, 2, 1)
    assert say(oturum) == {"kampus": 1, "bina": 2, "cihaz": 2, "baglanti": 1, "cihaz_katalogu": 5, "kablo_turu": 5}
    vm = oturum.scalars(select(Bina.kod).where(Bina.veri_merkezi_mi)).all()
    assert vm == ["VM"]                                           # 'tur' sütunundan türetildi
    l = oturum.scalars(select(Baglanti)).one()
    assert oturum.get(KabloTuru, l.kablo_turu_id).ad == "Tek modlu fiber OS2 10G (binalar arası)"
    assert oturum.scalars(select(Bina.ek).where(Bina.kod == "FAK")).one() is None   # bütün sütunların tabloda yeri var


def test_ikinci_calistirma_reddedilir_ve_hicbir_sey_degismez(oturum, tmp_path):
    k = yaz(tmp_path)
    ice_aktar(oturum, k, "ornek")
    once = say(oturum)
    with pytest.raises(KampusZatenVar):
        ice_aktar(oturum, k, "ornek")
    assert say(oturum) == once


def test_yeniden_bayragi_bastan_yazar_kopya_olusmaz(oturum, tmp_path):
    k = yaz(tmp_path)
    ice_aktar(oturum, k, "ornek")
    once = say(oturum)
    o = ice_aktar(oturum, k, "ornek", yeniden=True)
    assert say(oturum) == once                                    # katalog ve kablo türleri de kopyalanmadı
    assert (o.katalog_eklenen, o.kablo_turu_eklenen) == (0, 0)


@pytest.mark.parametrize("bozuk, mesaj", [
    ({"cihazlar": CIHAZLAR + ["FAK-AS02,Erişim 2,ACCESS,YOK,10.9.1.2,up,access,2"]}, "'YOK' binası yok"),
    ({"cihazlar": CIHAZLAR + ["FAK-AS02,Erişim 2,ACCESS,FAK,10.9.1.999,up,access,2"]}, "satır 4, sütun 'management_ip'"),
    ({"cihazlar": CIHAZLAR + ["FAK-AS02,Erişim 2,ACCESS,FAK,10.9.1.1,up,access,2"]}, "uq_cihaz_kampus_ip"),
    ({"baglantilar": BAGLANTILAR + ["L2,FAK-AS01,HAYALET,BUILDING_UPLINK,10,,BACKUP,up,x,S2"]}, "'HAYALET' cihazı yok"),
])
def test_hatali_csvde_hicbir_sey_yazilmaz(oturum, tmp_path, bozuk, mesaj):
    """Son satırdaki tek bir hata bile bütün aktarımı geri alır: kampüs, bina, tohum dahil."""
    with pytest.raises(AktarimHatasi, match=mesaj):
        ice_aktar(oturum, yaz(tmp_path, **bozuk), "ornek")
    assert set(say(oturum).values()) == {0}


def test_yeniden_ile_hatali_veri_eski_veriyi_silmez(oturum, tmp_path):
    ice_aktar(oturum, yaz(tmp_path / "iyi"), "ornek")
    once = say(oturum)
    bozuk = yaz(tmp_path / "bozuk", cihazlar=CIHAZLAR + ["X-AS01,x,ACCESS,YOK,10.9.9.9,up,access,1"])
    with pytest.raises(AktarimHatasi):
        ice_aktar(oturum, bozuk, "ornek", yeniden=True)
    assert say(oturum) == once                                    # silme de geri alındı


def test_iki_veri_merkezi_turlu_bina_reddedilir(oturum, tmp_path):
    topoloji = TOPOLOJI + ["VM2,İkinci veri merkezi,Veri merkezi,1,10,38.12,39.12,Çekirdek"]
    with pytest.raises(AktarimHatasi, match="tam bir bina olmalı, 2 bulundu"):
        ice_aktar(oturum, yaz(tmp_path, topoloji=topoloji), "ornek")
    assert set(say(oturum).values()) == {0}


def test_bina_turu_yazim_farki_duzeltilir_bilinmeyen_tur_reddedilir(oturum, tmp_path):
    """API ile aynı kural (3 Aralık, /docs bulgu 1): "Veri Merkezi" → "Veri merkezi" (veri merkezi tanınır);
    listede olmayan tür aktarımı durdurur, hiçbir şey yazılmaz."""
    farkli = [TOPOLOJI[0], TOPOLOJI[1].replace(",Veri merkezi,", ",Veri Merkezi,"), TOPOLOJI[2].replace("Fakülte", "FAKULTE")]
    ice_aktar(oturum, yaz(tmp_path / "a", topoloji=farkli), "ornek")
    turler = {b.kod: (b.tur, b.veri_merkezi_mi) for b in oturum.scalars(select(Bina))}
    assert turler == {"VM": ("Veri merkezi", True), "FAK": ("Fakülte", False)}
    bozuk = [TOPOLOJI[0], TOPOLOJI[1], TOPOLOJI[2].replace("Fakülte", "Otopark")]
    with pytest.raises(AktarimHatasi, match=r"satır 3 \(FAK\): bilinmeyen bina türü 'Otopark'"):
        ice_aktar(oturum, yaz(tmp_path / "b", topoloji=bozuk), "ornek-2")


def test_veri_merkezi_isareti_kurala_aykiriysa_reddedilir(oturum, tmp_path):
    """'Veri merkezi' türlü bina ile çekirdeklerin bulunduğu bina farklıysa aktarım durur."""
    cihazlar = [CIHAZLAR[0], "FAK-CS01,Çekirdek 1,CORE,FAK,10.9.0.1,up,core,", CIHAZLAR[2]]
    baglantilar = [BAGLANTILAR[0], "L1,FAK-AS01,FAK-CS01,BUILDING_UPLINK,10,,PRIMARY,up,x,S1"]
    with pytest.raises(AktarimHatasi, match="tutarsız"):
        ice_aktar(oturum, yaz(tmp_path, cihazlar=cihazlar, baglantilar=baglantilar), "ornek")


def test_iki_kampus_ayni_katalogu_paylasir(oturum, tmp_path):
    k = yaz(tmp_path)
    ice_aktar(oturum, k, "a")
    ice_aktar(oturum, k, "b")
    s = say(oturum)
    assert (s["kampus"], s["bina"], s["cihaz_katalogu"], s["kablo_turu"]) == (2, 4, 5, 5)


# --- dışa aktarma (disa_aktar) ---------------------------------------------------------------

def test_disa_aktarilan_veri_iceri_alinanla_ayni(oturum, motor, tmp_path):
    from backend.app.depo.csv_deposu import CsvDeposu
    from backend.app.servisler.aktarim_servisi import disa_aktar
    kisa = [s.replace("38.10,39.10", "38.1,39.1") for s in TOPOLOJI]   # float sınırı: test_sql_deposu.py
    kaynak = yaz(tmp_path / "kaynak", topoloji=kisa)
    ice_aktar(oturum, kaynak, "ornek")
    o = disa_aktar(motor, "ornek", tmp_path / "disa")
    assert o.dosyalar == ["topoloji.csv", "devices.csv", "links.csv"]   # şekil yok → geojson yazılmaz
    a, b = CsvDeposu(kaynak), CsvDeposu(tmp_path / "disa")
    assert (a.binalar(), a.cihazlar(), a.baglantilar()) == (b.binalar(), b.cihazlar(), b.baglantilar())


def test_disa_aktarma_bos_olmayan_klasore_yazmaz(oturum, motor, tmp_path):
    from backend.app.servisler.aktarim_servisi import disa_aktar
    ice_aktar(oturum, yaz(tmp_path / "kaynak"), "ornek")
    hedef = tmp_path / "dolu"
    hedef.mkdir()
    (hedef / "devices.csv").write_text("asıl veri", encoding="utf-8")
    with pytest.raises(FileExistsError):
        disa_aktar(motor, "ornek", hedef)
    assert (hedef / "devices.csv").read_text(encoding="utf-8") == "asıl veri"   # dokunulmadı


def test_disa_aktarma_taslagi_uygulayip_alt_klasore_yalniz_degisen_dosyayi_yazar(oturum, motor, tmp_path):
    from backend.app.depo.csv_deposu import CsvDeposu
    from backend.app.servisler.aktarim_servisi import disa_aktar
    taslak = yaz(tmp_path / "taslak", cihazlar=[CIHAZLAR[0], CIHAZLAR[1], CIHAZLAR[2].removesuffix(",1") + ",2"])
    ice_aktar(oturum, yaz(tmp_path / "ana"), "ornek", taslak_klasoru=taslak, taslak_ad="T")
    o = disa_aktar(motor, "ornek", tmp_path / "disa", taslak_ad="T", taslak_alt_klasor="t")
    assert o.taslak_degisiklik == 1 and "t/devices.csv" in o.dosyalar and "t/links.csv" not in o.dosyalar
    assert CsvDeposu(tmp_path / "disa" / "t", bina_klasoru=tmp_path / "disa").cihazlar() == CsvDeposu(taslak).cihazlar()


def test_disa_aktarma_olmayan_taslakta_hicbir_dosya_yazmaz(oturum, motor, tmp_path):
    from backend.app.servisler.aktarim_servisi import disa_aktar
    ice_aktar(oturum, yaz(tmp_path / "ana"), "ornek")
    with pytest.raises(LookupError):
        disa_aktar(motor, "ornek", tmp_path / "disa", taslak_ad="olmayan")
    assert not (tmp_path / "disa").exists()


# --- hesaplanan bina sütunları: saklanmaz ama denetlenir (H2-K3, ADR-019) ---------------------------

def _ap_sutunlu(fak_ap: str) -> list[str]:
    return [TOPOLOJI[0] + ",ap", TOPOLOJI[1] + ",0", TOPOLOJI[2] + f",{fak_ap}"]


def test_hesaplanan_sutun_hesapla_ayniysa_kabul_saklanmaz(oturum, tmp_path):
    ice_aktar(oturum, yaz(tmp_path, topoloji=_ap_sutunlu("0")), "ornek")    # FAK'ta AP yok → 0 doğru
    assert all(b.ek is None for b in oturum.scalars(select(Bina)))           # 'ap' ek'e yazılmadı


def test_hesaplanan_sutun_tutarsizsa_satir_ve_sutunla_reddedilir(oturum, tmp_path):
    with pytest.raises(AktarimHatasi, match=r"satır 3 \(FAK\), sütun 'ap': CSV '5', hesaplanan '0'"):
        ice_aktar(oturum, yaz(tmp_path, topoloji=_ap_sutunlu("5")), "ornek")
    assert say(oturum)["kampus"] == 0
