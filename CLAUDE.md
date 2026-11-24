# CLAUDE.md — Kampüs Ağı Dijital İkizi

Bu dosya, bu depoda çalışan Claude için proje bağlamıdır. Her oturumda önce bunu oku.

## Kim, ne, ne zaman
- **Öğrenci:** Tuğba Bars (GitHub: tugbars13), Yazılım Mühendisliği, Fırat Üniversitesi.
- **Danışman:** Resul DAŞ. Çok detaycı; görselleştirme ve profesyonellik bekliyor.
- **Proje:** Fırat Üniversitesi kampüs bilgi işlem ağının **sentetik** dijital ikizi (bitirme projesi).
- **Dönem:** 21 Eylül – 31 Aralık 2026. Teslim: **31 Aralık 2026**.
- Ayrıntılı plan: `docs/diagrams/gantt.png` (kaynak: `scripts/gantt_ciz.py`).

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
| `data/` | Sentetik veri: `topoloji.csv` (20 bina), `devices.csv` (733), `links.csv` (763), `vlans.csv`, `p2p_links.csv`, `routers.csv`, `senaryo_b/` |
| `scripts/` | Veri üreticileri ve doğrulayıcı (Python) |
| `backend/` | FastAPI API (ilk sürüm) + testler |
| `frontend/` | React + Vite + Leaflet harita arayüzü (ilk sürüm) |
| `simulator/` | Telemetri simülatörü (henüz boş) |
| `docs/` | Belgeler ve diyagramlar (`docs/diagrams/`) |

Önemli belgeler: `docs/topoloji.md`, `docs/ag_modeli.md`, `docs/dogrulama_raporu.md` (otomatik), `docs/mutasyon_testi.md` (otomatik), `docs/batfish_frr_hazirlik.md`, `docs/mimari.md`, `docs/kaynaklar.md`, `docs/ikinci_denetim_raporu.md`, `docs/kullanim-durumlari.md`.

## Çalıştırma
```bash
# Bir kerelik
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r backend/requirements.txt
cd frontend && npm install && cd ..

# Veri üretimi ve doğrulama (sırası önemli)
python3 scripts/topoloji_uret.py
python3 scripts/ag_modeli_uret.py
python3 scripts/adresleme_uret.py
python3 scripts/topoloji_dogrula.py      # 23 test; çıkış kodu 1 = başarısız test var
python3 scripts/mutasyon_testi.py        # 15 hata enjeksiyonu
python3 scripts/telemetri_uret.py
python3 scripts/topoloji_harita.py
python3 scripts/gantt_ciz.py

# Uygulama (iki ayrı terminal)
uvicorn backend.app.main:app --reload    # http://127.0.0.1:8000/docs
cd frontend && npm run dev               # http://localhost:5173

# Testler
python3 -m pytest backend/tests -q
```

## Ağ modeli özeti
- Üç katman: 2 çekirdek (BIDB-CS01, BIDB-CS02, ikisi de BIDB binasında), 3 dağıtım (MUH-DS01 Batı, TEK-DS01 Orta, REK-DS01 Doğu), 109 erişim switch'i, 2 sunucu switch'i (BIDB-SS01/02), 617 AP.
- Kurallar K1–K9 (`docs/topoloji.md`). 8 bina yedek hatlı (REK, MUH, EGT, IIBF, TEK, KUT, YEM, TIP).
- Bina içi switch'ler katlar arası halka (`ACCESS_RING`, RSTP ile döngü önleme); bu yığınlama (stacking) değildir.
- Fiber uzunlukları ölçüm değil: koordinat mesafesi × 1,3 (K9).
- Senaryo B (CS02 Kütüphane'de) yalnızca karşılaştırma içindir; mevcut tasarım A'dır.

## Mimari (hedef)
React + Three.js arayüz ↔ FastAPI (networkx ile etki analizi) ↔ PostgreSQL/TimescaleDB/PostGIS; telemetri simülatörü → MQTT (Mosquitto) → API. Hepsi Docker Compose ile. Batfish ve FRR planlanan. Bkz. `docs/mimari.md`.

## Mevcut durum (11 Kasım 2026)
- Tamam: kullanım durumları, topoloji, ağ modeli, doğrulama (23/23), mutasyon (15/15), adresleme, iki teknik denetim, bağlam/mimari/iş akışı/Gantt diyagramları.
- **Yeni başladı:** `backend/app/main.py` (API: `/api/binalar`, `/api/cihazlar`, `/api/baglantilar`, `/api/senaryo`; 7 test geçiyor) ve `frontend/` (Leaflet haritası, binalar, omurga hatları, tıklayarak arıza senaryosu). Etki hesabı `scripts/topoloji_dogrula.py` içindeki `Ctx.impact` ile yapılır; böylece arayüz sonucu doğrulama raporuyla aynıdır.
- Docker Tuğba'nın bilgisayarında **henüz kurulu değil**; gerektiğinde adım adım kurdur.

## Sırada (Gantt'a göre)
1. 22 Kasım: ilk görünen sürüm (harita + arıza senaryosu) — büyük ölçüde hazır; cilala.
2. 16–29 Kasım: telemetri simülatörü, MQTT, veritabanı, Docker Compose.
3. 16 Kasım – 13 Aralık: web arayüzü ve 3B görünüm (Three.js).
4. 30 Kasım – 13 Aralık: arıza ve kapasite senaryoları, uyarılar.
5. 7–20 Aralık: Batfish–FRR deneyleri (`docs/batfish_frr_hazirlik.md`).
6. 14–31 Aralık: test, entegrasyon, bitirme raporu ve sunum.

## Açık kararlar (danışmanla)
Senaryo B uygulansın mı; erişim katmanı transit olsun mu; aktif-aktif yapılandırılsın mı; AP düzeyinde yedeklilik kapsam dışı mı. Ayrıntı: `docs/ikinci_denetim_raporu.md` bölüm 10.

## Bekleyen
- K3, K4, K5, K9 için kaynak taraması (Tuğba kendisi bakacak).
