# CLAUDE.md — Kampüs Ağı Dijital İkizi

Bu dosya, bu depoda çalışan Claude için proje bağlamıdır. Her oturumda önce bunu oku.

## Kim, ne, ne zaman
- **Öğrenci:** Tuğba Bars (GitHub: tugbars13), Yazılım Mühendisliği, Fırat Üniversitesi.
- **Danışman:** Resul DAŞ. Çok detaycı; görselleştirme ve profesyonellik bekliyor.
- **Proje:** Herhangi bir üniversite kampüsünün bilgi işlem ağı için kullanılabilen, **sentetik** veriyle çalışan dijital ikiz ve ağ tasarım aracı (bitirme projesi). **Fırat Üniversitesi örnek kampüstür.**
- **Dönem:** 21 Eylül – 31 Aralık 2026. Kod dondurma: **27 Aralık 2026**. Teslim: **31 Aralık 2026**.
- Yol haritası aşağıda ("Yol haritası"). `docs/diagrams/gantt.png` (kaynak: `docs/araclar/gantt_ciz.py`) 24 Kasım'daki kapsam değişikliğinden **önceki** planı gösterir; güncellenmesi gerekir.

## Kapsam (24 Kasım 2026'da değişti)
- **Kapsamda:**
  - Kampüs oluşturma; Fırat örnek kampüs olarak gelir, ikinci bir örnek kampüs eklenecek.
  - Arayüzden bina, cihaz ve kablo (bağlantı) ekleme, düzenleme, silme.
  - **Taslak modu:** değişiklikler önce taslakta yapılır; önce/sonra karşılaştırılır, sonra onaylanır.
  - Otomatik **yedek hat önerisi** ve **maliyet tahmini**.
  - 2B/3B görselleştirme; arıza etki analizi; tasarım uyarıları (SPOF, dolu port, 20:1 aşımı, kural ihlali).
- **Kullanıcı:** tek aktör, **Ağ yöneticisi**. Kullanıcı girişi (kimlik doğrulama) yok.
- **Kapsam dışı (gelecek çalışma):** Batfish–FRR analizi; telemetri, simülatör ve MQTT; uyarı onaylama; geçmişi tekrar oynatma. İlgili dosyalar `arsiv/` klasöründedir.

## İletişim kuralları (çok önemli)
- **Türkçe** konuş. Basit, sade anlat. Tuğba ağ konusunu proje üzerinde öğreniyor.
- Ne yaptığını **ve nedenini** adım adım açıkla; hocaya savunabilecek kadar anlaşılır olsun.
- Uzun ve karmaşık anlatımlardan kaçın; önce kısa cevap, istenirse ayrıntı.
- Büyük bir değişiklikten önce ne yapacağını bir iki cümleyle söyle.

## Değişmez kurallar
1. **Gerçek veri yok.** Fırat Üniversitesi'nin gerçek ağ altyapısına ait hiçbir veri kullanılmaz. Yalnızca fakülte adları ve bina konumları kamuya açık kaynaklardan alınmıştır. Sentetik veriyi asla gerçekmiş gibi sunma; belgelerde ve arayüzde "sentetik" ibaresi korunur.
2. **Kaynak uydurma.** Kaynak, sayfa numarası, URL ya da alıntı uydurulmaz. Kaynağı olmayan değer "tasarım varsayımı" olarak işaretlenir (`docs/kaynaklar.md`).
3. **`Kaynakça/` klasörü GitHub'a asla gönderilmez** (lisanslı makaleler). `git add .` kullanma; dosyaları/klasörleri adıyla ekle. Kişisel belgeler depoya girmez.
4. Mevcut topolojiyi (bina kodları, 733 cihaz, 763 bağlantı) gerekçesiz değiştirme. Değişirse doğrulamayı yeniden çalıştır.
5. Başarısız testi gizleme; olduğu gibi raporla.
6. Commit ve push'u Tuğba kendisi yapar; sen komutu ver ve ne gönderildiğini açıkla (o istemedikçe kendin push etme).

## Klasör yapısı
| Yer | İçerik |
|---|---|
| `data/` | Fırat örnek kampüsünün sentetik verisi: `topoloji.csv` (20 bina), `devices.csv` (733), `links.csv` (763), `bina_sekilleri.geojson` (3B taban şekilleri), `senaryo_b/` |
| `scripts/` | Veri üreticileri, doğrulayıcı (`topoloji_dogrula.py`), mutasyon testi, bina şekli betikleri, bina çakışma testi (`.mjs`) |
| `backend/` | FastAPI API + testler |
| `frontend/` | React + Vite arayüzü: 3B sahne (Three.js / react-three-fiber) ve 2B harita (Leaflet) |
| `docs/` | Belgeler ve diyagramlar (`docs/diagrams/`) |
| `docs/araclar/` | Belge görsellerini çizen yardımcı betikler: `gantt_ciz.py`, `use_case_ciz.py` (uygulamanın parçası değil) |
| `arsiv/` | Kapsam dışı kalan dosyalar (adresleme/Batfish–FRR, telemetri, eski harita betiği, `simulator/`). **Silinmedi**, gelecek çalışma için saklanıyor; `.gitignore`'da değil. Arşivdeki betikler yolları eskiye göre yazıldığı için oradan çalışmaz. |

Önemli belgeler: `docs/topoloji.md`, `docs/ag_modeli.md`, `docs/dogrulama_raporu.md` (otomatik), `docs/mutasyon_testi.md` (otomatik), `docs/mimari.md`, `docs/kaynaklar.md`, `docs/kullanim-durumlari.md`, `docs/ikinci_denetim_raporu.md` (kapsam değişikliğinden önceki rapor). Proje özeti: `PROJECT_SUMMARY.md`.

## Çalıştırma
```bash
# Bir kerelik
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r backend/requirements.txt
cd frontend && npm install && cd ..

# Veri üretimi ve doğrulama (sırası önemli)
python3 scripts/topoloji_uret.py
python3 scripts/ag_modeli_uret.py
python3 scripts/topoloji_dogrula.py      # 22 test; çıkış kodu 1 = başarısız test var
python3 scripts/mutasyon_testi.py        # 13 hata enjeksiyonu
python3 scripts/bina_sekilleri_birlestir.py   # 3B bina şekilleri (önce bina_sekilleri_uret.py: OSM önbelleği)
node scripts/bina_cakisma_testi.mjs           # 3B'de binalar arası en az 8 m

# Belge görselleri (isteğe bağlı)
python3 docs/araclar/gantt_ciz.py
python3 docs/araclar/use_case_ciz.py

# Uygulama (iki ayrı terminal)
uvicorn backend.app.main:app --reload    # http://127.0.0.1:8000/docs
cd frontend && npm run dev               # http://localhost:5173

# Testler
python3 -m pytest backend/tests -q
```

## Ağ modeli özeti (Fırat örnek kampüsü)
- Üç katman: 2 çekirdek (BIDB-CS01, BIDB-CS02, ikisi de BIDB binasında), 3 dağıtım (MUH-DS01 Batı, TEK-DS01 Orta, REK-DS01 Doğu), 109 erişim switch'i, 2 sunucu switch'i (BIDB-SS01/02), 617 AP.
- Kurallar K1–K9 (`docs/topoloji.md`). 8 bina yedek hatlı (REK, MUH, EGT, IIBF, TEK, KUT, YEM, TIP).
- Bina içi switch'ler katlar arası halka (`ACCESS_RING`, RSTP ile döngü önleme); bu yığınlama (stacking) değildir.
- Fiber uzunlukları ölçüm değil: koordinat mesafesi × 1,3 (K9).
- Senaryo B (CS02 Kütüphane'de) yalnızca karşılaştırma içindir; mevcut tasarım A'dır.
- Doğrulayıcıdaki bazı beklenen değerler (733 cihaz, 108 halka bağlantısı, 13.517 m fiber) Fırat'a özgüdür; çoklu kampüs desteğinde kampüse göre hesaplanır hâle getirilmeleri gerekir.

## Mimari (hedef)
React + Three.js arayüz ↔ FastAPI (networkx ile etki analizi, yedek hat önerisi, maliyet tahmini) ↔ PostgreSQL (kampüsler, binalar, cihazlar, bağlantılar, taslaklar). PostgreSQL Docker ile çalışır. Bkz. `docs/mimari.md`.

## Mevcut durum (24 Kasım 2026)
- **Arayüz:** 3B sahne (varsayılan; bina şekilleri, çatı/pencere, gece/gündüz, bölgelere kamera uçuşu, çakışmasız büyütme) ve 2B Leaflet haritası. Binaya tıklayınca bilgi ve cihaz listesi; cihazı arızalı yapma, hattı koparma, 3 hazır senaryo, özet kartları.
- **API** (`backend/app/main.py`): `/api/saglik`, `/api/ozet`, `/api/binalar`, `/api/cihazlar`, `/api/baglantilar`, `/api/bina-sekilleri`, `POST /api/senaryo`. Veri hâlâ CSV/GeoJSON dosyalarından okunur; veritabanı yok, ekleme/düzenleme yok.
- Etki hesabı `scripts/topoloji_dogrula.py` içindeki `Ctx.impact` ile yapılır; böylece arayüz sonucu doğrulama raporuyla aynıdır.
- **Testler:** doğrulama 22/22 (T22 adresleme testi kaldırıldı, numara boş), mutasyon 13/13, API 7/7, bina çakışma testi geçiyor.
- **Son commit'ler:** `fcea05f` ilk görünen sürüm (backend, 2B/3B arayüz, bina şekilleri); `b4f4721` kapsam dışı dosyalar `arsiv/`'e taşındı, T22 ve M13–M14 kaldırıldı.
- Docker Tuğba'nın bilgisayarında **henüz kurulu değil**; gerektiğinde adım adım kurdur.

## Yol haritası
| Hafta | Tarih | İş |
|---|---|---|
| H1 | 26 Kasım – 2 Aralık | Veritabanı: PostgreSQL + Docker; Fırat verisinin içe aktarılması |
| H2 | 3 – 9 Aralık | CRUD API: kampüs, bina, cihaz, bağlantı ekleme/düzenleme/silme |
| H3 | 10 – 16 Aralık | Düzenleme arayüzü |
| H4 | 17 – 23 Aralık | Taslak modu (önce/sonra karşılaştırma), yedek hat önerisi, maliyet tahmini, ikinci örnek kampüs |
| H5 | 24 – 31 Aralık | Test, bitirme raporu ve sunum. **27 Aralık kod dondurma**, **31 Aralık teslim** |

## Açık kararlar (danışmanla)
Senaryo B uygulansın mı; erişim katmanı transit olsun mu (Batfish–FRR kapsam dışı kaldığı için yalnızca bağlılık analizi açısından); aktif-aktif yapılandırılsın mı; AP düzeyinde yedeklilik kapsam dışı mı. Ayrıntı: `docs/ikinci_denetim_raporu.md` bölüm 10.

## Bekleyen
- K3, K4, K5, K9 için kaynak taraması (Tuğba kendisi bakacak).
- Maliyet tahmini için birim fiyatlar: kaynağı yoksa "tasarım varsayımı" olarak işaretlenecek.
