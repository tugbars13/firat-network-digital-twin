# PROJECT_SUMMARY — Kampüs Ağı Dijital İkizi

> Son güncelleme: 24 Kasım 2026 (kapsam değişikliği sonrası). Depodaki dosyalar okunarak ve testler çalıştırılarak hazırlanmıştır.
> Emin olunamayan yerler **BELİRSİZ** diye işaretlenmiştir. Proje kuralları için önce `CLAUDE.md` okunmalıdır.

---

## 1. PROJENİN AMACI

**Neyin ikizi?** Bir üniversite kampüsünün bilgi işlem **ağının** (switch'ler, Wi-Fi erişim noktaları, fiber hatlar, binalar) **sentetik** dijital ikizi ve ağ tasarım aracı. Sistem **herhangi bir üniversite kampüsü** için kullanılabilecek şekilde tasarlanmaktadır. **Fırat Üniversitesi (Elazığ) örnek kampüstür**; ikinci bir örnek kampüs eklenecektir.

- **Gerçek veri yok:** Fırat'ın gerçek ağ verisi kullanılmaz. Yalnızca fakülte adları ve bina konumları kamuya açık kaynaklardan alınmıştır (Google Haritalar, OpenStreetMap, Wikipedia). Cihazlar, IP'ler ve hatlar kurallarla üretilmiştir; arayüzde ve belgelerde "sentetik" ibaresi korunur.
- **Çözdüğü problem:** Ağ yöneticisinin kampüs ağını görsel olarak tasarlaması ve sınaması:
  - bina, cihaz ve kablo ekleyip düzenlemek;
  - değişikliği önce bir **taslakta** deneyip önce/sonra karşılaştırmak;
  - "şu cihaz ya da hat bozulursa hangi binalar etkilenir?" sorusunu cevaplamak;
  - tek hata noktalarını (SPOF) ve kapasite aşımlarını görmek;
  - **yedek hat önerisi** ve **maliyet tahmini** almak.
- **Kim kullanacak:** Tek aktör, **Ağ yöneticisi**. Kullanıcı girişi yoktur (prototip). Kullanım durumları: `docs/kullanim-durumlari.md`.
- **Kapsam dışı (gelecek çalışma):** Batfish–FRR yapılandırma analizi, telemetri/simülatör/MQTT, uyarı onaylama, geçmişi tekrar oynatma.
- **Bağlam:** Yazılım Mühendisliği bitirme projesi. Öğrenci: Tuğba Bars; danışman: Resul DAŞ. Kod dondurma 27 Aralık, teslim 31 Aralık 2026.

---

## 2. TEKNOLOJİ YIĞINI

### Şu an kullanılanlar
Kurulu sürümler `.venv` ve `frontend/node_modules` içinden okunmuştur.

| Katman | Teknoloji | Tanımlı sürüm | Kurulu sürüm |
|---|---|---|---|
| Dil | Python | — | 3.12.10 |
| Dil | JavaScript (Node) | — | Node v24.18.0 |
| API | FastAPI | `>=0.115` (`backend/requirements.txt`) | 0.162.4 |
| API sunucusu | uvicorn[standard] | `>=0.30` | 0.54.0 |
| Veri modeli | pydantic (FastAPI ile gelir) | — | 2.14.3 |
| Graf analizi | networkx | `>=3.0` | 3.7 |
| Belge görselleri | matplotlib | `>=3.7` (`requirements.txt`) | `docs/araclar/` betikleri için |
| Test | pytest, httpx | `>=8.0`, `>=0.27` | 9.2.0, 0.28.1 |
| Arayüz | React, react-dom | `^19.3.1` | 19.3.1 |
| Derleme | Vite, @vitejs/plugin-react | `^8.3.8`, `^6.3.0` | 8.3.8 |
| 2B harita | Leaflet, react-leaflet | `^1.9.4`, `^5.0.0` | 1.9.4, 5.0.0 |
| 3B görünüm | three, @react-three/fiber, @react-three/drei | `^0.187.0`, `^9.8.2`, `^10.7.9` | aynı |
| Diyagramlar | PlantUML + C4-PlantUML (`docs/diagrams/*.puml`) | — | Bu bilgisayarda kurulu değil; görseller elle üretilir |

### Planlanan (yol haritası H1–H4)
- **Veritabanı:** PostgreSQL. Kampüsler, binalar, cihazlar, bağlantılar ve taslaklar burada tutulacak; Docker ile çalışacak. Şu an tüm veri CSV/GeoJSON dosyalarında.
- **CRUD API, taslak modu, yedek hat önerisi, maliyet tahmini:** henüz yok.

### Kapsam dışı (gelecek çalışma)
- MQTT (Mosquitto), TimescaleDB, telemetri simülatörü.
- Batfish ve FRR.
- İlgili eski dosyalar `arsiv/` klasöründe.

### Simülasyon / model
- **ML modeli yok.**
- **Graf tabanlı etki analizi:** networkx `MultiGraph` üzerinde bağlı bileşen (connected component) hesabı.
- **Doğrulayıcı + mutasyon testi:** topolojinin K1–K9 kurallarına uyduğunu gösteren 22 test ve doğrulayıcının hata yakaladığını gösteren 13 hata enjeksiyonu.

---

## 3. KLASÖR VE DOSYA YAPISI

`.venv`, `node_modules`, `frontend/dist`, `__pycache__`, `.pytest_cache` ve `.git` hariç tutulmuştur.

```
firat-network-digital-twin/
├── CLAUDE.md                  # Yapay zekâ asistanı için proje bağlamı, kapsam, yol haritası ve DEĞİŞMEZ kurallar
├── README.md                  # Kısa proje tanıtımı
├── PROJECT_SUMMARY.md         # Bu dosya
├── requirements.txt           # Betikler için Python bağımlılıkları (networkx, matplotlib)
├── .gitignore                 # Kaynakça/, Claude outputs/, node_modules/, .env, OSM önbelleği vb. hariç tutar
├── Kaynakça/                  # Lisanslı makale PDF'leri — ASLA GitHub'a gönderilmez (gitignore'da)
├── data/                      # Fırat örnek kampüsünün sentetik verisi
│   ├── topoloji.csv           # 20 bina: kod, ad, tür, kat, kullanıcı, AP/switch sayısı, bölge, birincil/yedek hat, enlem/boylam
│   ├── devices.csv            # 733 cihaz (2 CORE, 3 DISTRIBUTION, 109 ACCESS, 2 SERVER_SWITCH, 617 AP)
│   ├── links.csv              # 763 bağlantı (tür, bant genişliği, fiber uzunluğu, PRIMARY/BACKUP, SRLG)
│   ├── bina_sekilleri.geojson # 3B görünüm için bina taban şekilleri ve yükseklikleri
│   ├── dogrulama_sonuclari.json # Doğrulayıcının makine-okur çıktısı (mutasyon testi okur)
│   ├── senaryo_b/             # Alternatif tasarım (CS02 Kütüphane'de) — yalnızca karşılaştırma için
│   └── _osm_ham_cache.xml, _osm_eslesme.json  # OSM önbelleği ve eşleştirme (gitignore'da, yeniden üretilebilir)
├── scripts/                   # Veri üreticileri ve doğrulayıcılar
│   ├── topoloji_uret.py       # 20 binanın listesini (konum, kat, kullanıcı) data/topoloji.csv'ye yazar
│   ├── ag_modeli_uret.py      # Binalardan cihaz ve bağlantı modelini üretir (Senaryo A ve B)
│   ├── topoloji_dogrula.py    # 22 yapısal test + arıza senaryoları + SPOF + kapasite; rapor yazar (PROJENİN KALBİ)
│   ├── mutasyon_testi.py      # Verinin kopyasına 13 bilinçli hata enjekte edip doğrulayıcının yakaladığını kanıtlar
│   ├── bina_sekilleri_uret.py # OSM'den bina poligonlarını indirip 20 binayla eşleştirir (1. aşama, internet gerekir)
│   ├── bina_sekilleri_birlestir.py # 3 OSM poligonu + 17 şablon şekilden bina_sekilleri.geojson üretir
│   └── bina_cakisma_testi.mjs # 3B'de büyütülen binaların birbirine 8 m'den fazla yaklaşmadığını test eder (Node)
├── backend/
│   ├── requirements.txt       # fastapi, uvicorn, networkx, httpx, pytest
│   ├── app/main.py            # FastAPI uygulaması (uç noktalar; veri CsvDeposu'dan, etki Ctx'ten)
│   ├── app/alan/              # Alan katmanı (saf Python): geo.py (K9 mesafe), graf.py (graph, Ctx.impact),
│   │                          #   kampus_ayarlari.py (KampusAyarlari, varsayılan = Fırat), depo_arayuzu.py (Protocol)
│   ├── app/depo/csv_deposu.py # CsvDeposu: data/ klasöründen okur (H1'de SqlDeposu gelecek)
│   └── tests/                 # test_api.py (7 API testi) + alan/ ve depo/ birim testleri (29)
├── frontend/                  # React + Vite arayüzü
│   ├── index.html, vite.config.js  # Vite girişi; /api istekleri 127.0.0.1:8000'e proxy'lenir
│   └── src/
│       ├── App.jsx            # Ana ekran: 3B/2B geçişi, yan panel, arıza senaryosu durumu
│       ├── api.js             # Backend çağrıları
│       ├── sabitler.js        # Durum renkleri, cihaz türü adları, hazır senaryolar, cephe stilleri
│       ├── geo.js             # Enlem/boylam → yerel metre dönüşümü
│       ├── Harita2B.jsx       # Leaflet haritası
│       ├── Sahne3B.jsx        # Three.js sahnesi: binalar, hatlar, kamera uçuşu, gece/gündüz, ölçekleme
│       └── 3b/                # 3B bileşenleri: Bina, Hat, Cevre, Pencereler, Etiketler, geo3d yardımcıları
├── docs/
│   ├── topoloji.md, ag_modeli.md   # Topoloji kuralları K1–K9 ve cihaz/bağlantı modeli
│   ├── dogrulama_raporu.md, mutasyon_testi.md  # OTOMATİK üretilen raporlar (elle düzenleme)
│   ├── mimari.md              # C4 bağlam ve kapsayıcı diyagramı açıklaması (hedef mimari)
│   ├── kaynaklar.md           # Kaynakça ve "tasarım varsayımı" işaretli değerler
│   ├── kullanim-durumlari.md  # Kullanım durumları (UC-01 – UC-20)
│   ├── ikinci_denetim_raporu.md, topoloji_olgunlastirma_raporu.md  # Kapsam değişikliğinden ÖNCEKİ raporlar (tarihsel)
│   ├── araclar/               # Belge görsellerini çizen betikler: gantt_ciz.py, use_case_ciz.py (uygulamanın parçası değil)
│   └── diagrams/              # use-case, bağlam, mimari, iş akışı (.puml/.png/.svg), gantt
└── arsiv/                     # Kapsam dışı kalan dosyalar (silinmedi; gelecek çalışma için saklanıyor)
    ├── scripts/               # adresleme_uret.py (Batfish–FRR), telemetri_uret.py, topoloji_harita.py
    ├── data/                  # vlans.csv, p2p_links.csv, routers.csv, ornek_telemetri.csv, telemetri_semasi.json
    ├── docs/                  # batfish_frr_hazirlik.md, telemetri_semasi.md, eski use-case.puml, topoloji-harita.png
    └── simulator/             # Boş simülatör klasörü
```

`arsiv/` içindeki betikler eski yollara göre yazıldığı için oradan doğrudan çalışmaz. Bu dosyalar yalnızca saklama ve gelecek çalışma için tutulur.

---

## 4. MİMARİ VE VERİ AKIŞI

### Veri nereden geliyor?
- **Tamamen sentetik.** Gerçek sensör, SNMP ya da gerçek cihaz yok.
- **Fırat örnek kampüsü:** Python betiklerindeki tasarım parametreleri → CSV dosyaları.
- **Bina konumu ve şekli:** kamuya açık harita verisi (OSM; bir kerelik indirilip önbelleğe alınmış).

### Şu an çalışan akış
```
scripts/topoloji_uret.py   → data/topoloji.csv
                            → scripts/ag_modeli_uret.py   → data/devices.csv, data/links.csv (+ senaryo_b/)
                            → scripts/topoloji_dogrula.py → docs/dogrulama_raporu.md, data/dogrulama_sonuclari.json
                            → scripts/mutasyon_testi.py   → docs/mutasyon_testi.md
OSM → scripts/bina_sekilleri_uret.py → scripts/bina_sekilleri_birlestir.py → data/bina_sekilleri.geojson

data/*.csv + geojson → backend/app/main.py (FastAPI, açılışta belleğe yükler; Ctx.impact ile etki hesabı)
                     → HTTP/JSON (/api/...) → Vite proxy → frontend (React)
                     → Sahne3B (Three.js) ya da Harita2B (Leaflet) → Ağ yöneticisi
Kullanıcı tıklar (cihazı arızalı yap / hattı kopar) → POST /api/senaryo → bina durumları (ayakta/kismi/cevrimdisi) → renkler güncellenir
```

- **İşleme:** Backend açılışta CSV'leri `CsvDeposu` ile okur. Etki hesabı `backend/app/alan/graf.py` içindeki `Ctx` sınıfıyla yapılır; doğrulayıcı (`scripts/topoloji_dogrula.py`) da aynı sınıfı kullandığı için arayüzdeki etki, doğrulama raporuyla birebir aynıdır.
- **Saklama:** Veritabanı yok; veri `data/` klasöründeki dosyalarda. API durumsuzdur (stateless). Arıza senaryosu yalnızca tarayıcıda (React state) tutulur.

### Hedef akış (yol haritası)
```
Ağ yöneticisi → React arayüz (düzenleme, taslak, karşılaştırma)
   → FastAPI (CRUD, doğrulama kuralları, networkx etki analizi, yedek hat önerisi, maliyet tahmini)
   → PostgreSQL (kampüsler, binalar, cihazlar, bağlantılar, taslaklar; Docker'da)
Fırat ve ikinci örnek kampüs: CSV → içe aktarma → PostgreSQL
```

### Ağ modeli özeti (Fırat örnek kampüsü)
- **Üç katman:**
  - 2 çekirdek (BIDB-CS01/02, ikisi de BIDB binasında)
  - 3 dağıtım (MUH-DS01 Batı, TEK-DS01 Orta, REK-DS01 Doğu)
  - 109 erişim switch'i, 2 sunucu switch'i, 617 AP
- **Yedekleme:** 8 bina yedek hatlı. Omurga 38 bağlantıdan oluşur: 27 bina hattı, 6 dağıtım–çekirdek, 1 çekirdek arası, 4 sunucu hattı.
- **Bina içi:** erişim switch'leri katlar arası halka oluşturur (`ACCESS_RING`, RSTP varsayımı).
- **Fiber uzunlukları** ölçüm değildir: koordinat mesafesi × 1,3 (K9).

---

## 5. ŞU ANA KADAR YAPILANLAR

### Çalışan özellikler (24 Kasım 2026'da doğrulandı)
- **Sentetik Fırat topolojisi:** 20 bina, 733 cihaz, 763 bağlantı; kurallar K1–K9.
- **Doğrulayıcı:** **22/22 yapısal test başarılı**, 25 tek hata noktası.
  - T22 (adresleme modeli) Batfish–FRR kapsam dışı kalınca kaldırıldı; numara boş bırakıldı.
  - T21 artık aktif-aktif bölüşümü doğrudan `topoloji.csv`'den denetliyor.
- **Mutasyon testi:** **13/13 hata yakalandı** (VLAN'a dayanan M13–M14 kaldırıldı).
- **Backend API:** `GET /api/saglik`, `/api/ozet`, `/api/binalar`, `/api/cihazlar?bina=&tur=`, `/api/baglantilar?hepsi=`, `/api/bina-sekilleri`, `POST /api/senaryo`. **7/7 API testi geçiyor.**
- **Frontend:**
  - Varsayılan **3B sahne**: bina şekilleri, çatı/pencere, ağaçlar, etiketler, gece/gündüz, bölgelere kamera uçuşu, binaları çakıştırmadan büyütme.
  - Alternatif **2B Leaflet haritası**.
  - Binaya tıklayınca bilgi ve cihaz listesi açılır; cihaz "Arızalı yap" ile bozulur, hatta tıklayınca hat kopar.
  - 3 hazır senaryo ve özet kartları.
- **Bina çakışma testi:** hiçbir bina çifti 8 m'den yakın değil.

### Henüz yapılmayanlar (yol haritasında)
- Veritabanı ve Docker; CRUD API; düzenleme arayüzü.
- Taslak modu, yedek hat önerisi, maliyet tahmini, ikinci örnek kampüs.
- Kodda `TODO`/`FIXME` etiketi yok.
- **Fırat'a özgü sabitler (çoklu kampüs için engel):**
  - Doğrulayıcının beklenen değerleri: `EXPECTED_RING = 108`, `OLD_FIBER_M = 13517`, T16'daki 733 cihaz.
  - `ag_modeli_uret.py` içindeki bölge → dağıtım eşlemesi.
  - `bina_sekilleri_birlestir.py` içindeki bina koduna göre şablonlar.
  - Bunlar kampüse göre hesaplanır hâle getirilmeli.
- `scripts/bina_sekilleri_uret.py` açıklamasında vazgeçilmiş "elle ölçüm" aşamasından söz ediliyor; düzeltilmeli.
- `docs/diagrams/gantt.*` eski planı gösteriyor. `docs/araclar/gantt_ciz.py` H1–H5 yol haritasına göre güncellenmeli.

### Son commit'ler
| Commit | Özet |
|---|---|
| `fcea05f` | İlk görünen sürüm: FastAPI backend, React 2B/3B arayüz, bina şekilleri; CLAUDE.md ve proje özeti |
| `b4f4721` | Kapsam dışı dosyalar `arsiv/`'e taşındı; T22 ve M13–M14 kaldırıldı, T21 topoloji.csv'ye bağlandı |
| `9c62e4b` | İş akışı ve Gantt görselleri, Kaynakça koruması |
| `9e85868` | Gantt şeması yeni tasarım |
| `f5e0805` | Bağlam ve mimari diyagramları (C4 seviye 1 ve 2) |
| `66dcf17` | İkinci teknik denetim ve danışman bilgisi |
| `638f194` | Use case diyagramı güncellendi |
| `591cbff` | Use case diyagramı eklendi |
| `ba5b780` | Kullanım durumu listesi eklendi |
| `d1bf091` | Proje iskeleti ve README oluşturuldu |

---

## 6. NASIL ÇALIŞTIRILIYOR

### Kurulum (depo kökünde)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r backend/requirements.txt
cd frontend && npm install && cd ..
```

### Veri üretimi ve doğrulama (sıra önemli)
```bash
python3 scripts/topoloji_uret.py
python3 scripts/ag_modeli_uret.py
python3 scripts/topoloji_dogrula.py     # 22 test; çıkış kodu 1 = başarısız test var
python3 scripts/mutasyon_testi.py       # 13 hata enjeksiyonu
python3 scripts/bina_sekilleri_birlestir.py   # (önce bina_sekilleri_uret.py: OSM önbelleği)
node scripts/bina_cakisma_testi.mjs
```

### Belge görselleri (isteğe bağlı)
```bash
python3 docs/araclar/gantt_ciz.py       # docs/diagrams/gantt.png/svg/pdf
python3 docs/araclar/use_case_ciz.py    # docs/diagrams/use-case.png/svg
```
`.puml` diyagramları (bağlam, mimari, iş akışı) PlantUML ile ayrıca üretilir. PlantUML bu bilgisayarda kurulu değil.

### Veritabanı (PostgreSQL, Docker) — 30 Kasım'dan beri
Docker Desktop açık olmalı. Docker komutu bulunamazsa: `export PATH="$HOME/.docker/bin:$PATH"`.
```bash
cp .env.example .env                    # bir kerelik; içindeki şifreyi değiştir (.env depoya girmez)
docker compose up -d                    # PostgreSQL 18.4; "docker compose ps" → healthy
alembic upgrade head                    # tabloları kurar (geri almak: alembic downgrade base)
python -m backend.app.servisler.aktarim_servisi ice --kampus firat --ad "Fırat Üniversitesi (örnek kampüs, sentetik veri)" --klasor data --taslak-klasoru data/senaryo_b --taslak-ad "Senaryo B: CS02 Kütüphane'de (karşılaştırma)"
                                        # Fırat'ı içe aktarır; ikinci kez çalışınca reddeder, değiştirmek için sona --yeniden
docker compose down                     # durdurur; veri kalır (silmek: docker compose down -v)
```
5432 portu doluysa `.env`'de `POSTGRES_PORT=5433` gibi başka bir port yaz; hem konteyner hem backend onu kullanır.
İçe aktarma tek işlemdir: bir satır bile hatalıysa hiçbir şey yazılmaz. API hâlâ CSV'den okur (veritabanından okuma 3 Aralık).

### Uygulama (iki ayrı terminal)
```bash
uvicorn backend.app.main:app --reload   # http://127.0.0.1:8000/docs (Swagger)
cd frontend && npm run dev              # http://localhost:5173
```

### Testler
```bash
python3 -m pytest backend/tests -q      # Docker açık: 106 passed; kapalı: 74 passed + 32 skipped (veritabanı testleri atlanır)
```

### Ortam değişkenleri
- **`.env`** (depoya girmez; örnek: `.env.example`): `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`, `TEST_POSTGRES_DB`, isteğe bağlı `DATABASE_URL`. Okuyan: `backend/app/altyapi/yapilandirma.py`.
- Tek ortam değişkeni **`DT_ROOT`** (`scripts/topoloji_dogrula.py`). Doğrulayıcıyı verinin başka bir kopyası üzerinde çalıştırmak için kullanılır; mutasyon testi bunu kullanır.

### Bilinen sorunlar
- **pytest uyarısı:** `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` Testler yine de geçiyor.
- **Çalıştırma klasörü:** backend bir Python paketi olarak (`backend.app...`) import edilir; uvicorn ve pytest **depo kökünden** çalıştırılmalı. `scripts/` altındaki betikler depo kökünü kendileri yola ekler, her klasörden çalışır.
- **OSM erişimi:** `bina_sekilleri_uret.py` OSM ana API'sini kullanıyor; ağ yoksa önbellek dosyası gerekir.
- **Docker:** Docker Desktop kurulu (29.9.3); kullanmadan önce uygulama açılmalı.

---

## 7. KRİTİK KOD PARÇALARI

### 7.1 `Ctx.impact` — arıza etki analizi (`backend/app/alan/graf.py`, `class Ctx`)
Projenin kalbi.
- Arızalı cihazları ve kopan hatları çıkarıp grafı yeniden kurar.
- Çekirdeğe ulaşabilen düğümleri bulur.
- Her bina için kaç AP ve uç cihazın erişilemez kaldığını sayar.

Hem doğrulama raporu hem API bunu kullanır. Yedek hat önerisi ve taslak karşılaştırması da bu hesabın üzerine kurulacak.
```python
def impact(self, drop_nodes=(), drop_links=()):
    g = graph(self.devices, self.links, drop_nodes, drop_links)
    reach = set()
    for c in self.cores:
        if c in g:
            reach |= nx.node_connected_component(g, c)
    per = {}
    for b in self.edge:
        aps = self.aps.get(b, [])
        ok = sum(1 for a in aps if a in reach)
        lost_dev = sum(1 for x in self.edge[b] if x not in reach)
        per[b] = dict(ap_ok=ok, ap_n=len(aps), cihaz_kayip=lost_dev)
    off = sorted(b for b, v in per.items() if v["ap_n"] and v["ap_ok"] == 0)
    part = sorted(b for b, v in per.items() if 0 < v["ap_ok"] < v["ap_n"])
    return dict(cevrimdisi=off, kismi=part, ap_kayip=..., cihaz_kayip=..., bina=per)
```
Yardımcısı `graph()`, cihazlardan ve bağlantılardan networkx `MultiGraph` kurar. Multi seçildi ki paralel yedek hatlar ayrı kenar olarak kalsın.

### 7.2 `POST /api/senaryo` (`backend/app/main.py`, `senaryo()`)
- Bilinmeyen cihaz ve hat kimliklerini 400 hatasıyla reddeder.
- `CTX.impact` çağırır ve her binaya `ayakta` / `kismi` / `cevrimdisi` durumunu atar.

Arayüzdeki bütün renkler bu cevaptan gelir.

### 7.3 `structural_tests`, `scenarios`, `spof`, `capacity_ext`, `audit2_tests`, `report` (`scripts/topoloji_dogrula.py`)
- Yapısal testleri, arıza senaryolarını, SPOF taramasını ve kapasite (20:1) değerlendirmesini çalıştırır; `docs/dogrulama_raporu.md`'yi yazar.
- Herhangi bir test başarısızsa çıkış kodu 1 olur.
- "Tasarım uyarıları" (UC-07) bu kontrollerden türetilecek.

### 7.4 `Sahne3B` ölçekleme ve `App` durum yönetimi (`frontend/src/Sahne3B.jsx`, `frontend/src/App.jsx`)
- `Sahne3B`:
  - Binaları okunabilirlik için 1,6 kata kadar büyütür.
  - `ikiBinaMesafe()` / `dikdortgenMesafe()` ile hiçbir iki binanın birbirine 8 m'den fazla yaklaşmamasını sağlar. Aynı algoritma `scripts/bina_cakisma_testi.mjs`'de bağımsız olarak test edilir.
- `App`: `arizali` ve `kopan` listeleri değişince `api.senaryo()` çağrılır.

---

## 8. SONRAKİ ADIMLAR

| Hafta | Tarih | İş |
|---|---|---|
| H1 | 26 Kasım – 2 Aralık | Veritabanı: PostgreSQL + Docker; Fırat verisinin içe aktarılması |
| H2 | 3 – 9 Aralık | CRUD API: kampüs, bina, cihaz, bağlantı ekleme/düzenleme/silme |
| H3 | 10 – 16 Aralık | Düzenleme arayüzü |
| H4 | 17 – 23 Aralık | Taslak modu (önce/sonra), yedek hat önerisi, maliyet tahmini, ikinci örnek kampüs |
| H5 | 24 – 31 Aralık | Test, bitirme raporu ve sunum. **27 Aralık kod dondurma**, **31 Aralık teslim** |

Ayrıca:
- **Fırat'a özgü sabitler:** doğrulayıcıdaki sabitler kampüse göre hesaplanır hâle getirilmeli (bkz. bölüm 5).
- **Maliyet tahmini:** birim fiyatlar gerekiyor. Kaynağı olmayan değerler `docs/kaynaklar.md`'de "tasarım varsayımı" olarak işaretlenmeli.
- **Kaynak taraması:** K3, K4, K5 ve K9 için (öğrenci kendisi bakacak).
- **Danışmanla açık kararlar:**
  - Senaryo B uygulansın mı?
  - Erişim katmanı transit olsun mu?
  - Aktif-aktif yapılandırma uygulansın mı?
  - AP düzeyinde yedeklilik kapsam dışı mı kalsın?
- **Gelecek çalışma:** Batfish–FRR, telemetri/simülatör/MQTT, uyarı onaylama, geçmişi tekrar oynatma (`arsiv/`).

### Devralan asistan için kısa uyarılar
- Gerçek veri kullanma, kaynak uydurma, "sentetik" ibaresini kaldırma.
- `Kaynakça/` asla commit edilmez. `git add .` kullanma; dosyaları adıyla ekle.
- Topolojiyi (bina kodları, 733 cihaz, 763 bağlantı) gerekçesiz değiştirme. Değişirse doğrulayıcıyı ve mutasyon testini yeniden çalıştır.
- Commit ve push'u öğrenci kendisi yapar; komutu öner ve açıkla.
- Türkçe, sade ve adım adım anlat; her değişikliğin nedenini açıkla.
