"""Kayıpsızlık kanıtları (plan bölüm 4.2): Fırat verisi veritabanına girip geri çıktığında hiçbir şey kaybolmaz.

Akış (modül başında bir kez): data/ → ice_aktar (test veritabanı) → disa_aktar (geçici klasör).
- Kanıt 1: dışa aktarılan CSV'ler asıllarıyla BAYT BAYT aynı; GeoJSON içerik olarak aynı
           (JSONB anahtar sırasını saklamadığı için bayt eşitliği beklenmez).
- Kanıt 2: doğrulayıcı (DT_ROOT=geçici) 22/22 verir; ürettiği JSON ve rapor asıllarıyla bayt bayt aynı.
- Kanıt 3: mutasyon_testi.py --veri <geçici>/data → 13/13 (yaklaşık 15 saniye sürer).
- Kanıt 4: Senaryo B taslağı (7 değişiklik) uygulanınca data/senaryo_b/ ile bayt bayt aynı.
- İki depo: CsvDeposu(data) ve SqlDeposu('firat') aynı satırları ve aynı ağ modelini verir.

Neden REG (tests/firat/)? Karşılaştırılan "asıl" dosyalar Fırat örnek verisidir. Genel
davranış (boş olmayan klasör reddi, taslak klasörü) tests/servisler/ ve tests/depo/'dadır.
Docker kapalıysa hepsi atlanır.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import networkx as nx
import pytest

from backend.app.alan.graf import Ctx, graph
from backend.app.alan.senaryolar import scenarios, spof
from backend.app.depo.csv_deposu import CsvDeposu
from backend.app.depo.sql_deposu import SqlDeposu
from backend.app.servisler.aktarim_servisi import disa_aktar
from backend.tests.firat.conftest import TASLAK_AD

KOK = Path(__file__).resolve().parents[3]
VERI = KOK / "data"
CSV_DOSYALARI = ["topoloji.csv", "devices.csv", "links.csv", "senaryo_b/devices.csv", "senaryo_b/links.csv"]


@pytest.fixture(scope="module")
def disa_kok(firat_veritabaninda, tmp_path_factory) -> Path:
    """Fırat'ı (conftest: firat_veritabaninda) geri dışa aktarır; doğrulayıcının beklediği kök
    klasörü (<kök>/data, <kök>/docs) döndürür."""
    kok = tmp_path_factory.mktemp("firat_disa")
    disa_aktar(firat_veritabaninda, "firat", kok / "data", taslak_ad=TASLAK_AD)
    (kok / "docs").mkdir()
    return kok


# --- Kanıt 1 ve 4 -----------------------------------------------------------------------------

@pytest.mark.parametrize("dosya", CSV_DOSYALARI)
def test_kanit1_ve_4_disa_aktarilan_csv_asliyla_bayt_bayt_ayni(disa_kok, dosya):
    # senaryo_b/* = Kanıt 4: taslak (7 değişiklik) farki_uygula ile uygulanıp yazıldı
    assert (disa_kok / "data" / dosya).read_bytes() == (VERI / dosya).read_bytes()


def test_kanit1_bina_sekilleri_icerik_olarak_ayni(disa_kok):
    disa = json.loads((disa_kok / "data" / "bina_sekilleri.geojson").read_text(encoding="utf-8"))
    asil = json.loads((VERI / "bina_sekilleri.geojson").read_text(encoding="utf-8"))
    assert disa == asil


# --- Kanıt 2 ---------------------------------------------------------------------------------

def test_kanit2_dogrulayici_22_22_ve_ciktilar_ayni(disa_kok):
    p = subprocess.run([sys.executable, str(KOK / "scripts" / "topoloji_dogrula.py")],
                       env=dict(os.environ, DT_ROOT=str(disa_kok)), capture_output=True, text=True, cwd=KOK)
    assert p.returncode == 0, p.stdout[-500:] + p.stderr[-500:]
    sonuc = json.loads((disa_kok / "data" / "dogrulama_sonuclari.json").read_text(encoding="utf-8"))
    assert len(sonuc["testler"]) == 22 and all(t["sonuc"] == "BAŞARILI" for t in sonuc["testler"])
    assert (disa_kok / "data" / "dogrulama_sonuclari.json").read_bytes() == (VERI / "dogrulama_sonuclari.json").read_bytes()
    assert (disa_kok / "docs" / "dogrulama_raporu.md").read_bytes() == (KOK / "docs" / "dogrulama_raporu.md").read_bytes()


# --- Kanıt 3 ---------------------------------------------------------------------------------

def test_kanit3_mutasyon_testi_disa_aktarilan_veriyle_13_13(disa_kok):
    p = subprocess.run([sys.executable, str(KOK / "scripts" / "mutasyon_testi.py"), "--veri", str(disa_kok / "data")],
                       capture_output=True, text=True, cwd=KOK)
    assert p.returncode == 0, p.stdout[-800:] + p.stderr[-500:]
    assert "mutasyon: 13/13 yakalandı" in p.stdout


# --- İki depo aynı modeli verir ------------------------------------------------------------------

def test_iki_depo_ayni_satirlari_ve_ayni_ag_modelini_verir(disa_kok, motor):
    csv_d, sql_d = CsvDeposu(VERI), SqlDeposu(motor, "firat")
    satirlar = {"binalar": sql_d.binalar(), "cihazlar": sql_d.cihazlar(), "baglantilar": sql_d.baglantilar()}
    assert satirlar["binalar"] == csv_d.binalar()
    assert satirlar["cihazlar"] == csv_d.cihazlar()
    assert satirlar["baglantilar"] == csv_d.baglantilar()

    a = Ctx(csv_d.binalar(), csv_d.cihazlar(), csv_d.baglantilar())
    b = Ctx(satirlar["binalar"], satirlar["cihazlar"], satirlar["baglantilar"])
    ga, gb = graph(a.devices, a.links), graph(b.devices, b.links)
    assert nx.utils.graphs_equal(ga, gb)                         # aynı düğümler, kenarlar ve öznitelikler
    assert (a.veri_merkezi, a.cores, a.sunucu_switchleri, a.dagitimlar) == \
           (b.veri_merkezi, b.cores, b.sunucu_switchleri, b.dagitimlar)
    assert scenarios(a) == scenarios(b)                          # arıza senaryoları
    assert spof(a) == spof(b)                                    # tek hata noktaları
