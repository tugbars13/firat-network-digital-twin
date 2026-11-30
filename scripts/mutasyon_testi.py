"""Hata enjeksiyonu (mutasyon) testi: doğrulayıcı gerçekten hata yakalıyor mu?

Her mutasyon, verinin geçici bir kopyasına tek bir bilinçli hata ekler ve
topoloji_dogrula.py'yi bu kopya üzerinde çalıştırır. Beklenen: doğrulayıcının
çıkış kodu 1 olması ve hatayı hedefleyen testin BAŞARISIZ olması.
Asıl veri (data/) hiçbir zaman değiştirilmez.

Çalıştırma: python3 scripts/mutasyon_testi.py
Çıktı    : docs/mutasyon_testi.md

Başka bir veri klasörüyle (3 Aralık, kayıpsızlık Kanıt 3):
    python3 scripts/mutasyon_testi.py --veri /tmp/firat_disa/data
Klasör data/ biçiminde olmalıdır (topoloji.csv, devices.csv, links.csv, senaryo_b/).
Mutasyonlar bu klasörün kopyasına uygulanır. Neden? Veritabanından dışa aktarılan veri de
asıl veri gibi her hatayı yakalatıyorsa, dışa aktarmada doğrulayıcıyı "kör" eden bir kayıp
(ör. boşalan SRLG ya da uzunluk sütunu) yoktur. --veri verilince docs/mutasyon_testi.md'ye
YAZILMAZ (asıl rapor asıl veriyi anlatır); sonuç yalnız ekrana ve çıkış koduna yansır.
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERI = ROOT / "data"          # --veri ile değişir; mutasyonların uygulandığı verinin kaynağı
VALIDATOR = ROOT / "scripts" / "topoloji_dogrula.py"
# M12'nin bozduğu satır (aktif-aktif bölüşümde öğrenci payı). 29 Kasım'dan beri backend/app/alan/kapasite.py içinde;
# doğrulayıcının T21'i aynı bölüşümü bağımsız olarak yeniden hesapladığı için bozulma yakalanır.
M12_HEDEF = "s1 = math.ceil(cihaz * STUDENT_SHARE) * MBPS_PER_WIRELESS_DEVICE / 1000"


def rw(path, fn):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    fields = list(rows[0].keys())
    rows = fn(rows)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def setf(match, **kv):
    def fn(rows):
        for r in rows:
            if match(r):
                r.update(kv)
        return rows
    return fn


def drop(match):
    return lambda rows: [r for r in rows if not match(r)]


# (ad, beklenen başarısız test(ler), uygulanacak değişiklikler: [(dosya, fonksiyon)])
MUTATIONS = [
    ("Yinelenen cihaz kimliği", ["T1"],
     [("data/devices.csv", lambda rows: rows + [dict(rows[-1])])]),
    ("Var olmayan cihaza bağlantı", ["T3"],
     [("data/links.csv", setf(lambda r: r["link_id"] == "L0118", target_device="YOK-DS99"))]),
    ("Yinelenen yönetim IP adresi", ["T8"],
     [("data/devices.csv", setf(lambda r: r["device_id"] == "MUH-AS02", management_ip="10.1.3.1"))]),
    ("K9 dışı fiber uzunluğu (1663 → 1500)", ["T14"],
     [("data/links.csv", setf(lambda r: r["link_id"] == "L0002", fiber_length_m="1500"))]),
    ("Yedek hat birincil ile aynı dağıtıma bağlandı (MUH-AS02 → MUH-DS01)", ["T18"],
     [("data/links.csv", setf(lambda r: r["link_id"] == "L0048", target_device="MUH-DS01"))]),
    ("Sunucu switch'i ACCESS olarak etiketlendi", ["T16"],
     [("data/devices.csv", setf(lambda r: r["device_id"] == "BIDB-SS02", device_type="ACCESS", role="access"))]),
    ("Halka bağlantısı STACK olarak geri yazıldı", ["T17"],
     [("data/links.csv", setf(lambda r: r["link_id"] == next_ring_id(), link_type="STACK"))]),
    ("Halkada bir bağlantı silindi (döngü kırıldı)", ["T17"],
     [("data/links.csv", drop(lambda r: r["link_id"] == next_ring_id()))]),
    ("Yedek hatlı binanın yedek hattı kaldırıldı (KUT)", ["T18"],
     [("data/links.csv", drop(lambda r: r["link_id"] == "L0495"))]),
    ("Dağıtım–çekirdek hattından SRLG bilgisi silindi", ["T19"],
     [("data/links.csv", setf(lambda r: r["link_id"] == "L0004", srlg=""))]),
    ("Bina yedek hattının uzunluğu boşaltıldı", ["T20"],
     [("data/links.csv", setf(lambda r: r["link_id"] == "L0024", fiber_length_m=""))]),
    ("Aktif-aktif bölüşümü bozuldu (öğrenci payı yerine tüm yük hat 1'e)", ["T21"],
     [("backend/app/alan/kapasite.py", None)]),
    # Eski M13–M14 (VLAN alt ağ çakışması, VRRP VIP çakışması; hedef T22) kaldırıldı: adresleme modeli kapsam dışı.
    ("Senaryo B'de fazladan cihaz", ["T23"],
     [("data/senaryo_b/devices.csv", lambda rows: rows + [dict(rows[-1], device_id="FAZLA-AP")])]),
]


def next_ring_id():
    for r in csv.DictReader(open(VERI / "links.csv", encoding="utf-8")):
        if r["link_type"] == "ACCESS_RING":
            return r["link_id"]


def kopya_hazirla(tmp):
    """Doğrulayıcının çalışacağı geçici kopyayı kurar: veri, betikler ve backend paketi.

    Neden backend de kopyalanır? Doğrulayıcı hesapları backend/app/alan'dan alır ve
    depo kökünü kendi konumundan bulur. Kopyada backend olmazsa ya import hatası
    alınır ya da (daha kötüsü) gerçek kod kullanılır ve kod mutasyonu (M12) etkisiz kalır.
    """
    ign = shutil.ignore_patterns("__pycache__")
    shutil.copytree(VERI, tmp / "data")
    shutil.copytree(ROOT / "scripts", tmp / "scripts", ignore=ign)
    (tmp / "backend").mkdir()
    shutil.copy(ROOT / "backend" / "__init__.py", tmp / "backend" / "__init__.py")
    shutil.copytree(ROOT / "backend" / "app", tmp / "backend" / "app", ignore=ign)
    (tmp / "docs").mkdir()


def run(tmp):
    env = dict(os.environ, DT_ROOT=str(tmp))
    p = subprocess.run([sys.executable, str(tmp / "scripts" / "topoloji_dogrula.py")], env=env, capture_output=True, text=True)
    failed = []
    js = tmp / "data" / "dogrulama_sonuclari.json"
    if js.exists() and p.returncode in (0, 1):
        try:
            failed = [t["test"].split()[0] for t in json.load(open(js, encoding="utf-8"))["testler"] if t["sonuc"] != "BAŞARILI"]
        except Exception:
            pass
    return p.returncode, failed, p.stderr.strip().splitlines()[-1:] if p.returncode not in (0, 1) else []


def main():
    global VERI
    ap = argparse.ArgumentParser(description="Hata enjeksiyonu (mutasyon) testi")
    ap.add_argument("--veri", type=Path, help="data/ yerine kullanılacak veri klasörü (rapor dosyası yazılmaz)")
    a = ap.parse_args()
    if a.veri is not None:
        VERI = a.veri.resolve()
        if not (VERI / "links.csv").exists():
            sys.exit(f"{VERI}: links.csv yok; data/ biçiminde bir klasör verin")
    rows = []
    for name, expected, changes in MUTATIONS:
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            kopya_hazirla(tmp)
            for path, fn in changes:
                if fn is None:   # kod mutasyonu
                    p = tmp / path
                    s = p.read_text(encoding="utf-8")
                    if M12_HEDEF not in s:   # hedef satır taşınır ya da değişirse mutasyon sessizce boşa gitmesin
                        sys.exit(f"M12 hedef satırı {path} içinde bulunamadı; mutasyon_testi.py güncellenmeli")
                    s = s.replace(M12_HEDEF, "s1 = tot", 1)
                    p.write_text(s, encoding="utf-8")
                else:
                    rw(tmp / path, fn)
            code, failed, err = run(tmp)
            caught = code == 1 and all(e in failed for e in expected)
            rows.append(dict(mutasyon=name, beklenen=expected, cikis_kodu=code, basarisiz=failed, yakalandi=caught, hata=err))
    # Kontrol: değiştirilmemiş kopya temiz geçmeli
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        kopya_hazirla(tmp)
        code, failed, err = run(tmp)
        control = dict(cikis_kodu=code, basarisiz=failed)

    ok = sum(r["yakalandi"] for r in rows)
    o = ["# Mutasyon (hata enjeksiyonu) testi\n",
         "> `scripts/mutasyon_testi.py` tarafından otomatik üretilir. Her satırda verinin geçici bir kopyasına tek bir bilinçli hata eklenir; "
         "asıl veri değiştirilmez. Doğrulayıcı hatayı yakalarsa çıkış kodu 1 olur ve hedef test BAŞARISIZ görünür.\n",
         f"**Kontrol çalıştırması (hatasız kopya):** çıkış kodu {control['cikis_kodu']}, başarısız test: {', '.join(control['basarisiz']) or 'yok'}.\n",
         f"**Sonuç:** {ok}/{len(rows)} mutasyon yakalandı.\n",
         "| # | Eklenen hata | Hedef test | Çıkış kodu | Başarısız olan testler | Yakalandı mı |", "|---|---|---|---:|---|---|"]
    for i, r in enumerate(rows, 1):
        o.append(f"| M{i} | {r['mutasyon']} | {', '.join(r['beklenen'])} | {r['cikis_kodu']} | {', '.join(r['basarisiz']) or '—'} "
                 f"| {'✅ evet' if r['yakalandi'] else '❌ HAYIR'}{(' – ' + r['hata'][0]) if r['hata'] else ''} |")
    o.append("\nBir mutasyon birden fazla testi düşürebilir; bu beklenen bir durumdur (ör. bir halka bağlantısı silinince "
             "bağlantı sayısı da değişir). Önemli olan hedef testin hatayı yakalamasıdır.")
    if a.veri is None:
        (ROOT / "docs" / "mutasyon_testi.md").write_text("\n".join(o) + "\n", encoding="utf-8")
        rapor = "docs/mutasyon_testi.md"
    else:
        rapor = f"yazılmadı (--veri {VERI})"
    print(f"Kontrol: çıkış {control['cikis_kodu']}; mutasyon: {ok}/{len(rows)} yakalandı; rapor: {rapor}")
    for r in rows:
        print(("  ok   " if r["yakalandi"] else "  KAÇTI ") + r["mutasyon"], r["cikis_kodu"], r["basarisiz"], r["hata"])
    sys.exit(0 if ok == len(rows) and control["cikis_kodu"] == 0 else 1)


if __name__ == "__main__":
    main()
