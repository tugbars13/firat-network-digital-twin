# CLAUDE.md — Kampüs Ağı Dijital İkizi

Bu dosya, bu depoda çalışan Claude için proje bağlamıdır. Her oturumda önce bunu oku.

## Kim, ne, ne zaman

- **Öğrenci:** Tuğba Bars (GitHub: tugbars13), Yazılım Mühendisliği, Fırat Üniversitesi.
- **Danışman:** Resul DAŞ. Çok detaycı; görselleştirme ve profesyonellik bekliyor.
- **Proje:** Herhangi bir üniversite kampüsünün bilgi işlem ağı için kullanılabilen, **sentetik** veriyle çalışan, **Cisco Packet Tracer benzeri** modüler bir ağ tasarım aracı ve dijital ikiz (bitirme projesi). **Fırat Üniversitesi örnek kampüstür.**
- **Dönem:** 21 Eylül – 31 Aralık 2026. Kod dondurma: **27 Aralık 2026**. Teslim: **31 Aralık 2026**.
- Yol haritası aşağıda ("Yol haritası"). `docs/diagrams/gantt.png` (kaynak: `docs/araclar/gantt_ciz.py`) 24 Kasım'daki kapsam değişikliğinden **önceki** planı gösterir; güncellenmesi gerekir

## Kapsam (24 Kasım 2026'da değişti, 29 Kasım'da genişletildi)

- **Kapsamda:**
  - Kampüs oluşturma: boş başlangıç ya da CSV içe aktarma. Fırat örnek kampüs olarak gelir; ikinci, kurgusal bir örnek kampüs eklenecek.
  - **Üç görünüm, tek veri:**
    - **Mantıksal topoloji ekranı (Packet Tracer benzeri, React Flow):** asıl düzenleme burada. Cihaz kataloğundan sürükle-bırak ile cihaz eklenir; iki cihaz arasına kablo çekilir (kablo türü seçilir, boş port kontrolü yapılır). Cihazlar bina bina gruplanır.
    - **2B harita (Leaflet):** fiziksel görünüm. Bina ekleme ve arıza durumunu gösterme.
    - **3B görünüm (Three.js):** görüntüleme; binaya tıklayınca açılan yan panelden form ile basit cihaz ekleme. Kablo çekme 3B'de yok.
    - Birinde yapılan değişiklik diğerlerinde görünür.
  - **Modüler cihaz kataloğu:** switch/AP modelleri (port sayısı, hız, fiyat) ve kablo türleri koda dokunmadan eklenir.
  - **Taslak modu:** değişiklikler önce taslakta yapılır; önce/sonra karşılaştırılır (SPOF, yedeksiz bina, 20:1 aşımı, maliyet), sonra onaylanır.
  - Arıza etki analizi; tasarım uyarıları (SPOF, dolu port, 20:1 aşımı, kural ihlali); otomatik **yedek hat önerisi**; **maliyet tahmini** (TL, "Kasım 2026 tasarım varsayımı").
- **Packet Tracer'dan farkı:** CLI (cihaza komut yazma) ve paket simülasyonu YOK. Odağımız gerçek kampüs haritası, fiziksel mesafe, arıza etki analizi, maliyet ve taslak karşılaştırması.
- **Kullanıcı:** tek aktör, **Ağ yöneticisi**. Kullanıcı girişi (kimlik doğrulama) yok.
- **Kapsam dışı (gelecek çalışma):** Batfish–FRR analizi; telemetri, simülatör ve MQTT; uyarı onaylama; geçmişi tekrar oynatma. İlgili dosyalar `arsiv/` klasöründedir.

## İletişim kuralları (çok önemli)

- **Türkçe** konuş. Basit, sade anlat. Tuğba ağ konusunu proje üzerinde öğreniyor.
- Ne yaptığını **ve nedenini** adım adım açıkla; hocaya savunabilecek kadar anlaşılır olsun.
- Uzun ve karmaşık anlatımlardan kaçın; önce kısa cevap, istenirse ayrıntı.
- Büyük bir değişiklikten önce ne yapacağını bir iki cümleyle söyle ve onay bekle.

### Kod açıklama kuralı (DEĞİŞMEZ)

Tuğba bu projeyi öğrenerek yapıyor ve jüriye sunacak. Her oturumun sonunda yazdığın ya da değiştirdiğin önemli her fonksiyon, sınıf, modül ve endpoint için kısa bir **"KOD AÇIKLAMASI"** ver:

- Görevi ve hangi katmanda olduğu
- Girdi/çıktı ve örnek bir çağrı
- Nasıl çalıştığı (sade dille, adım adım)
- Seçenekler ve seçim: başka hangi yollarla yazılabilirdi, neden bu yolu seçtin, bedeli ne
- Uyduğu ilke/desen ve (varsa) ağ mühendisliğindeki karşılığı
- Onu doğrulayan test

Kritik olmayan küçük yardımcılar için tek satır yeter. Koddaki docstring'ler Türkçe ve "neden" sorusunu da cevaplayacak şekilde yazılır (sadece "ne" değil).

## Değişmez kurallar

1. **Gerçek veri yok.** Fırat Üniversitesi'nin gerçek ağ altyapısına ait hiçbir veri kullanılmaz. Yalnızca fakülte adları ve bina konumları kamuya açık kaynaklardan alınmıştır. Sentetik veriyi asla gerçekmiş gibi sunma; belgelerde ve arayüzde "sentetik" ibaresi korunur. İkinci örnek kampüs kurgusaldır.
2. **Kaynak uydurma.** Kaynak, sayfa numarası, URL ya da alıntı uydurulmaz. Kaynağı olmayan değer "tasarım varsayımı" olarak işaretlenir (`docs/kaynaklar.md`).
3. **`Kaynakça/` klasörü GitHub'a asla gönderilmez** (lisanslı makaleler). `git add .` kullanma; dosyaları/klasörleri adıyla ekle. Kişisel belgeler depoya girmez.
4. Mevcut topolojiyi (bina kodları, 733 cihaz, 763 bağlantı) gerekçesiz değiştirme. Değişirse doğrulamayı yeniden çalıştır.
5. Başarısız testi gizleme; olduğu gibi raporla.
6. Commit ve push'u Tuğba onaylar; sen komutu ver ve ne gönderildiğini açıkla (o istemedikçe kendin push etme).
7. Push edilmiş geçmiş yeniden yazılmaz (force push yok); eksik giden bir şey ikinci, düzeltici bir commit ile tamamlanır.
8. Commit/push komutlarında her adım ancak bir önceki başarılıysa çalışır (`&&`); göndermeden önce eklenen dosya listesi kontrol edilir.
9. Taşınmış ya da silinmiş dosyaların eski yolları `git add` komutuna yazılmaz.

## Backend mimarisi (DEĞİŞMEZ)

- **Katmanlı mimari:** `backend/app/{api, servisler, alan, depo, altyapi}`, `main.py`.
  - `api/`: router + pydantic şemalar (DTO). İş kuralı içermez.
  - `servisler/`: iş akışları (ekle → doğrula → kaydet → uyarı üret).
  - `alan/`: ağ modeli, etki analizi, doğrulama kuralları, `KampusAyarlari`. Saf Python; FastAPI ya da veritabanı import etmez.
    - `depo/`: Repository uygulamaları: `CsvDeposu` + `SqlDeposu`; satır ⇄ kayıt eşlemesi `aktarim_eslemesi.py`; tablolar `sql_modelleri.py`. Arayüzün (Protocol) kendisi `alan/depo_arayuzu.py`'dedir.
  - `altyapi/`: veritabanı bağlantısı, yapılandırma (`.env`).
  - `main.py`: uygulamayı kurar, parçaları birbirine bağlar.
- **Bağımlılık kuralı:** `api → servisler → alan`. Depo arayüzü alan/servis tarafında tanımlanır; `alan` hiçbir katmana bağlı değildir.
- **Desenler (gerçek ihtiyaç oldukça):** Repository (CSV/SQL), Strategy (doğrulama kuralları, yedek hat algoritması), Command (taslak değişiklikleri), Dependency Injection (FastAPI `Depends`), DTO.
- SOLID, tip ipuçları, anlamlı ve tutarlı Türkçe alan terimleri, her katmanda birim testi.
- **YAGNI:** gerçek ihtiyaç yoksa desen ya da soyutlama ekleme.
- Mimari kararlar `docs/mimari_kararlar.md`'de kısa ADR olarak tutulur (Bağlam, Seçenekler, Karar, Gerekçe, Bedeli).
- Davranışı etkileyebilecek her işten önce ve sonra: doğrulayıcı (22/22), mutasyon (13/13), pytest. Refactor'da "önce taşı, sonra değiştir" ve rapor karşılaştırması (golden master).

## Klasör yapısı

| Yer             | İçerik                                                                                                                                                                                                                                         |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `data/`         | Fırat örnek kampüsünün sentetik verisi: `topoloji.csv` (20 bina), `devices.csv` (733), `links.csv` (763), `bina_sekilleri.geojson` (3B taban şekilleri), `senaryo_b/`                                                                          |
| `scripts/`      | Veri üreticileri, doğrulayıcı (`topoloji_dogrula.py`), mutasyon testi, bina şekli betikleri, bina çakışma testi (`.mjs`)                                                                                                                       |
| `backend/`      | FastAPI API + testler (katmanlı yapıya geçiliyor, bkz. "Backend mimarisi")                                                                                                                                                                     |
| `frontend/`     | React + Vite arayüzü: 3B sahne (Three.js / react-three-fiber), 2B harita (Leaflet); mantıksal topoloji ekranı (React Flow) eklenecek                                                                                                           |
| `docs/`         | Belgeler ve diyagramlar (`docs/diagrams/`)                                                                                                                                                                                                     |
| `docs/araclar/` | Belge görsellerini çizen yardımcı betikler: `gantt_ciz.py`, `use_case_ciz.py` (uygulamanın parçası değil)                                                                                                                                      |
| `arsiv/`        | Kapsam dışı kalan dosyalar (adresleme/Batfish–FRR, telemetri, eski harita betiği, `simulator/`). **Silinmedi**, gelecek çalışma için saklanıyor; `.gitignore`'da değil. Arşivdeki betikler yolları eskiye göre yazıldığı için oradan çalışmaz. |

Önemli belgeler: `docs/genellestirme_plani.md` (uygulama planı ve 10 karar), `docs/mimari_kararlar.md` (ADR'ler), `docs/topoloji.md`, `docs/ag_modeli.md`, `docs/dogrulama_raporu.md` (otomatik), `docs/mutasyon_testi.md` (otomatik), `docs/mimari.md`, `docs/kaynaklar.md`, `docs/kullanim-durumlari.md`, `docs/ikinci_denetim_raporu.md` (kapsam değişikliğinden önceki rapor). Proje özeti: `PROJECT_SUMMARY.md`.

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

# Veritabanı (Docker Desktop açık olmalı; docker bulunamazsa: export PATH="$HOME/.docker/bin:$PATH")
cp .env.example .env                     # bir kerelik; şifreyi değiştir. .env depoya girmez
docker compose up -d                     # PostgreSQL 18.4; 5432 doluysa .env'de POSTGRES_PORT
alembic upgrade head                     # tabloları kurar; geri almak: alembic downgrade base
python -m backend.app.servisler.aktarim_servisi ice --kampus firat --ad "Fırat Üniversitesi (örnek kampüs, sentetik veri)" --klasor data --taslak-klasoru data/senaryo_b --taslak-ad "Senaryo B: CS02 Kütüphane'de (karşılaştırma)"
                                         # Fırat'ı içe aktarır (tek işlem); varsa reddeder, değiştirmek için sona --yeniden
python -m backend.app.servisler.aktarim_servisi disa --kampus firat --klasor /tmp/firat_disa/data --taslak "Senaryo B: CS02 Kütüphane'de (karşılaştırma)"
                                         # veritabanı → CSV/GeoJSON (boş klasöre); Senaryo B taslağı senaryo_b/'ye uygulanır
python3 scripts/mutasyon_testi.py --veri /tmp/firat_disa/data   # başka veriyle mutasyon testi (rapor yazmaz)

# Uygulama (iki ayrı terminal)
# API varsayılan olarak veritabanından okur (.env: DEPO_TURU=sql). Docker kapalıysa 503 döner;
# Docker'sız çalışmak için .env'de DEPO_TURU=csv. İçe aktarmadan sonra uvicorn'u yeniden başlat (önbellek).
uvicorn backend.app.main:app --reload    # http://127.0.0.1:8000/docs
cd frontend && npm run dev               # http://localhost:5173

# Testler
python3 -m pytest backend/tests -q      # veritabanı testleri Docker kapalıyken atlanır (skip); kanıt testleri ~20 sn
```

## Ağ modeli özeti (Fırat örnek kampüsü)

- Üç katman: 2 çekirdek (BIDB-CS01, BIDB-CS02, ikisi de BIDB binasında), 3 dağıtım (MUH-DS01 Batı, TEK-DS01 Orta, REK-DS01 Doğu), 109 erişim switch'i, 2 sunucu switch'i (BIDB-SS01/02), 617 AP.
- Kurallar K1–K9 (`docs/topoloji.md`). 8 bina yedek hatlı (REK, MUH, EGT, IIBF, TEK, KUT, YEM, TIP).
- Bina içi switch'ler katlar arası halka (`ACCESS_RING`, RSTP ile döngü önleme); bu yığınlama (stacking) değildir.
- Fiber uzunlukları ölçüm değil: koordinat mesafesi × 1,3 (K9).
- **Senaryo B** (CS02 Kütüphane'de): Fırat kampüsüne bağlı, **salt okunur bir taslak** olarak veritabanında (7 değişiklik; `disa --taslak` ile `senaryo_b/`'ye birebir geri yazılır); `data/senaryo_b/` regresyon testleri (T19, T23, M13) için kalır. Mevcut tasarım A'dır.
- Doğrulayıcıdaki bazı beklenen değerler (733 cihaz, 108 halka bağlantısı, 13.517 m fiber) Fırat'a özgüdür; çoklu kampüs desteğinde kampüse göre hesaplanır hâle getirilmeleri gerekir.

## Mimari (hedef)

React arayüz (mantıksal topoloji ekranı, 2B harita, 3B sahne) ↔ FastAPI (katmanlı: api → servisler → alan; networkx ile etki analizi, yedek hat önerisi, maliyet tahmini) ↔ PostgreSQL (kampüsler, binalar, cihazlar, bağlantılar, cihaz kataloğu, kablo türleri, taslaklar). PostgreSQL Docker ile çalışır. Bkz. `docs/mimari.md`, `docs/mimari_kararlar.md`.

## Mevcut durum (30 Kasım 2026)

- **Arayüz:** 3B sahne (varsayılan; bina şekilleri, çatı/pencere, gece/gündüz, bölgelere kamera uçuşu, çakışmasız büyütme) ve 2B Leaflet haritası. Binaya tıklayınca bilgi ve cihaz listesi; cihazı arızalı yapma, hattı koparma, 3 hazır senaryo, özet kartları. Mantıksal topoloji ekranı henüz yok.
- **API:** `/api/kampusler/{kod}/{ozet, binalar, cihazlar, baglantilar, bina-sekilleri}` ve `POST .../senaryo`; eski `/api/...` adresleri aynı router fabrikasından `firat`'a yönlenir (karar 9, 16 Aralık'ta kalkar). `/api/saglik` depo türünü ve veritabanı durumunu söyler. Veri `DEPO_TURU`'na göre `SqlDeposu` (varsayılan) ya da `CsvDeposu`'ndan gelir (`api/bagimliliklar.py`, FastAPI `Depends`); veritabanı yoksa 503 + çözüm mesajı (ADR-015). Okuma mantığı `servisler/kampus_servisi.py`'de (kampüs modeli kod başına bir kez kurulur). Ekleme/düzenleme yok (H2). `alan/` (geo, graf, kampus_ayarlari, depo_arayuzu, fark, kapasite, senaryolar); veri merkezi, çekirdek/sunucu/dağıtım switch'leri ve SRLG grupları veriden bulunur (`Ctx`).
- Etki hesabı `backend/app/alan/graf.py` içindeki `Ctx.impact` ile yapılır; doğrulayıcı da aynı sınıfı kullanır; böylece arayüz sonucu doğrulama raporuyla aynıdır.
- **Testler:** doğrulama 22/22 (T22 adresleme testi kaldırıldı, numara boş), mutasyon 13/13, pytest 160 (Docker kapalıyken 100 geçer + 60 veritabanı testi atlanır), bina çakışma testi geçiyor. Kayıpsızlık kanıtları `tests/firat/test_firat_kanitlar.py`: dışa aktarılan CSV'ler bayt bayt aynı, onlarla 22/22 (aynı JSON/rapor) ve 13/13, Senaryo B taslağı uygulanınca `data/senaryo_b/` ile aynı, iki depo aynı modeli veriyor. API golden master `tests/firat/test_firat_api.py` (CSV = SQL, eski = yeni adres).
- **Veritabanı (30 Kasım):** `docker-compose.yml` (postgres:18.4-alpine), `altyapi/` (yapilandirma, veritabani), `depo/sql_modelleri.py` (8 tablo), Alembic `0001_ilk_sema` + `0002_tohum_benzersiz`. İçe/dışa aktarma: `servisler/aktarim_servisi.py` (`ice`, `disa`; Fırat 20/733/763, sentetik katalog 5 + kablo türü 5, Senaryo B salt okunur taslak 7 değişiklik); `topoloji.csv`'de `kritik` sütunu. H1 tamamlandı (3 Aralık işi 30 Kasım'da bitti).
- **Bilinen sınır:** koordinatlar veritabanında float; `38.10` → `38.1` (sayı aynı, metin değil). Fırat'ı etkilemez. Karar (30 Kasım): float kalır (ADR-016).
- **Son commit'ler:** `7b80860` 10 karar plana işlendi; `c22e66c` genelleştirme planı; `e02c8ee` belgeler yeni kapsama göre; `fcea05f` ilk görünen sürüm; `b4f4721` kapsam dışı dosyalar `arsiv/`'e taşındı.
- **Docker Desktop kurulu** (29.9.3, Compose v5.7.1). Kullanmadan önce Docker Desktop uygulaması açılmalı (motor kapalıyken konteyner başlamaz).

## Yol haritası

| Hafta | Tarih               | İş                                                                                              |
| ----- | ------------------- | ----------------------------------------------------------------------------------------------- |
| H1    | 26 Kasım – 3 Aralık | Backend refactor (katmanlı mimari) + PostgreSQL/Docker + Fırat verisinin içe aktarılması        |
| H2    | 4 – 9 Aralık        | CRUD API: kampüs, bina, cihaz, bağlantı, katalog; her yazmada doğrulama ve uyarı                |
| H3    | 10 – 16 Aralık      | Mantıksal topoloji ekranı (React Flow) + haritada bina ekleme + 3B panelden cihaz ekleme        |
| H4    | 17 – 23 Aralık      | Taslak modu (önce/sonra karşılaştırma), yedek hat önerisi, maliyet tahmini, ikinci örnek kampüs |
| H5    | 24 – 31 Aralık      | Test, bitirme raporu ve sunum. **27 Aralık kod dondurma**, **31 Aralık teslim**                 |

## Açık kararlar

Verilen kararlar: `docs/genellestirme_plani.md` (başlıktaki 10 karar) ve `docs/mimari_kararlar.md` (ADR'ler). Danışmana sorulacak tek konu: yedek hat başka binanın erişim switch'ine bağlanabilir mi (erişim katmanı transit).

H2 kararları (1–2 Aralık 2026): `docs/genellestirme_plani.md` bölüm 12, **H2-K1 … H2-K15** (karar, gerekçe, ADR, durum; uygulanırken değişenler dahil). Düz "K1–K9" topoloji kurallarıdır (`docs/topoloji.md`); "H2-K…" bu kararlardır, kodda da böyle yazılır.

## Bekleyen

- K3, K4, K5, K9 için kaynak taraması (Tuğba kendisi bakacak).
- Maliyet tahmini için birim fiyatlar: kaynağı yoksa "tasarım varsayımı" olarak işaretlenecek.
- `docs/diagrams/gantt.*` yeni yol haritasına göre güncellenecek; bağlam/mimari/iş akışı PlantUML görselleri yeniden üretilecek.
