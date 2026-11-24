# PROJECT_SUMMARY — Kampüs Ağı Dijital İkizi

> Hazırlanma tarihi: 24 Kasım 2026. Bu özet depodaki dosyalar okunarak, testler çalıştırılarak hazırlandı.
> Emin olunamayan yerler **BELİRSİZ** diye işaretlendi. Proje kuralları için önce `CLAUDE.md` okunmalı.

---

## 1. PROJENİN AMACI

**Neyin ikizi?** Fırat Üniversitesi (Elazığ) kampüs bilgi işlem **ağının** (switch'ler, Wi-Fi erişim noktaları, fiber hatlar) **sentetik** dijital ikizi. Makine, üretim hattı ya da enerji sistemi değil; bir **bilgisayar ağı topolojisi**.

- **Önemli:** Gerçek ağ verisi **kullanılmaz**. Yalnızca fakülte adları ve bina konumları kamuya açık kaynaklardan alınmıştır (Google Haritalar, OpenStreetMap, Wikipedia; bkz. `scripts/topoloji_uret.py`). Cihazlar, IP'ler, hatlar, telemetri tümüyle üretilmiştir; arayüzde ve belgelerde "sentetik" ibaresi korunur.
- **Çözdüğü problem:** "Şu cihaz ya da hat bozulursa hangi binalar internetsiz kalır?" sorusunu önceden cevaplamak (arıza/etki analizi), tek hata noktalarını (SPOF) bulmak, kapasiteyi değerlendirmek, ağ durumunu 2B/3B kampüs haritasında görselleştirmek.
- **Kim kullanacak:** Bilgi işlem ağ yöneticisi/operatörü rolü (kullanım durumları: `docs/kullanim-durumlari.md`, diyagram: `docs/diagrams/use-case.png`). Pratikte bu bir **Yazılım Mühendisliği bitirme projesidir** (öğrenci: Tuğba Bars; danışman: Resul DAŞ; teslim 31 Aralık 2026).

---

## 2. TEKNOLOJİ YIĞINI

### Şu an kullanılanlar (kurulu sürümler `.venv` ve `frontend/node_modules` içinden okundu)

| Katman | Teknoloji | Tanımlı sürüm | Kurulu sürüm |
|---|---|---|---|
| Dil | Python | — | 3.12.10 |
| Dil | JavaScript (Node) | — | Node v24.18.0 |
| API | FastAPI | `>=0.115` (`backend/requirements.txt`) | 0.162.4 |
| API sunucusu | uvicorn[standard] | `>=0.30` | 0.54.0 |
| Veri modeli | pydantic (FastAPI ile gelir) | — | 2.14.3 |
| Graf analizi | networkx | `>=3.0` | 3.7 |
| Çizim (diyagram betikleri) | matplotlib | `>=3.7` (`requirements.txt`) | **`.venv` içinde kurulu değil** (bkz. bölüm 6) |
| Test | pytest, httpx | `>=8.0`, `>=0.27` | 9.2.0, 0.28.1 |
| Arayüz | React, react-dom | `^19.3.1` | 19.3.1 |
| Derleme | Vite, @vitejs/plugin-react | `^8.3.8`, `^6.3.0` | 8.3.8 |
| 2B harita | Leaflet, react-leaflet | `^1.9.4`, `^5.0.0` | 1.9.4, 5.0.0 |
| 3B görünüm | three, @react-three/fiber, @react-three/drei | `^0.187.0`, `^9.8.2`, `^10.7.9` | aynı |
| Diyagramlar | PlantUML (`docs/diagrams/*.puml`) | — | **BELİRSİZ** (nasıl render edildiği depoda yazmıyor) |

### Planlanan ama henüz olmayanlar (`docs/mimari.md`, `README.md`)
- **Veritabanı:** PostgreSQL + TimescaleDB (zaman serisi telemetri) + PostGIS (bina konumları) — **yok**. Şu an tüm veri CSV/GeoJSON dosyalarında.
- **Mesajlaşma:** MQTT (Mosquitto) — **yok**.
- **Paketleme:** Docker Compose — **yok** (Docker, geliştiricinin bilgisayarında henüz kurulu değil).
- **Ağ doğrulama araçları:** Batfish (statik yapılandırma analizi) ve FRR (yönlendirme yazılımı; OSPF, VRRP) — **yok**, yalnızca adresleme verisi hazır.

### Simülasyon / model
- **ML modeli yok.**
- **Graf tabanlı etki analizi:** networkx `MultiGraph` üzerinde bağlı bileşen (connected component) hesabı.
- **Kural tabanlı sentetik telemetri:** `scripts/telemetri_uret.py` (4 senaryo, tohumlu rastgelelik, basit yük/gecikme formülleri).
- **Doğrulayıcı + mutasyon testi:** topolojinin kurallara uyduğunu kanıtlayan 23 test ve doğrulayıcının hata yakaladığını kanıtlayan 15 hata enjeksiyonu.

---

## 3. KLASÖR VE DOSYA YAPISI

(`.venv`, `node_modules`, `frontend/dist`, `__pycache__`, `.pytest_cache`, `.git` hariç)

```
firat-network-digital-twin/
├── CLAUDE.md                  # Yapay zekâ asistanı için proje bağlamı ve DEĞİŞMEZ kurallar (önce bunu oku)
├── README.md                  # Kısa proje tanıtımı
├── PROJECT_SUMMARY.md         # Bu dosya
├── requirements.txt           # Betikler için Python bağımlılıkları (networkx, matplotlib)
├── .gitignore                 # Kaynakça/, Claude outputs/, node_modules/, .env, OSM önbelleği vb. hariç tutar
├── Kaynakça/                  # Lisanslı makale PDF'leri — ASLA GitHub'a gönderilmez (gitignore'da)
├── Claude outputs/            # Önceki asistan çıktılarının PDF/MD kopyaları (gitignore'da, depoya girmez)
├── data/                      # Bütün sentetik veri
│   ├── topoloji.csv           # 20 bina: kod, ad, tür, kat, kullanıcı, AP/switch sayısı, bölge, birincil/yedek hat, enlem/boylam
│   ├── devices.csv            # 733 cihaz (2 CORE, 3 DISTRIBUTION, 109 ACCESS, 2 SERVER_SWITCH, 617 AP)
│   ├── links.csv              # 763 bağlantı (tür, bant genişliği, fiber uzunluğu, PRIMARY/BACKUP, SRLG)
│   ├── vlans.csv              # Bina VLAN'ları ve alt ağları (Batfish–FRR hazırlığı)
│   ├── p2p_links.csv          # Omurga /31 noktadan noktaya adresleri
│   ├── routers.csv            # Katman 3 cihazlar, loopback, OSPF bilgisi
│   ├── ornek_telemetri.csv    # 4 senaryoda omurga arayüzleri için örnek telemetri (777 satır)
│   ├── telemetri_semasi.json  # Telemetri alan şeması
│   ├── dogrulama_sonuclari.json # Doğrulayıcının makine-okur çıktısı
│   ├── bina_sekilleri.geojson # 3B görünüm için bina taban şekilleri ve yükseklikleri
│   ├── senaryo_b/             # Alternatif tasarım (CS02 Kütüphane'de) — yalnızca karşılaştırma için
│   ├── _osm_ham_cache.xml     # OSM indirme önbelleği (gitignore'da, yeniden üretilebilir)
│   └── _osm_eslesme.json      # OSM–bina eşleştirme ara çıktısı (gitignore'da)
├── scripts/                   # Veri üreticileri, doğrulayıcılar, diyagram çizicileri
│   ├── topoloji_uret.py       # 20 binanın listesini (konum, kat, kullanıcı) data/topoloji.csv'ye yazar
│   ├── ag_modeli_uret.py      # Binalardan cihaz ve bağlantı modelini üretir (Senaryo A ve B)
│   ├── adresleme_uret.py      # VLAN, /31 hat ve OSPF yönlendirici verisini üretir
│   ├── topoloji_dogrula.py    # 23 yapısal test + arıza senaryoları + SPOF + kapasite; rapor yazar (PROJENİN KALBİ)
│   ├── mutasyon_testi.py      # Verinin kopyasına 15 bilinçli hata enjekte edip doğrulayıcının yakaladığını kanıtlar
│   ├── telemetri_uret.py      # Sentetik telemetri üreticisi (uret() fonksiyonu simülatörden çağrılacak)
│   ├── bina_sekilleri_uret.py # OSM'den bina poligonlarını indirip 20 binayla eşleştirir (1. aşama)
│   ├── bina_sekilleri_birlestir.py # 3 OSM poligonu + 17 şablon şekilden bina_sekilleri.geojson üretir
│   ├── bina_cakisma_testi.mjs # 3B'de büyütülen binaların birbirine 8 m'den fazla yaklaşmadığını test eder (Node)
│   ├── topoloji_harita.py     # Statik topoloji haritası PNG'si çizer (docs/diagrams/topoloji-harita.png)
│   ├── gantt_ciz.py           # Proje zaman planını (Gantt) çizer
│   └── use_case_ciz.py        # UML use case diyagramını çizer
├── backend/
│   ├── requirements.txt       # fastapi, uvicorn, networkx, httpx, pytest
│   ├── app/main.py            # FastAPI uygulaması (tüm uç noktalar tek dosyada)
│   └── tests/test_api.py      # 7 API testi
├── frontend/                  # React + Vite arayüzü
│   ├── index.html, vite.config.js  # Vite girişi; /api istekleri 127.0.0.1:8000'e proxy'lenir
│   └── src/
│       ├── main.jsx           # React kökü
│       ├── App.jsx            # Ana ekran: 3B/2B geçişi, yan panel, arıza senaryosu durumu
│       ├── api.js             # Backend çağrıları (binalar, cihazlar, bağlantılar, bina-sekilleri, senaryo)
│       ├── sabitler.js        # Durum renkleri, cihaz türü adları, hazır senaryolar, cephe stilleri
│       ├── geo.js             # Enlem/boylam → yerel metre dönüşümü
│       ├── Harita2B.jsx       # Leaflet haritası: binalar, omurga hatları, tıklayarak hat koparma
│       ├── Sahne3B.jsx        # Three.js sahnesi: binalar, hatlar, kamera uçuşu, gece/gündüz, ölçekleme
│       ├── styles.css         # Arayüz stilleri
│       └── 3b/                # 3B bileşenleri: Bina (çatı, giriş), Hat, Cevre (ağaçlar), Pencereler, Etiketler, geo3d yardımcıları
├── simulator/                 # Telemetri simülatörü — BOŞ (yalnızca .gitkeep)
└── docs/
    ├── topoloji.md            # Topoloji kuralları K1–K9 ve gerekçeleri
    ├── ag_modeli.md           # Cihaz/bağlantı modeli açıklaması
    ├── dogrulama_raporu.md    # Doğrulayıcının OTOMATİK ürettiği rapor (elle düzenleme)
    ├── mutasyon_testi.md      # Mutasyon testinin OTOMATİK raporu
    ├── telemetri_semasi.md    # Telemetri alanları, senaryolar, sınırlılıklar
    ├── batfish_frr_hazirlik.md # Adresleme/OSPF tasarımı ve Batfish–FRR sonraki adımları
    ├── mimari.md              # C4 bağlam ve kapsayıcı diyagramı açıklaması (hedef mimari)
    ├── kaynaklar.md           # Kaynakça ve "tasarım varsayımı" işaretli değerler
    ├── kullanim-durumlari.md  # Kullanım durumları (UC-xx)
    ├── ikinci_denetim_raporu.md, topoloji_olgunlastirma_raporu.md # Teknik denetim/iyileştirme raporları
    └── diagrams/              # use-case, bağlam, mimari, iş akışı (.puml/.png/.svg), gantt, topoloji-harita
```

---

## 4. MİMARİ VE VERİ AKIŞI

### Veri nereden geliyor?
**Tamamen simüle/sentetik.** Gerçek sensör, SNMP, gerçek cihaz yok. Kaynak zinciri: Python betiklerinin içindeki tasarım parametreleri → CSV dosyaları. Bina konumu ve şekli için kamuya açık harita verisi (OSM, bir kereliğine indirilip önbelleğe alınmış).

### Şu an çalışan akış

```
scripts/topoloji_uret.py   → data/topoloji.csv
                            → scripts/ag_modeli_uret.py   → data/devices.csv, data/links.csv (+ senaryo_b/)
                            → scripts/adresleme_uret.py   → data/vlans.csv, p2p_links.csv, routers.csv
                            → scripts/topoloji_dogrula.py → docs/dogrulama_raporu.md, data/dogrulama_sonuclari.json
                            → scripts/mutasyon_testi.py   → docs/mutasyon_testi.md
                            → scripts/telemetri_uret.py   → data/ornek_telemetri.csv   (şu an arayüze BAĞLI DEĞİL)
OSM → scripts/bina_sekilleri_uret.py → scripts/bina_sekilleri_birlestir.py → data/bina_sekilleri.geojson

data/*.csv + geojson → backend/app/main.py (FastAPI, açılışta belleğe yükler; Ctx.impact ile etki hesabı)
                     → HTTP/JSON (/api/...) → Vite proxy → frontend (React)
                     → Sahne3B (Three.js) ya da Harita2B (Leaflet) → kullanıcı
Kullanıcı tıklar (cihazı arızalı yap / hattı kopar) → POST /api/senaryo → bina durumları (ayakta/kismi/cevrimdisi) → renkler güncellenir
```

- **İşleme:** Backend açılışta CSV'leri okur, `scripts/topoloji_dogrula.py` içindeki `load()` ve `Ctx` sınıfını **doğrudan import eder** (`sys.path` ekleyerek). Böylece arayüzün gösterdiği etki, doğrulama raporuyla birebir aynıdır.
- **Saklama:** Veritabanı yok; dosyalar (`data/`). API durumsuzdur (stateless), arıza senaryosu durumu yalnızca tarayıcıda (React state) tutulur.
- **Görselleştirme:** Varsayılan 3B görünüm (react-three-fiber), alternatif 2B Leaflet haritası.

### Hedef akış (planlı, henüz yok — `docs/mimari.md`)
```
Telemetri simülatörü (simulator/, telemetri_uret.uret() kullanacak) → MQTT (Mosquitto) → FastAPI
→ PostgreSQL/TimescaleDB/PostGIS → FastAPI (networkx etki analizi, uyarılar) → React + Three.js
Hepsi Docker Compose ile. Ek olarak: adresleme verisi → FRR yapılandırması → Batfish analizi.
```

### Ağ modeli özeti (sentetik)
- Üç katman: 2 çekirdek (BIDB-CS01/02, ikisi de BIDB binasında), 3 dağıtım (MUH-DS01 Batı, TEK-DS01 Orta, REK-DS01 Doğu), 109 erişim switch'i, 2 sunucu switch'i, 617 AP.
- 8 bina yedek hatlı (REK, MUH, EGT, IIBF, TEK, KUT, YEM, TIP). Omurga = 38 bağlantı (27 bina hattı + 6 dağıtım–çekirdek + 1 çekirdek arası + 4 sunucu hattı).
- Bina içi erişim switch'leri katlar arası halka (`ACCESS_RING`, RSTP varsayımı).
- Fiber uzunlukları ölçüm değil: koordinat mesafesi × 1,3 (kural K9).

---

## 5. ŞU ANA KADAR YAPILANLAR

### Çalışan özellikler (24 Kasım 2026'da çalıştırılarak doğrulandı)
- **Sentetik topoloji:** 20 bina, 733 cihaz, 763 bağlantı; kurallar K1–K9 (`docs/topoloji.md`).
- **Doğrulayıcı:** `topoloji_dogrula.py` → **23/23 yapısal test başarılı**, 25 tek hata noktası (SPOF) raporlanıyor (geçici kopyada çalıştırıldı, çıkış kodu 0).
- **Mutasyon testi:** 15 hata enjeksiyonu (raporu `docs/mutasyon_testi.md`; bu oturumda yeniden çalıştırılmadı).
- **Adresleme modeli:** VLAN, /31 P2P, OSPF yönlendirici tabloları hazır (yapılandırma dosyası henüz üretilmiyor).
- **Örnek telemetri:** 4 senaryo (`normal`, `yogun`, `hat_kopmasi`, `cihaz_arizasi`) için omurga arayüzlerinde gecikme, bant kullanımı, paket kaybı, CPU, bellek, hat durumu.
- **Backend API** (`backend/app/main.py`): `GET /api/saglik`, `/api/ozet`, `/api/binalar`, `/api/cihazlar?bina=&tur=`, `/api/baglantilar?hepsi=`, `/api/bina-sekilleri`, `POST /api/senaryo`. **7/7 pytest testi geçiyor.**
- **Frontend:** 3B kampüs sahnesi (bina şekilleri, çatılar, pencereler, ağaçlar, etiketler, gece/gündüz, bölgelere kamera uçuşu, binaları çakıştırmadan büyütme) + 2B Leaflet haritası; binaya tıklayınca bilgi ve cihaz listesi; cihazı "Arızalı yap"; hatta tıklayarak koparma; 3 hazır senaryo; özet kartları (çevrimdışı bina, kısmi bina, kaybedilen AP).
- **Bina çakışma testi:** `node scripts/bina_cakisma_testi.mjs` → "TAMAM: hiçbir çift 8 m eşiğinin altında değil" (en yakın çift KUT–YEM, tam 8,0 m).
- **Belgeler/diyagramlar:** kullanım durumları, use case, C4 bağlam ve mimari, iş akışı, Gantt, iki teknik denetim raporu.

### Yarım kalan / eksik kısımlar
- Kodda **hiç `TODO`/`FIXME`/`XXX`/`HACK` etiketi yok** (`scripts`, `backend`, `frontend/src`, `simulator` tarandı). Eksikler belgelerde yazılı:
  - `simulator/` klasörü **boş** (yalnızca `.gitkeep`).
  - MQTT, veritabanı, Docker Compose **yok**.
  - Telemetri arayüze ve API'ye **bağlı değil**; Wi-Fi istemci sayısı alanı şemada yok; AP ve bina içi bağlantılar için telemetri yok (`docs/telemetri_semasi.md` bölüm 4).
  - FRR yapılandırma üreticisi, Batfish analizi, Containerlab deneyi **yapılmadı** (`docs/batfish_frr_hazirlik.md` bölüm 8).
  - Uyarı (alarm) mekanizması ve kapasite senaryoları arayüzde **yok**.
  - `CLAUDE.md` içindeki "Mevcut durum (11 Kasım)" bölümü **güncel değil**: frontend'i yalnızca Leaflet olarak anlatıyor, oysa artık 3B sahne (Three.js) ve `/api/bina-sekilleri` de var.
  - `scripts/bina_sekilleri_uret.py` docstring'i (satır ~8–9) "2. aşamada elle ölçüme (`data/bina_olculeri.csv`) devredilir" diyor; `scripts/bina_sekilleri_birlestir.py` docstring'i ise bu aşamadan vazgeçildiğini ve dosyanın artık olmadığını söylüyor → eski docstring **güncellenmeli**.
  - `scripts/gantt_ciz.py:22` içinde `TODAY = date(2026, 11, 12)` sabit yazılmış; Gantt'taki "bugün" çizgisi elle güncelleniyor.

### Commit edilmemiş değişiklikler (çalışma ağacında)
- Değişmiş: `.gitignore`, `docs/diagrams/gantt.*`, `docs/kullanim-durumlari.md`, `scripts/gantt_ciz.py`.
- Hiç commit edilmemiş (yeni): `CLAUDE.md`, **bütün `backend/app/` ve `backend/tests/`**, **bütün `frontend/src/`** ve frontend yapılandırması, `data/bina_sekilleri.geojson`, `scripts/bina_*`. Yani son çalışan uygulama henüz Git geçmişinde değil.

### Git geçmişi (toplam 10 commit, hepsi `main`)
| Commit | Özet |
|---|---|
| `9c62e4b` | İş akışı ve Gantt görselleri, Kaynakça koruması (.gitignore) |
| `9e85868` | Gantt şeması yeni tasarım |
| `f5e0805` | Bağlam ve mimari diyagramları (C4 seviye 1 ve 2) |
| `66dcf17` | İkinci teknik denetim ve danışman bilgisi |
| `638f194` | Use case diyagramı güncellendi |
| `591cbff` | Use case diyagramı eklendi |
| `ba5b780` | Kullanım durumu listesi eklendi |
| `d1bf091` | Proje iskeleti ve README oluşturuldu |
| `e9f0d2a` | README güncellendi (proje ayrıntıları ve yapı) |
| `9595ff9` | Initial commit |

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
python3 scripts/adresleme_uret.py
python3 scripts/topoloji_dogrula.py     # 23 test; çıkış kodu 1 = başarısız test var
python3 scripts/mutasyon_testi.py       # 15 hata enjeksiyonu
python3 scripts/telemetri_uret.py
python3 scripts/bina_sekilleri_birlestir.py   # bina_sekilleri.geojson (bina_sekilleri_uret.py önce, OSM önbelleği için)
node scripts/bina_cakisma_testi.mjs
python3 scripts/topoloji_harita.py
python3 scripts/gantt_ciz.py
```

### Uygulama (iki ayrı terminal)
```bash
uvicorn backend.app.main:app --reload   # http://127.0.0.1:8000/docs (Swagger)
cd frontend && npm run dev              # http://localhost:5173
```

### Testler
```bash
python3 -m pytest backend/tests -q      # 7 passed
```

### Ortam değişkenleri
- **`.env` dosyası yok**, gizli anahtar/şifre kullanılmıyor.
- Tek ortam değişkeni: **`DT_ROOT`** (`scripts/topoloji_dogrula.py`) — doğrulayıcıyı verinin başka bir kopyası üzerinde çalıştırmak için; mutasyon testi bunu kullanır. Dikkat: doğrulayıcı raporu `DT_ROOT/docs/` altına yazar.

### Bilinen sorunlar
- **matplotlib `.venv` içinde kurulu değil** (`pip show matplotlib` → bulunamadı), oysa `requirements.txt`'de var. `gantt_ciz.py`, `topoloji_harita.py`, `use_case_ciz.py` venv içinde çalıştırılırsa hata verir. Diyagramların hangi Python ile üretildiği **BELİRSİZ** (muhtemelen sistem Python'u). Çözüm: `pip install -r requirements.txt`.
- pytest uyarısı: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` Testler yine de geçiyor.
- Backend, `scripts/` klasörünü `sys.path`'e ekleyerek import ediyor; uvicorn **depo kökünden** çalıştırılmalı (`backend.app.main:app`).
- `bina_sekilleri_uret.py` OSM ana API'sini kullanıyor (Overpass "bu ağda engelli" diye not düşülmüş); ağ yoksa önbellek dosyası gerekir.
- Backend çalışmıyorsa frontend "Backend'e ulaşılamadı…" mesajı gösterir.
- Docker henüz kurulu değil; Compose aşamasında adım adım kurulacak.

---

## 7. KRİTİK KOD PARÇALARI

### 7.1 `Ctx.impact` — arıza etki analizi (`scripts/topoloji_dogrula.py:76`)
Projenin kalbi. Arızalı cihazları ve kopan hatları çıkarıp grafı yeniden kurar; çekirdeğe ulaşabilen düğümleri bulur; her bina için kaç AP ve uç cihazın erişilemez kaldığını sayar. Hem doğrulama raporu hem API bunu kullanır.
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
Yardımcısı `graph()` (`:48`): cihazlardan ve bağlantılardan networkx `MultiGraph` kurar (paralel yedek hatlar ayrı kenar olarak kalsın diye Multi).

### 7.2 `POST /api/senaryo` (`backend/app/main.py`, `senaryo()`)
Bilinmeyen cihaz/hat kimliklerini 400 ile reddeder, `CTX.impact` çağırır, her binaya `ayakta` / `kismi` / `cevrimdisi` durumunu atar. Arayüzdeki bütün renkler bu cevaptan gelir.

### 7.3 `structural_tests`, `scenarios`, `spof`, `report` (`scripts/topoloji_dogrula.py:116, 205, 266, 705`)
23 yapısal testi (sayılar, katman kuralları, yedeklilik, adresleme tutarlılığı vb.), arıza senaryolarını, tek hata noktası taramasını ve kapasite (20:1 oversubscription) değerlendirmesini çalıştırıp `docs/dogrulama_raporu.md`'yi yazar. Herhangi bir yapısal test başarısızsa çıkış kodu 1.

### 7.4 `uret(senaryo, zaman, seed=42)` (`scripts/telemetri_uret.py:48`)
Simülatörün çekirdeği olacak. Senaryoya göre arızalı cihazı/kopuk hattı belirler, her bina için birincil hat çalışmıyorsa yedeğe geçirir, hat yükünü toplar ve omurga arayüzleri için telemetri kaydı döndürür. Tohum `seed-senaryo-zaman` olduğu için aynı girdiler aynı çıktıyı verir (tekrarlanabilir).

### 7.5 `Sahne3B` ölçekleme ve `App` durum yönetimi (`frontend/src/Sahne3B.jsx`, `frontend/src/App.jsx`)
- `Sahne3B`: binaları okunabilirlik için 1,6 kata kadar büyütür, ama `ikiBinaMesafe()` / `dikdortgenMesafe()` ile hiçbir iki binanın 8 m'den fazla yaklaşmamasını sağlar (aynı algoritma `scripts/bina_cakisma_testi.mjs`'de bağımsız olarak test edilir). `KameraUcusu` seçime yumuşak kamera geçişi yapar.
- `App`: `arizali` ve `kopan` listeleri değişince `api.senaryo()` çağrılır; `durum(kod)` fonksiyonu 2B ve 3B görünüme ortak verilir.

---

## 8. SONRAKİ ADIMLAR

Gantt (`scripts/gantt_ciz.py`), `CLAUDE.md` ve belgelerden:

1. **İlk görünen sürüm** (kilometre taşı 22 Kasım — tarih geçti; harita + arıza senaryosu büyük ölçüde hazır, cilalanması ve **commit edilmesi** gerekiyor).
2. **Backend ve telemetri simülatörü** (16–29 Kasım): `simulator/` içinde `telemetri_uret.uret()` kullanan sürekli üretici, MQTT (Mosquitto), PostgreSQL/TimescaleDB/PostGIS, Docker Compose.
3. **Web arayüzü ve 3B görünüm** (16 Kasım – 13 Aralık): canlı telemetri gösterimi, cihaz detay görünümü (README kapsamında var).
4. **Senaryolar ve uyarılar** (30 Kasım – 13 Aralık): arıza ve kapasite senaryoları, eşik tabanlı uyarılar.
5. **Batfish–FRR deneyleri** (7–20 Aralık): `frr.conf` üreten betik, Batfish ile erişilebilirlik/OSPF komşuluk/`differentialReachability` analizi, Containerlab ile yakınsama ve VRRP deneyi.
6. **Test, entegrasyon, bitirme raporu ve sunum** (14–31 Aralık); teslim 31 Aralık 2026.
7. Telemetriye Wi-Fi istemci sayısı (bina doluluk modeli) ve AP/bina içi bağlantıların eklenmesi.
8. **Danışmanla açık kararlar** (`docs/ikinci_denetim_raporu.md` bölüm 10): Senaryo B uygulansın mı; erişim katmanı transit olsun mu; aktif-aktif yapılandırma (yedeksiz ve 20:1'i aşan SAG, FEN, ITB için ne yapılacak); AP düzeyinde yedeklilik kapsam dışı mı.
9. **Kaynak taraması:** K3, K4, K5, K9 kuralları için kaynak bulunacak (öğrenci kendisi bakacak); kaynağı olmayan değerler `docs/kaynaklar.md`'de "tasarım varsayımı" olarak işaretli kalmalı.

### Devralan asistan için kısa uyarılar
- Gerçek veri kullanma, kaynak uydurma, "sentetik" ibaresini kaldırma.
- `Kaynakça/` asla commit edilmez; `git add .` kullanma, dosyaları adıyla ekle.
- Topolojiyi (bina kodları, 733 cihaz, 763 bağlantı) gerekçesiz değiştirme; değişirse doğrulayıcı ve mutasyon testini yeniden çalıştır.
- Commit/push'u öğrenci kendisi yapar; komutu öner ve açıkla.
- Türkçe, sade ve adım adım anlat; her değişikliğin nedenini açıkla.
