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
    - **3B görünüm (Three.js):** yalnız görüntüleme. **Kural (8 Aralık): düzenleme yalnız 2B'de (Mantıksal, Harita).** 3B yan panelinde yazma düğmesi yok; "Harita'da düzenle" bağlantısı aynı seçimle Harita'yı açar. 3B'de cihaz ekleme formu kırpıldı (`docs/arayuz_tasarimi.md` 4.6).
    - Birinde yapılan değişiklik diğerlerinde görünür.
  - **Modüler cihaz kataloğu:** switch/AP modelleri (port sayısı, hız, fiyat) ve kablo türleri koda dokunmadan eklenir.
  - **Taslak modu:** değişiklikler önce taslakta yapılır; önce/sonra karşılaştırılır (SPOF, yedeksiz bina, 20:1 aşımı, maliyet), sonra onaylanır.
  - Arıza etki analizi; tasarım uyarıları (SPOF, dolu port, 20:1 aşımı, kural ihlali); otomatik **yedek hat önerisi**; **maliyet tahmini** (TL, "Kasım 2026 tasarım varsayımı").
- **Packet Tracer'dan farkı:** CLI (cihaza komut yazma) ve paket simülasyonu YOK. Odağımız gerçek kampüs haritası, fiziksel mesafe, arıza etki analizi, maliyet ve taslak karşılaştırması.
- **Kullanıcı:** tek aktör, **Ağ yöneticisi**. Kullanıcı girişi (kimlik doğrulama) yok.
- **Kapsam dışı (gelecek çalışma):** Batfish–FRR analizi; telemetri, simülatör ve MQTT; uyarı onaylama; geçmişi tekrar oynatma; eski sürümü taslak olarak açma ve sürüm karşılaştırma (7 Aralık, `docs/arayuz_tasarimi.md` 4.7). İlgili dosyalar `arsiv/` klasöründedir.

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
| `backend/`      | FastAPI API + testler (katmanlı: `api`, `servisler`, `alan`, `depo`, `altyapi`; bkz. "Backend mimarisi")                                                                                                                                       |
| `frontend/`     | React + Vite arayüzü (ADR-026): `src/api` (backend ile tek temas, TanStack Query), `src/alan` (saf JS, React yok), `src/durum` (Context), `src/ekranlar` (Harita/Leaflet, Sahne3B/Three.js; Mantıksal/React Flow P2'de), `src/bilesenler`, `src/tasarim` (CSS değişkenleri) |
| `docs/`         | Belgeler ve diyagramlar (`docs/diagrams/`)                                                                                                                                                                                                     |
| `docs/araclar/` | Belge görsellerini çizen yardımcı betikler: `gantt_ciz.py`, `use_case_ciz.py` (uygulamanın parçası değil)                                                                                                                                      |
| `arsiv/`        | Kapsam dışı kalan dosyalar (adresleme/Batfish–FRR, telemetri, eski harita betiği, `simulator/`). **Silinmedi**, gelecek çalışma için saklanıyor; `.gitignore`'da değil. Arşivdeki betikler yolları eskiye göre yazıldığı için oradan çalışmaz. |

Önemli belgeler: `docs/genellestirme_plani.md` (uygulama planı ve 10 karar), `docs/mimari_kararlar.md` (ADR'ler), `docs/topoloji.md`, `docs/ag_modeli.md`, `docs/dogrulama_raporu.md` (otomatik), `docs/mutasyon_testi.md` (otomatik), `docs/mimari.md`, `docs/kaynaklar.md`, `docs/kullanim-durumlari.md`, `docs/ikinci_denetim_raporu.md` (kapsam değişikliğinden önceki rapor). Arayüz tasarımı (H3–H4: 7 ana ekran + Ayarlar, tasarım dili, takvim, kırpma sırası): `docs/arayuz_tasarimi.md`. Proje özeti: `PROJECT_SUMMARY.md`.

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
node scripts/bina_cakisma_testi.mjs           # 3B'de binalar arası en az 8 m (14 Aralık'tan beri yeşil)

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

# OSM'den yeni kampüs (ADR-034; yalnız binalar + sınır, cihaz/kablo yok; © OpenStreetMap katkıcıları, ODbL)
python -m backend.app.servisler.osm_aktarim_servisi --kampus firat-osm --ad "Fırat Üniversitesi (OSM'den içe aktarıldı, sentetik ağ)" --osm-sinir way/438269427 --dosya /Users/tuvba/gecici_eslestirme/osm_kampus_2026-12-12.json
                                         # --dosya yerine --kaydet yanit.json: Overpass'tan çeker ve kaydeder; varsa reddeder, sona --yeniden
                                         # başka üniversite: kendi OSM sınır kimliğiyle (way/… ya da relation/…); 'firat' kodu reddedilir
python -m backend.app.servisler.osm_aktarim_servisi --kaynak overture --kampus firat-osm --ad "Fırat Üniversitesi (Overture'dan içe aktarıldı, sentetik ağ)" --osm-sinir way/438269427 --dosya /Users/tuvba/gecici_eslestirme/overture_2026-11-18.0 --sinir-dosyasi /Users/tuvba/gecici_eslestirme/osm_kampus_2026-12-12.json --yeniden
                                         # ADR-035: Overture binaları (hepsi ağ kapsamı dışında); önce alembic upgrade head (0006). İndirmek için --dosya yerine --indir <boş klasör> (pip install -r backend/requirements-overture.txt)
python -m backend.app.servisler.zemin_aktarim_servisi --kampus firat-osm --dosya /Users/tuvba/gecici_eslestirme/osm_zemin_2026-12-14.json
                                         # ADR-036: 3B zemini (OSM yol, yeşil alan, orman, saha, otopark, su) → kampus.ek["zemin"]; binalara/sürüme dokunmaz
                                         # --dosya yerine --kaydet zemin.json: Overpass'tan çeker; geri almak: --kaldir; 'firat' reddedilir

# Elle verilen / onaylanan bina adları (ADR-038): depodaki dosya ⇄ kampüs
python -m backend.app.servisler.bina_adlari_servisi disa --kampus firat-osm --dosya data/firat_bina_adlari.csv     # ad verdikten sonra; sonra commit
python -m backend.app.servisler.bina_adlari_servisi uygula --kampus firat-osm --dosya data/firat_bina_adlari.csv   # yeniden içe aktarmadan sonra (tekrarı zararsız)

# firat-osm'yi SIFIRDAN KURMA (ADR-039). Sıra önemlidir; 25 Aralık'ta veritabanı kopyasında baştan sona denendi: binalar,
# adlar, 613 cihaz ve 638 bağlantı asılla aynı çıktı. Önce yedek; asıl veritabanında yalnız Tuğba isteyince. Her adım
# bir öncekine dayanır: --yeniden kampüsü (ağ, zemin, adlar dahil) siler; ağ, adlarla gelen kod ve ağ kapsamını ister.
G=/Users/tuvba/gecici_eslestirme
docker exec dijital-ikiz-db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > $G/yedek_$(date +%F_%H%M).sql   # 0) yedek
python -m backend.app.servisler.osm_aktarim_servisi --kaynak overture --kampus firat-osm --ad "Fırat Üniversitesi (Overture'dan içe aktarıldı, sentetik ağ)" --osm-sinir way/438269427 --dosya $G/overture_2026-11-18.0 --sinir-dosyasi $G/osm_kampus_2026-12-12.json --yeniden   # 1) binalar + sınır
python -m backend.app.servisler.zemin_aktarim_servisi --kampus firat-osm --dosya $G/osm_zemin_2026-12-14.json     # 2) zemin (yollar)
python -m backend.app.servisler.bina_adlari_servisi uygula --kampus firat-osm --dosya data/firat_bina_adlari.csv  # 3) adlar, kodlar, ağ kapsamı
python -m backend.app.servisler.ag_kurulum_servisi --kampus firat-osm          # 4a) yalnız özet; yazmaz
python -m backend.app.servisler.ag_kurulum_servisi --kampus firat-osm --yaz    # 4b) ağı tek işlemde yazar; sonra uvicorn'u yeniden başlat
python -m backend.app.servisler.guzergah_servisi --kampus firat-osm            # 5a) kablo güzergâhları (ADR-040): yalnız tablo
python -m backend.app.servisler.guzergah_servisi --kampus firat-osm --yaz      # 5b) yazar; ağ ya da bina konumu değişince yeniden
# Kurulacak ağı doğrulamak (cihazsız kampüste): 4a'ya --disa <boş klasör> ekle, sonra:
#   python3 scripts/topoloji_dogrula.py --genel <klasör>      # 20 genel test; Fırat'a özgü T13, T19, T23 yok

# Demo öncesi: firat-deneme'yi temiz Fırat kopyasına döndür (asıl firat'a dokunmaz; firat-deneme korunan değil)
python -m backend.app.servisler.aktarim_servisi ice --kampus firat-deneme --ad "Fırat Üniversitesi – deneme kopyası (sentetik veri)" --klasor data --yeniden
                                         # kampüsü silip baştan yazar (tek işlem): elle denemeler, e2e'nin bıraktığı
                                         # "E2E deneme modeli ..." katalog kayıtları (CASCADE) gider, sürüm 1'e döner.
                                         # Sonra uvicorn'u yeniden başlat (önbellek). Yalnız Tuğba isteyince çalıştırılır.

# Uygulama (iki ayrı terminal)
# API varsayılan olarak veritabanından okur (.env: DEPO_TURU=sql). Docker kapalıysa 503 döner;
# Docker'sız çalışmak için .env'de DEPO_TURU=csv. İçe aktarmadan sonra uvicorn'u yeniden başlat (önbellek).
uvicorn backend.app.main:app --reload    # http://127.0.0.1:8000/docs
cd frontend && npm run dev               # http://localhost:5173

# Testler
python3 -m pytest backend/tests -q      # veritabanı testleri Docker kapalıyken atlanır (skip); kanıt testleri ~20 sn
cd frontend && npm test && cd ..       # Vitest (jsdom); 3B/Harita çizimi elle kontrol edilir
cd frontend && npm run test:e2e && cd ..  # Playwright: okuma (CSV, 8001/5174: genişlik + Mantıksal) ve yazma (SQL, 8002/5175: yalnız firat-deneme; ekler, geri siler) projeleri; görüntüler frontend/test-sonuclari/
                                         # ilk kez: cd frontend && npx playwright install chromium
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

## Mevcut durum (8 Aralık 2026: H3 P0–P6 ✅, P3c ✅; H3 takviminin 4 gün önünde)

- **H1 ✅ (30 Kasım), H2 ✅ (2 Aralık; plan 4–9 Aralık).** Ayrıntı ve kararlar: `docs/genellestirme_plani.md` bölüm 10 (H2 satırları), bölüm 12 (H2-K1…K15, "H2'den kalanlar"), `docs/mimari_kararlar.md` ADR-017…025. **H3 kararları (7 Aralık):** `docs/arayuz_tasarimi.md` bölüm 9 (P0–P11, K1–K14, kırpma sırası), ADR-026…030.
- **/docs denemesi düzeltmeleri (3 Aralık, ADR-024):** bina türü sabit listeden (`alan/bina_turu.py`: Fırat'ın 4 türü + Rektörlük, Kütüphane, Yurt, Hastane, Laboratuvar, Spor tesisi, Yemekhane, Diğer); yazım farkı tolere edilir ("Veri Merkezi" → "Veri merkezi"), bilinmeyen tür 422 (içe aktarmada aktarım durur). Fırat'ın 20 binasının türü değişmedi. Kritiklik ayrı alan, türden türetilmez. Mesajlar: K7 "hiç bina hattı yok", K2/K5 "K2 kuralı 12 AP öneriyor", SPOF çoğul "binalarını". Bağlantı kayıtlarında `kablo_turu`.
- **Arayüz (H3 P1 ✅ 7 Aralık):** koyu tema (tasarım dili `docs/arayuz_tasarimi.md` 1), ortak iskelet: üst çubuk (kampüs seçici `· sentetik`, 7 sekme, sağlık sayaçları `/uyarilar` → `ozet`: Fırat 25 / 11 / 9 / 0; Taslak modu ve Ayarlar H4, kapalı), sağlık şeridi (503 / backend kapalı / CSV salt okunur), bildirimler. Adres `/:kampus/:sekme?secili=KOD`; `/` son açılan kampüse gider. Harita ve 3B iskeletin içinde, davranış aynı; Fırat sabitleri veriden (`alan/kampus_turetme.js`: veri merkezi = tür "Veri merkezi", omurga renkleri, 3B kamera kümeleri `bolge`'den, hazır senaryolar). **Mantıksal (P2 ✅ 7 Aralık, okuma):** React Flow; katmanlı elle yerleşim (`alan/yerlesim.js`; çekirdek / dağıtım / bölge sütunlarında bina grupları, gruplar varsayılan kapalı, AP'ler sayaçta), kablo dili (renk = kablo türü, kalınlık = hız, kesikli = yedek, kırmızı = SPOF), seçili öğe paneli (cihaz: model + port doluluk çubuğu; kablo; bina); seçim üç görünümde ortak; 733 cihaz / 763 bağlantı açılabiliyor, aç/kapa < 200 ms (ADR-027 ölçüm). **Mantıksal yazma (P3 ✅ 8 Aralık, ADR-028):** cihaz kataloğu paleti → binaya sürükle-bırak (ya da seçili binaya tıkla) → form backend önerisiyle dolu (`cihazlar/oneri`) → `POST cihazlar`, görünüm yeni cihaza kayar; cihaz kenarından kablo: adaylar ucu bağlanamayanları soluklaştırır → `POST baglantilar`; seçili panelde cihaz düzenle/sil, kablo rol değiştir/sil; 409'da onay penceresi (`?zincir=true`); bütün yazmalar `durum/yazma.js` üzerinden (sorgular geçersiz, bildirimde `ozet` farkı ve yeni uyarılar; `form` adı verilen 5 formda (bina ekle/düzenle, cihaz ekle/düzenle, katalog modeli) aynı formun yeni hatası eskisinin yerine geçer, başarı eski hatayı kapatır: P7b). Yazma düğmeleri yalnız SQL deposu erişilebilirken ve kampüs korunmuyorken. **Korunan kampüs (P3c ✅ 8 Aralık, ADR-031):** `KORUNAN_KAMPUSLER` (varsayılan `firat`, `DENEME_KAMPUSU` = `firat-deneme`); servis (`TopolojiServisi._isle`, alan kuralı `alan/kampus_korumasi.py`) korunan kampüse her yazmayı **403** ile reddeder; okuma, katalog, yeni kampüs ve `ice --yeniden` etkilenmez; `GET /api/kampusler` → `salt_okunur`, `deneme_kampusu`; ekranda palet/uçlar/Düzenle-Sil kapalı + "Salt okunur örnek kampüs · denemeler için firat-deneme" şeridi (geçiş bağlantılı). **Arıza simülasyonu (P4 ✅ 8 Aralık, ADR-032):** seçili panelde cihaz/kablo için "Arıza simüle et" (açıkken "Arızaya ekle": birden çok öğe, ör. SRLG); ortak durum `durum/Simulasyon.jsx`, hesap yalnız `/senaryo`; Mantıksal'da arızalı kesik kırmızı, kopan cihaz/bina kırmızı, kısmi sarı, yedeğe geçen bina ve devreye giren yedek hat yeşil, etkisizler sönük (`alan/simulasyon.js`: `simulasyonGorunumu`, `simKenarStili`); Harita'da aynı binalar (etkisiz gri, yedekte kalın yeşil); her sekmede "SİMÜLASYON · gerçek veri değişmedi" şeridi + özet + "Simülasyondan çık"; simülasyonda yazma kapalı; korunan kampüste çalışır (yazma değil). **Harita yazma (P5 ✅ 8 Aralık, ADR-029):** "+ Bina ekle" → haritaya tıkla → `BinaFormu` (kod, ad, tür listesi `GET /api/bina-turleri`, kat, kullanıcı sayısı; boş başlar, doğrulama backend'de, 422 alan hataları Türkçe: `alan/hata_esleme.js: alanMesaji`); seçili binada "Düzenle" (aynı form düzenleme modunda: kod salt okunur, yalnız değişen alanlar `PATCH`'e: `alan/harita_duzenleme.js: binaDegisenAlanlar`), "Taşı" ( yalnız nokta sürüklenir, şeritte yeni konum, Kaydet'e kadar veri değişmez → `PATCH`, şekil backend'de kayar) ve "Sil" (boşsa kısa onay "<KOD> binası silinecek. Bu işlem geri alınamaz.", içi doluysa 409 → silinecekler listesiyle onay); hepsi `durum/yazma.js`'ten, korunan kampüste ve simülasyonda kapalı. Şekilsiz bina: Harita'da mor kesikli halka, 3B'de kutu (`alan/bina_kutusu.js`). Zemin (K14): karosuz koyu; isteğe bağlı OSM katmanı (filtreyle koyu, atıflı, tercih tarayıcıda). Harita ilk açılışta bir kez sığdırılır (her yazmada değil). **Uyarılar (P6 ✅ 8 Aralık):** P6a backend: 16 kuralın her biri (Strategy) kendi `ipucu(model)` yöntemini taşır ("Nasıl düzeltirim?"; sınırlar `KampusAyarlari`'ndan ve kablo kataloğundan, tasarım varsayımı ibaresiyle); `/uyarilar` ve yazma yanıtlarındaki her bulguda `ipucu` (`Bulgu.ipucu` kimliğe katılmaz). P6b: her kural Türkçe adını da taşır (`kural_adi`, yanıtta; arayüzde ad tablosu yok); arayüz: kurala göre gruplu liste (başlıkta sayı), filtreler (kural, bina, önem) ve kod araması, "Göster" (cihaz/kablo → Mantıksal, bina → Harita, `?secili=`), açılır ipucu, olumlu boş durum, simülasyonda "liste gerçek tasarımı gösterir" notu (`alan/uyarilar.js`, `ekranlar/Uyarilar/`). Bildirimler sağ alttan görünümün üst ortasına taşındı (sağ paneli, lejantı, OSM atfını örtmez; Playwright ölçer); süre başarı 4 sn, uyarı/hata listesi 8 sn, diğer 7 sn (`alan/bildirim_suresi.js`); ✕ klavyeyle kapatılır. **Katalog backend (P7a ✅ 8 Aralık, ADR-033):** `POST katalog/cihazlar` yalnız ekleme, yeni model adresteki kampüse özel (genel tohum değişmez), sürüm artmaz; kurallar `alan/katalog.py: KATALOG_KURALLARI` (ad, tür, port, hız, fiyat → 422; aynı ad, büyük/küçük harf ve Türkçe i farkı sayılmaz → 409; bulguda `kural_adi`, `ipucu`, form alanı `alan`); fiyat kaynağı her zaman "Kasım 2026 tasarım varsayımı"; korunan kampüse 403, CSV'de 405; `GET katalog/cihazlar` her modelde `genel` ve `kullanim` (Fırat: 2/3/109/2/617). Düzenleme/silme gelecek çalışma. **Katalog arayüzü (P7b ✅ 8 Aralık):** türe göre (katman sırasıyla) model kartları (port özeti, fiyat "tasarım varsayımı (Kasım 2026)", genel/bu kampüse özel, kullanım yalnız sayı), kablo türleri tablosu, "+ Yeni model" formu (`bilesenler/KatalogFormu.jsx`; backend bulgusu `alan` taşıyorsa hata ve ipucu alanın altında: `alan/hata_esleme.js: kuralAlanlari`; yazma `durum/yazma.js`'ten); korunan kampüste, CSV'de ve simülasyonda kapalı (`ekranlar/Katalog/`, `alan/katalog.js`). **Analiz backend (P8a ✅ 8 Aralık):** `GET analiz/kapasite` (bina başına 20:1 aktif-pasif oranı, büyükten küçüğe, `esik` 20 ve dayanağı, `asim`; Fırat'ta 9 aşan = /uyarilar; BIDB veri merkezi "hesaplanamayan") ve `GET analiz/yedeklilik` (N-1: 3 dağıtım + 2 çekirdek + 2 sunucu switch'i tek tek arızalı, satırda `tur_adi`; kopan/kısmi/yedeğe geçen bina, erişilemeyen cihaz; her satır `/senaryo` ile aynı; Fırat'ta en kötü MUH-DS01: 5 bina, 116 cihaz); hesap `alan/analiz.py` (capacity_ext ve senaryo_etkisi'ni yeniden kullanır; Ctx.impact değişmedi), sonuç `KampusModeli` üzerinde cached_property (her yazmada model önbellekten atıldığı için temizlenir); eşik capacity_ext'in sabitinden (kampüse özel eşik H4 Ayarlar). **Analiz arayüzü (P8b ✅ 8 Aralık):** 4 sonuç kartı (`/uyarilar` → `ozet`, sayaçlarla aynı), elle SVG 20:1 yatay çubuk grafiği (backend sırası, eşik çizgisi "20:1 · tasarım varsayımı", aşan çubuk kırmızı + "⚠ … aşım", üzerine gelince/odakta ad + oran, tıklayınca `/harita?secili=`, altta "Hesaplanamayan: BIDB (veri merkezi; bina hattı yok)"), N-1 tablosu (switch türü, kopan/kısmi/yedeğe geçen bina, erişilemeyen cihaz; etkisiz satır gizlenmez, soluk + "✓ etkisiz" (backend `etkisiz` alanı; Fırat'ta yalnız çekirdekler); "Simülasyonda aç" ortak simülasyona arızayı koyar ve Mantıksal'a geçer); ölçekleme `alan/analiz.js`, ekran `ekranlar/Analiz/`. Geliştirme veritabanında `firat` dışında `deneme` (H2 denemeleri) ve `firat-deneme` (arayüzden elle deneme ve yazma e2e testi; asıl `firat`'a yazılmaz) kampüsleri var.
- **OSM'den kampüs (Yol B, 13 Aralık, ADR-034):** danışman Fırat'ın bina konumlarını/şekillerini ve bağlantılarını yanlış buldu. `alan/osm_kampus.py` (saf: Overpass yanıtı → sınır + binalar B01… + şekiller; tür yalnız OSM etiketinden, yoksa yeni tür **Belirsiz**; kat `building:levels` ya da 2 (tasarım varsayımı); kullanıcı 0; konum = şeklin alan merkezi), `altyapi/overpass_istemcisi.py` (üstel bekleme, yedek sunucu), `servisler/osm_aktarim_servisi.py` (tek işlem; komut satırı yukarıda). `GET sinir` (yoksa 404). 3B (13 Aralık): ölçek şekil kaynağına göre (OSM şekli gerçek ölçek, temsilî en çok 1,6×; Fırat'ta EGT/TEK/KUT 1,0×), sınır kutusunu doldurmayan parçada çatı şeklin üstüne düz (B55, TEK), etiket itilmez çakışan gizlenir (seçili/üzerine gelinen her zaman; adsız yapının etiketi yok, ADR-038), sınırlı kampüste zemin sınır şeklinde, bölgesiz kampüste yalnız "Tüm kampüs", "Tüm kampüs" kamerası izdüşümle sığar, kamera uçuşu bakış noktası da varınca durur (`alan/sahne3b.js`). 2B Harita bina şekillerini çizer (Fırat dahil; şekle tıkla → seç; seçim ve simülasyon renkleri şekilde; şekilsiz bina eskisi gibi nokta), sınır yeşil çizgi, OSM şekli/sınırı varsa atıf zemin kapalıyken de görünür (`alan/harita_sekli.js`). Kat düzenlenince 3B yüksekliği de değişir (`alan/bina_sekli.py: sekli_yukselt`). Fırat OSM verisi (12 Aralık 20:18 UTC): sınırda 55 bina, 2'si adlı, hiçbirinde kat etiketi yok; ağ kurulmamış her bina K2 + K5 uyarısı alır (110). Geçici eşleştirme dosyaları depo dışında: `/Users/tuvba/gecici_eslestirme/`.
- **Overture'dan kampüs (13 Aralık, ADR-035, tam entegrasyon A):** Sınır içindeki tüm binalar sisteme girer; ağ yalnız ag_kapsaminda binalarda kurulur; kapsam dışı binalar analiz uyarılarına girmez (ADR-035). `alan/overture_kampus.py` (saf), ortak `alan/harita_kaynakli_kampus.py` (OSM ile), `altyapi/overture_istemcisi.py` (isteğe bağlı `backend/requirements-overture.txt`), servis `--kaynak overture --dosya <klasör> --sinir-dosyasi <Overpass yanıtı> [--en-kucuk-alan 0]`. Göç **0006**: `bina.ag_kapsaminda` (varsayılan true) + `bina.ad_kaynagi`. Kural 17: `KapsamDisiBinadaCihaz` (422). Fırat Overture 2026-11-18.0: 327 bina (OSM 55 + Microsoft 272), 124'ü 100 m² altı, ad: 313 varsayılan / 12 Meta yeri / 2 OSM. Testlerde yalnız uydurma örnek (`tests/alan/overture_ornek.py`). Sonraki adım: `eslesme_onay.csv` (depo dışı) doldurulunca asıl `firat` da Overture'la kurulur, ağ eşleşen binalara taşınır (eski/yeni konum tablosu ve onay; BIDB değişirse özel uyarı); kablolar yeniden oturtulur; REG sayıları (733, 108, 13.517 m, 8) ancak kablo işinden sonra tek seferde güncellenir.
- **3B Seviye 1 (14 Aralık):** krem/bej cephe (kapsamdaki binada durum rengi %38 karışır), çatı rengi bina türüne göre (Fakülte, Rektörlük, Yurt kiremit; diğerleri gri; görsel tercih), ince koyu kenar (`Kenarlar.jsx`, tek geometri), kameranın baktığı yeri izleyen güneş ve yakın gölge, ay ışıklı gece, gökyüzü rengi sis, açılış 45° kuş bakışı ve yoğun bölgeye odak (`alan/sahne3b.js: yogunOdak`; yoğun bölge kampüsün çoğuysa bütün kampüs), kapsam dışı binalar tek birleşik ağ (`BirlesikBinalar.jsx`). Ölçüm (M5): firat-osm ilk kare 1,0–1,5 sn, 60 fps; firat 0,8 sn, 60 fps. **Seviye 2 (14 Aralık, ADR-036):** OSM zemini `kampus.ek["zemin"]`'de (`alan/osm_zemin.py`, `servisler/zemin_aktarim_servisi.py`, `GET zemin`; firat-osm 207 KB, 688 öğe), 3B'de `Zemin.jsx` + `alan/zemin3b.js` (yol şeridi, katmanlar derinlik yazmaz, sınır dışı soluk örtü, ağaçlar orman/yeşil alanda, lejantta sınıflar ve atıf); Fırat'ta zemin yok, görünüm aynı. firat-osm ilk kare ~1,5 sn, 60 fps. **Gezinme (14 Aralık, ADR-037):** harita standardı (MapControls): sol sürükle kaydır, sağ/Ctrl + sürükle döndür/eğ (0–75°), tekerlek/pinch imlece yakınlaşır (normalize, yumuşak; `alan/harita_kontrol.js`, `Sahne3B/HaritaKontrolleri.jsx`), tek tık seçer (kamera oynamaz), çift tık uçar; hatta tık/çift tık yalnız seçer, koparma paneldeki "Arıza simüle et" ile (Mantıksal P4 gibi), pusula + Görünümü sıfırla + kapatılabilir ipucu.
- **Bina adları ve onaylı eşleşme (24 Aralık, ADR-038):** açık veride adı olmayan bina "Adsız yapı" (etiketsiz; panelde küçük sistem kodu; `frontend/src/alan/bina_adi.js`). Örnek kampüsün 20 ağ binası için aday önerisi `alan/bina_eslesme.py` (önce ad, sonra konum: 120 m, 300 m², tasarım varsayımı), iş akışı `servisler/eslesme_servisi.py`, uç `GET/POST eslesme` (karar: evet, haritada_yok, emin_degil, geri_al), ekran Harita → "Bina adlarını onayla (n / 20)" (`ekranlar/Harita/EslesmeOnayi.jsx`; Enter/Backspace). Evet: kod, ad, tür, kat, kullanıcı, kritik ve veri merkezi tek işlemde yazılır, `ad_kaynagi` "onaylı eşleşme". Korunan kampüste görünmez. Bu ekran ağ kapsamını ve kabloları değiştirmez. **Adların kalıcı kopyası `data/firat_bina_adlari.csv`** (24 Aralık: 48 bina; 33 elle ad, 15 ad eşleşmesi; onay ekranında karar verilmedi): `alan/bina_adlari.py`, `servisler/bina_adlari_servisi.py`; ad verdikten sonra `disa` + commit, `firat-osm` `--yeniden` kurulursa sonra `uygula` (zemin ayrıca `zemin_aktarim_servisi` ile). Bina Overture kimliği → OSM kimliği → konumla bulunur. **Kodlar ada bakarak atandı (24 Aralık, ADR-038 ek 2):** `alan/ad_eslesmesi.py` + `servisler/ad_eslesmesi_servisi.py` (`--kampus firat-osm [--duzeltmeler kod_ad.csv] [--yaz]`; `--yaz` yoksa yalnız tablo). `firat-osm` sürüm 55: 15 bina kodlu ve ağ kapsamında (BIDB, REK, MUH, ILH, MIM, AKM, EGT, IIBF, SAG, TEK, KUT, FEN, VET, ITB, TIP), henüz cihazsız (37 uyarı: 15 K2, 15 K5, 7 K7). **Açık veride bulunamayan bina: ECZ, MUZ, SUR, SPB, YEM**; kod atanmadı, ağ kapsamına girmez. **Etiket 2B ve 3B'de her zaman ad** (kod yalnız panelde; baştaki "… Üniversitesi" öneki gösterimde atılır: `bina_adi.js: binaEtiketi`); 3B yazı tipi `src/tasarim/yazi/inter-500.woff`. Öncesinin yedeği depo dışında: `yedek_2026-12-24_kodlar.sql`. 15 binanın ağı 25 Aralık'ta kuruldu (ADR-039, aşağıda).
- **Haritadan kurulan kampüse ağ (25 Aralık, ADR-039):** üretici `alan/ag_uretici.py`'ye aynen taşındı (`scripts/ag_modeli_uret.py` onu çağırır); uyarlayıcı `alan/ag_kurulumu.py` (bölge = en yakın dağıtım, K7 yedeği = ikinci en yakın), `servisler/ag_kurulum_servisi.py`. `firat-osm` **sürüm 56**: 613 cihaz (2/3/90/2/516), 638 bağlantı, 17.266 m fiber (K9), 7 yedek hatlı bina, 17 SPOF, 8 bina 20:1 üstü, K2/K5/K7 uyarısı yok. AP kablosu kampüse özel "Bakır Cat6A PoE 1G" (özel kablo türü genelden önce seçilir; Fırat Cat6 kalır); bina içi 10G OM4, 400 m'yi aşarsa OS2. Yedek: `yedek_2026-12-25_ag_oncesi.sql` (depo dışında).
- **Kablo güzergâhı (25 Aralık, ADR-040):** `alan/guzergah.py` zemindeki yolları grafa çevirir, binalar arası hatta en kısa yolu bulur; uzunluk = güzergâh + 2 × 20 m (tasarım varsayımı), yoksa K9 + "güzergâh yok". Bağlantıda `route` sütunu (API `guzergah`), yöntem `length_basis`. Kural 18 `ortak-guzergah` (UYARI). `servisler/guzergah_servisi.py` (`--yaz` yoksa yalnız tablo). Kampüs dışı yola 10× ceza (dayanakta "… m kampüs dışında"). `firat-osm` **sürüm 57**: 24 hat, 22.193 m, 3 hat 1.422 m dışarıda, 6 ortak yol uyarısı (çekirdekler aynı binada olduğu için üç dağıtım da). Yedek: `yedek_2026-12-25_guzergah_oncesi.sql` (depo dışında). Fırat'ta güzergâh yok, uyarıları aynı.
- **API** (`/docs` Türkçe; her uçta özet, açıklama ve hata kodları). Her kampüs işi `/api/kampusler/{kod}/...` altında:
  - Okuma: `ozet`, `binalar`, `binalar/{kod}` (yazma kaydıyla aynı: + kritik, veri merkezi, K2/K5 önerisi; P5a), `cihazlar` (`?bina=&tur=`), `baglantilar` (`?hepsi=true`), `bina-sekilleri`, `POST senaryo`, `cihazlar/{kod}` (model + port doluluğu), `cihazlar/oneri?bina=&tur=` (kod, ad, IP, model önerisi), `katalog/cihazlar`, `katalog/kablolar`, `POST senaryo` yanıtında `kopan_cihazlar`, `yedege_gecen_binalar`, `devreye_giren_yedekler` de var (ADR-032, `alan/yedek_gecisi.py`); `uyarilar` (şu anki bütün bulgular; Fırat 25 SPOF + 20:1'i aşan 9 bina). Bağlantı kayıtlarında (okuma ve yazma yanıtı) `kablo_turu` (kablo türünün adı; veritabanındakiyle aynı). **Cihaz ve bağlantı kayıtları Türkçe adlı ve tipli** (7 Aralık, ADR-025; yalnız yanıt katmanında `api/semalar.py` çeviri tablosu; iç satırlar, CSV ve dışa aktarma aynı): cihaz `kod, ad, tur, bina, kat, yonetim_ip, rol, bolge, katman, durum, sentetik`; bağlantı `kod, kaynak, hedef, tur, hiz_gbps, uzunluk_m, yedek, uzunluk_dayanagi, srlg, kablo_turu, durum, sentetik`. Kampüsten bağımsız: `GET /api/bina-turleri` (12 tür + açıklama; H3 açılır listesi, veritabanısız çalışır). `GET zemin` (3B zemini, ADR-036; yoksa 404). `GET baglantilar/adaylar?kaynak=X` (ADR-028; kablo çekilebilecek cihazlar + nedene göre elenenler, yazmaz).
  - Yazma: `GET/POST /api/kampusler`; `binalar` POST/PATCH/DELETE (`tur` listeden; taşımada K9 uzunlukları ve şeklin aynı işlemde kaydırılması (ADR-029, `alan/bina_sekli.py`); içi dolu binada 409 + `?zincir=true`); `cihazlar` POST/PATCH/DELETE (kod/IP önerisi, IP'siz cihaz, model, `bina` ile taşıma; bağlı cihazda 409 + `?zincir=true`); `baglantilar` POST/PATCH/DELETE (yalnız iki uç verilir: tür, yön, hız, uzunluk, kablo türü, birincil/yedek türetilir; PATCH yalnız yedek (yer değiştirme) ve SRLG).
  - Her yazma: değişiklik listesi → bellekte "sonra" modeli → kurallar (yalnız yeni bulgular) → tek işlemde kayıt (`surum` + 1) → önbellek temizliği. Yanıt `{kayit, hatalar, uyarilar, ozet}`; kodlar 403 (korunan kampüs, ADR-031)/404/405/409/422, veritabanı yoksa 503. Fırat'ta bir yazma 0,2–0,5 sn.
  - Eski `/api/...` adresleri `firat`'a yönlenir (karar 9, 16 Aralık'ta kalkar). `/api/saglik` depo türünü söyler. CSV deposu (`DEPO_TURU=csv`) salt okunur, yazma 405.
- **Katmanlar:** `alan/` (ag_modeli, kurallar (Strategy, 16 kural: 3 GECERSIZ, 5 CAKISMA, 8 UYARI), bina_hesabi, bina_turu, bina_degisiklikleri, bina_sekli, cihaz_onerisi, cihaz_tasima, baglanti_turu, kablo_turu, port_dolulugu, geo, graf, yedek_gecisi, kapasite, senaryolar, fark, hatalar, kampus_ayarlari, kampus_korumasi, depo_arayuzu) → `servisler/` (topoloji_servisi: yazma; kampus_servisi: okuma + önbellek; aktarim_servisi: içe/dışa aktarma) → `api/` (kampusler, kampus_okuma, binalar, cihazlar, baglantilar, katalog, uyarilar, semalar, bagimliliklar). Etki hesabı `alan/graf.py: Ctx.impact` (doğrulayıcıyla aynı).
- **Veritabanı:** PostgreSQL 18.4 (Docker), 8 tablo (`depo/sql_modelleri.py`), Alembic **0001** ilk şema, **0002** tohum benzersiz, **0003** `cihaz.yonetim_ip` boş bırakılabilir (H2-K12), **0004** `kablo_turu.azami_uzunluk_m` (H2-K7, tasarım varsayımı), **0005** `kampus.sinir` + `sinir_kaynagi` (ADR-034), **0006** `bina.ag_kapsaminda` + `bina.ad_kaynagi` (ADR-035), **0007** "Bina N" → "Adsız yapı" (yalnız veri, ADR-038). Geliştirme veritabanı **0007**'de (24 Aralık, Tuğba'nın onayıyla; öncesinin yedekleri depo dışında: `/Users/tuvba/gecici_eslestirme/yedek_2026-12-13.sql` (0004) , `yedek_2026-12-13_0005.sql` (0005) ve `yedek_2026-12-24_0006.sql` (0006)). `firat-osm` aynı gün Overture'dan `--yeniden` kuruldu (327 bina, hepsi ağ kapsamı dışında; sürüm 1). Hesaplanan 12 bina sütunu saklanmaz, okumada üretilir (ADR-019). Asıl veritabanında `alembic upgrade` / `ice --yeniden` yalnız Tuğba isteyince.
- **Testler:** pytest **694** (veritabanı testleri Docker kapalıyken atlanır); frontend Vitest **141** (`alan/` saf fonksiyonlar: yerleşim, kablo stili, seçim, yazma yardımcıları, … + katman kuralı + iskelet, port çubuğu, onay penceresi, cihaz formu bileşen testleri); Playwright **22** (`okuma` projesi, CSV: ekran genişlikleri 1024–1920 + 800 px ve her genişlikte bildirim çakışması, Mantıksal ölçüm ve seçim, `uyarilar.spec.js`, `bildirim.spec.js` (senaryo hatası: simülasyon kapalıyken bir kez "Bina durumları hesaplanamadı", açıkken tek simülasyon hatası); `yazma` projesi, SQL, `KORUNAN_KAMPUSLER=firat`: yalnız `firat-deneme`'ye yazar, ekler ve geri siler; `/firat/mantiksal` salt okunur; `simulasyon.spec.js`: firat'ta MUH-DS01 arızası Mantıksal → Harita → çık, sürüm değişmez; `harita_yazma.spec.js`: firat-deneme'de bina ekle (422 → düzelt) → taşı (sürüklerken yeniden çizim regresyonu) → 3B kutu (panelde yazma düğmesi yok, "Harita'da düzenle" bağlantısı) → Harita'da düzenle (PATCH yalnız değişenler) → boş bina kısa onay / dolu bina 409 listesi → sil; /firat/harita'da düğmeler kapalı, OSM zemini hatırlanır; `katalog_yazma.spec.js`: firat-deneme'de yeni model (422 fiyat alanının altında → eklenir, kart görünür → aynı ad 409 model alanının altında), /firat/katalog'da düğme kapalı + API 403; katalogda silme olmadığı için her çalıştırma firat-deneme'ye bir "E2E deneme modeli <zaman>" bırakır (H5 test veritabanı çözer); Docker kapalıysa atlanır; genişlik testinde Katalog ve Analiz sayfaları da var; okuma projesinde `analiz.spec.js`: kartlar, 9 aşımlı kırmızı çubuk, çubuk → Harita, N-1 → Simülasyonda aç → Mantıksal şeridi); doğrulama 22/22; mutasyon 13/13; bina çakışma testi yeşil (14 Aralık). 14 Aralık sayıları: pytest 838 (ADR-035, ADR-036 ile), Vitest 218, Playwright 29 (+ `gezinme3b.spec.js`) (+ `sahne3b.spec.js` okuma, `osm_3b.spec.js` SQL'de firat-osm, yazmaz). 25 Aralık (ADR-040): pytest 926, Vitest 228, Playwright 32. 25 Aralık (ADR-039): pytest 902, Vitest 228, Playwright 32. 24 Aralık: pytest 890, Vitest 228, Playwright 32 (+ `etiket.spec.js`; + `eslesme.spec.js`: kararlar taklit edilir, yazmaz; `osm_3b.spec.js` göç 0007 ister). Golden master: `tests/firat/test_firat_api.py` (CSV = SQL, eski = yeni adres), kayıpsızlık `tests/firat/test_firat_kanitlar.py`; Fırat yazma senaryoları `tests/firat/test_firat_{bina,cihaz,baglanti}_*.py`, `test_firat_port.py`, `test_firat_uyarilar.py`; OpenAPI `tests/api/test_openapi.py`; bina türleri `tests/alan/test_bina_turu.py`; korunan kampüs `tests/firat/test_firat_korunan.py` (her yazma ucu 403, okuma ve `ice --yeniden` çalışır), `tests/alan/test_kampus_korumasi.py`.
- **Bilinen sınırlar:** koordinatlar float (ADR-016); en fazla iki üst hat (ADR-023); bakır AP kablosunun 100 m sınırı denetlenemez (ADR-022); doğrulayıcının T8'i ve bazı beklenen değerleri Fırat'a özgü (H4); P5b'de 3B açıkken düzenleme e2e adımı tam takımda 3'te 3 düştü: hata anındaki sayfa görüntüsünde form ilk değerlerine dönmüştü, kök neden bulunamadı (formlar prop kimliğiyle sıfırlanmıyor, Vitest kanıtı; tanı satırları açıkken hata oluşmadı). 3B'de düzenleme artık olmadığı için bu yol kullanıcıda yok; benzer bir durum 2B'de görülürse yeniden incelenir.
- **Son commit'ler:** `7d535bc` H3 P6b Uyarılar ekranı (8 Aralık); `d867d9d` H3 P6a uyarılarda ipucu (8 Aralık); `3733215` H3 P5b Harita yazma; `8fd7d81` H3 P3c korunan kampüs (8 Aralık, ADR-031); `6b6ac85` H3 P3b Mantıksal ekranda yazma (8 Aralık, ADR-028); `206ac59` H3 P3a bağlantı adayları ucu (ADR-028); `1203624` H3 P2 Mantıksal topoloji, okuma (7 Aralık, ADR-027); yanıt alan adları Türkçe ve tipli (7 Aralık, ADR-025); `75da6cf` /docs denemesi düzeltmeleri (3 Aralık, ADR-024); `6ca83ff` H2 kapanışı (OpenAPI); `ee58836` 4c capacity_ext yalnız yedeği kalan bina; `4b34761` 4b kablo–mesafe + `/uyarilar`; `644a741` 4a bağlantı CRUD; `aed361c` 3b port doluluğu; `ba18c11` 3a cihaz taşıma; `7e14f7d` H2 kararları belgesi; `a7a6451` 3a cihaz CRUD; `0ec5561` 2b bina CRUD; `fe5334f` 2a hesaplanan bina sütunları; `3fcb577` 1b yazma altyapısı.
- **Docker Desktop kurulu** (29.9.3, Compose v5.7.1). Kullanmadan önce Docker Desktop uygulaması açılmalı (motor kapalıyken konteyner başlamaz).

## Yol haritası

| Hafta | Tarih               | İş                                                                                                                                               |
| ----- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| H1 ✅ | 26 Kasım – 3 Aralık | Backend refactor (katmanlı mimari) + PostgreSQL/Docker + Fırat verisinin içe aktarılması                                                         |
| H2 ✅ | 4 – 9 Aralık        | CRUD API: kampüs, bina, cihaz, bağlantı, katalog; her yazmada doğrulama ve uyarı. **2 Aralık'ta bitti (bir hafta önde)**; kalanlar plan bölüm 12 |
| H3    | 8 – 16 Aralık       | Arayüz (`docs/arayuz_tasarimi.md`): ortak iskelet, Mantıksal topoloji + arıza simülasyonu, Harita (bina ekle/taşı), Uyarılar, Katalog, Analiz panosu, 3B eklemeleri, canlı durum |
| H4    | 17 – 23 Aralık      | Taslaklar (+ Geçmiş), yedek hat önerisi, maliyet tahmini, Ayarlar, ikinci kurgusal örnek kampüs                                                  |
| H5    | 24 – 31 Aralık      | Test, bitirme raporu ve sunum. **27 Aralık kod dondurma**, **31 Aralık teslim**                                                                  |

## Açık kararlar

Verilen kararlar: `docs/genellestirme_plani.md` (başlıktaki 10 karar) ve `docs/mimari_kararlar.md` (ADR'ler). Danışmana sorulacak tek konu: yedek hat başka binanın erişim switch'ine bağlanabilir mi (erişim katmanı transit).

H2 kararları (1–2 Aralık 2026): `docs/genellestirme_plani.md` bölüm 12, **H2-K1 … H2-K15** (karar, gerekçe, ADR, durum; uygulanırken değişenler dahil). Düz "K1–K9" topoloji kurallarıdır (`docs/topoloji.md`); "H2-K…" bu kararlardır, kodda da böyle yazılır.

## Bekleyen

- **Kararsız e2e (14 Aralık):** `e2e/yazma.spec.js` (Mantıksal'da sürükle-bırak, firat-deneme) tam takımda bir kez düştü, tek başına ve ikinci tam koşuda geçti; kök neden incelenmedi. 24 Aralık ölçümü (veritabanı kopyasında): hem ADR-038 değişiklikleriyle hem son commit'te (`3677f48`) 6 koşuda 1 düştü, yani yeni değil. H5'te e2e için ayrı test veritabanıyla birlikte ele alınacak. **25 Aralık:** nedenlerinden biri bulundu ve düzeltildi: `katalog_yazma` her koşuda firat-deneme'ye bir model bıraktığı için palet ekrandan taşıyordu (yükseklik kuralı işlemiyordu; `Mantiksal.module.css: .palet`), test sekme bağlantısını sürüklüyordu. Kalan kararsızlık kablo çekme adımında (4 tekrarda 1: soluk düğüm sayısı 0).
- **Overture tür düzeltmesi (13 Aralık):** `firat-osm`'de "Mühendislik Fakültesi Havuzu" ad kuralı yüzünden "Fakülte" türü aldı; içe aktarmadan sonra Harita'da Düzenle ile elle düzeltilecek. Benzeri çıkarsa (havuz, otopark, kafeterya …) `alan/osm_kampus.py: bina_turu_cikar`'a istisna kuralı yazılır.
- **Bina çakışma testi (13 Aralık'ta ortaya çıktı, 14 Aralık'ta çözüldü):** MUH–AKM ve IIBF–SUR temsilî şablonları gerçek boyutta bile üst üsteydi; 3B'de şablon 8 m açılana kadar küçülüyor (`alan/sahne3b.js: EN_KUCUK_OLCEK`, ~0,65×). Test yeşil.

- **P11:** hızlı sekme değişiminde Leaflet `_leaflet_pos` hatası (8 Aralık P8b'de `analiz.spec.js`'te de görüldü: çubuk → Harita, hemen geri Analiz; test geçiyor) (harita animasyon bitmeden kapanıyor). 8 Aralık'ta `e2e/bildirim.spec.js` Harita'da tıklayıp hemen Mantıksal'a geçerken Vite günlüğünde yakalanmamış hata olarak görüldü; test geçiyor, diğer testlerde görülmüyor.
- **P11/sonra:** katalogda kullanım sayısına tıklayınca Mantıksal'da o modeldeki cihazları vurgulama (cihaz listesine model bilgisi gerekir).
- **H4 Ayarlar:** 20:1 eşiği tek kaynaktan okunmalı — şu an uyarı/analiz kod varsayılanını (20; `alan/kapasite.py: OVERSUB_TARGET`, aşım kararı), P6a ipucu (ve uyarı mesajındaki sayı) kampüs ayarını (`KampusAyarlari.asiri_abonelik_hedefi`) okuyor; değerler eşit olduğu için bugün fark yok.
- **Fırat'ın yerine geçme (ADR-034 son adım, şimdi değil):** `firat-osm`'ye ağ kurulup doğrulandıktan ve danışman onayından sonra asıl `firat` örnek kampüsünün yerine geçer; `data/`, doğrulayıcının Fırat'a özgü beklenen değerleri, golden master ve testler o zaman güncellenir; `disa` sınırı da yazmalı (`kampus_siniri.geojson`).
- **Demo öncesi:** firat-deneme'yi yeniden içe aktar (komut "Çalıştırma"da: `ice --kampus firat-deneme ... --yeniden`); asıl firat'a dokunmaz.
- **H5:** Playwright e2e için ayrı test veritabanı (şu an geliştirme veritabanındaki firat-deneme kullanılıyor).
- K3, K4, K5, K9 için kaynak taraması (Tuğba kendisi bakacak).
- Maliyet tahmini için birim fiyatlar: kaynağı yoksa "tasarım varsayımı" olarak işaretlenecek.
- `docs/diagrams/gantt.*` yeni yol haritasına göre güncellenecek; bağlam/mimari/iş akışı PlantUML görselleri yeniden üretilecek.
