# Genelleştirme Planı: Her Kampüs İçin Düzenlenebilir Ağ İkizi

> **Durum:** Plan (24 Kasım 2026; 29 Kasım 2026'da `CLAUDE.md`'ye uyduruldu: katmanlı backend, üç görünüm, mantıksal topoloji ekranı). Henüz kod yazılmadı. Kapsam ve H1–H5 yol haritası `CLAUDE.md`'den alınmıştır. Kararların gerekçeleri: `docs/mimari_kararlar.md` (ADR).
>
> **Verilen kararlar (24 Kasım 2026):**
> 1. **ORM:** SQLModel.
> 2. **Senaryo B:** veritabanında Fırat kampüsüne bağlı bir **taslak** olarak tutulur. `data/senaryo_b/` CSV'leri regresyon testleri (T19, T23, M15) için olduğu gibi kalır.
> 3. **Fiyatlar:** Türk lirası (TL). Her fiyat "Kasım 2026 tasarım varsayımı" olarak işaretlenir; kaynak bulunursa eklenir.
> 4. **İkinci kampüs:** kurgusal ad ve konum (bölüm 9).
> 5. **Düzenleme üç görünümde, farklı ölçüde** (29 Kasım'da güncellendi; ilk hâli "yalnız 2B, 3B salt görüntüleme"): asıl düzenleme mantıksal topoloji ekranında (React Flow); haritada bina ekleme; 3B'de yan panelden form ile basit cihaz ekleme (bölüm 6, ADR-012, ADR-013).
> 6. **Port:** dolu porta yeni kablo HATA (kayıt reddedilir); içe aktarılan veride port aşımı UYARI (bölüm 5).
> 7. **Bina silme:** içinde cihaz olan bina silinirken önce onay istenir; onaylanınca cihaz ve bağlantılarıyla birlikte silinir (bölüm 5–6).
> 8. **Yedek hat hedefleri:** şimdilik yalnız dağıtım ya da çekirdek switch'i; başka binanın switch'i (erişim katmanı transit) danışmana sorulacak (bölüm 8).
> 9. **Eski API adresleri** (`/api/binalar` vb.) H3 sonunda, 16 Aralık'ta kaldırılır (bölüm 5).
> 10. **Adreslerde kampüs kodu** kullanılır: `/api/kampusler/firat/...` (bölüm 3, 5).
>
> Bütün veriler sentetiktir; Fırat Üniversitesi **örnek kampüstür**. Bu plandaki fiyatlar, kampüsler ve sayılar da sentetiktir.

## 0. Özet: ne yapacağız, hangi sırayla?

1. **Önce taşı, sonra değiştir.** Analiz kodu (`load`, `graph`, `Ctx`) katmanlı yapının `backend/app/alan/` paketine taşınır (bölüm 2). Fırat'a özel sabitler bir `KampusAyarlari` nesnesine çekilir. Bu adımda hiçbir sonuç değişmemelidir. Kanıt: doğrulama raporu satırı satırına aynı kalır, 22/22 ve 13/13 korunur.
2. **Sonra veritabanı.** PostgreSQL (Docker) kurulur, Fırat CSV'leri **kayıpsız** aktarılır. Veritabanından geri dışa aktarılan CSV'lerle doğrulayıcı yine 22/22 ve 13/13 verir.
3. **Sonra yazma.** Ekleme/düzenleme/silme API'si gelir; her değişiklikten sonra kurallar ve uyarılar yeniden hesaplanır.
4. **Sonra arayüz, taslak, öneri, maliyet, ikinci kampüs.**

Temel ilke: **Fırat, regresyon güvencesidir.** Fırat'a özel sayılar (733 cihaz, 108 halka, 13.517 m) silinmez. Yalnızca "her kampüse uygulanan kural" olmaktan çıkarılıp "Fırat örnek verisinin değişmediğini kanıtlayan test" hâline getirilir.

---

## 1. Koda gömülü Fırat'a özel değerler ve çözümleri

Çözüm türleri:
- **AYAR:** kampüs ayarı olur (`KampusAyarlari`); Fırat'ın değeri varsayılan olarak kalır.
- **VERİ:** veriden hesaplanır (örneğin "çekirdek switch'lerin bulunduğu bina" = veri merkezi).
- **REG:** Fırat'a özel regresyon testi olarak kalır; yalnızca Fırat verisinde çalışır.
- **KALIR:** Fırat'ın kendi üretici betiğinde kalır. Bu betikler Fırat örnek verisini üretir; genelleştirilmez.

### 1.1 `scripts/topoloji_dogrula.py` (doğrulayıcı, projenin kalbi)

| Satır | Değer | Ne için kullanılıyor | Çözüm |
|---|---|---|---|
| 25 | `ROOT` + `DT_ROOT` | Veri klasörü | Taşınınca `load(klasor)` parametresi olur; `DT_ROOT` betikte kalır (mutasyon testi kullanıyor) |
| 28 | `OVERSUB_TARGET = 20` | 20:1 eşiği | AYAR (kaynak: Cisco 2013) |
| 29–33 | 1 Gbps uç port, 2 / 5 Mbps trafik, 10 / 40 Gbps hat | Kapasite hesabı | AYAR. Hat hızları ileride `baglanti.hiz_gbps` alanından okunur (VERİ) |
| 34 | `STUDENT_SHARE = 0.85` | Aktif-aktif bölüşüm (T21) | AYAR |
| 35 | `EXPECTED_RING = 108` | T17 toplam halka sayısı | REG. Bina başına halka biçimi kontrolü (satır 556) genel kural olarak kalır |
| 36 | `OLD_FIBER_M = 13517` | T20 tarihsel toplam | REG |
| 152 | `"BIDB-CS01 ↔ BIDB-CS02"` | T10 açıklama metni | VERİ (çekirdek cihaz kodları veriden yazılır) |
| 165–166 | 0,6 · 1,2 · 25 · 0,15 · 1,2 · 48 | K1–K5 katsayıları (T12) | AYAR (kampüsün kural katsayıları) |
| 171 | `kod != "BIDB"` | Toplamlardan veri merkezini hariç tutma | VERİ (veri merkezi = çekirdek cihazların binası) |
| 175 | `(20900, 611, 21020, 617)` | T13 toplamları | REG |
| 178 | `from ag_modeli_uret import mesafe` | K9 mesafe hesabı | `alan/geo.py`'ye taşınır; 1,3 katsayısı AYAR |
| 351–361, 373, 383 | `BIDB`, `BIDB-SS01`, `BIDB-CS01/02` | Bina başına yedeklilik testleri | VERİ (veri merkezi binası, sunucu switch'leri ve çekirdekler veriden bulunur) |
| 393–395 | `"BIDB"`, `"KUT"`, `{"BIDB-CS01","BIDB-CS02"}` | Fiziksel ortak arıza olayları | BIDB ve çekirdekler → VERİ; KUT (Senaryo B) → REG |
| 396–399 | `("MUH","TEK","REK")`, `"SRLG-BIDB-KUT"` | Dağıtım–BIDB güzergâh kesintileri | VERİ (dağıtım switch'leri ve SRLG grupları veriden). BIDB–KUT → REG |
| 445, 467 | `"BIDB"` | Sunucu switch kaybı, kapasite tablosu | VERİ |
| 533–538 | T16 `exp = 2/3/109/2/617`, `BIDB` | Cihaz türü sayıları | İkiye bölünür: "sunucu switch'i veri merkezinde ve iki çekirdeğe bağlı" genel kural (VERİ); sayılar REG |
| 573 | T18 `len(hatdag) == 8`, `{"BIDB"}` | Yedekli bina sayısı | "K7 kuralı ile yedek hatlar uyumlu" genel kural; `8` REG |
| 581–584 | T19 `BIDB`, `KUT` | Senaryo A/B fiziksel karşılaştırma | REG (Senaryo B Fırat'a özgü) |
| 661 | T23 `moved == ["BIDB-CS02"]` | Senaryo B envanteri | REG |
| 862 | `load("data/senaryo_b")` | Senaryo B yükleme | REG (yalnızca Fırat çalıştırmasında) |

### 1.2 Veri üreticileri (Fırat örnek verisini üretenler)

| Dosya:satır | Değer | Çözüm |
|---|---|---|
| `topoloji_uret.py:5–24` | 20 binanın adı, kodu, konumu, kullanıcısı | KALIR (Fırat örnek verisi) |
| `topoloji_uret.py:27` | Bölge sınırları: boylam 39,192 / 39,199 | KALIR. Genel sistemde bölge binanın kendi alanıdır (`bina.bolge`) |
| `topoloji_uret.py:28–30` | Yerleşke adları, bölge → dağıtım, yedek yönü | KALIR. Genel üreticide (bölüm 9) kampüs tanım dosyasından okunur |
| `topoloji_uret.py:36`, `ag_modeli_uret.py:168` | Güzergâh katsayısı 1,3 (K9) | AYAR (`guzergah_katsayisi`) |
| `topoloji_uret.py:41–45` | K1–K5 katsayıları | AYAR |
| `topoloji_uret.py:49` | Yedek hat eşiği 1.500 kullanıcı (K7) | AYAR (`yedek_hat_esigi`) |
| `ag_modeli_uret.py:20–21` | `CORE_DEVICES`, `DIST_BY_REGION` | KALIR (Fırat); genel üreticide parametre |
| `ag_modeli_uret.py:22–28` | Hat hızları, AP port hızı, çift bağlantı | Katalog ve kablo türü tablolarına (bölüm 3) |
| `ag_modeli_uret.py:30` | Senaryo B: CS02 → KUT | REG |
| `ag_modeli_uret.py:33–35` | Yönetim IP şeması (`10.0.0.0/24`, `10.1.{b}`, `10.2.{b}`) | AYAR (`yonetim_ip_sablonu`); yeni cihaza IP otomatik verilir |

### 1.3 Backend

| Dosya:satır | Değer | Çözüm |
|---|---|---|
| `backend/app/main.py:22` | `sys.path.insert(... "scripts")` | Kalkar (bölüm 2) |
| `backend/app/main.py:34–35` | Açılışta tek kampüs yüklenir (`BLD, DEVICES, LINKS`, `CTX`) | Her istekte `kampus_id` ile veritabanından (önbellekli) |
| `backend/app/main.py:89, 102` | Açıklamada "763", örnekte `TEK-DS01` | Genel metin; örnekler Fırat olarak kalabilir |
| `backend/tests/test_api.py:15–41` | 20/733/763, koordinat aralığı, 8 yedek, 38 omurga, TEK-DS01 | REG: `tests/firat/` altına taşınır; genel API testleri ayrıca yazılır |

### 1.4 Frontend

| Dosya:satır | Değer | Çözüm |
|---|---|---|
| `Harita2B.jsx:5` | `MERKEZ = [38.6775, 39.1965]` | AYAR (`kampus.merkez_enlem/boylam`, `varsayilan_zoom`) |
| `Harita2B.jsx:61` | `b.kod === 'BIDB'` rengi | VERİ (çekirdek barındıran bina) |
| `geo.js:1` | "Orijin BIDB" | Yorum; orijin = kampüs merkezi |
| `Sahne3B.jsx:23–28` | `BOLGE_KODLARI`, `BOLGE_ETIKET` (REK/MERKEZ/MUH) | VERİ (`bina.bolge` ve `bina.yerleske` alanlarından gruplanır) |
| `Sahne3B.jsx:119` | Açılış görünümü `'REK'` | AYAR (`acilis_bolgesi`, yoksa "Tüm kampüs") |
| `Sahne3B.jsx:122` | Sahne merkezi `BIDB` | AYAR / VERİ (kampüs merkezi) |
| `Sahne3B.jsx:199` | `BIDB` ve `KUT` düz çatı | VERİ (`bina.sekil` içinde çatı türü) |
| `Sahne3B.jsx:266–268, 377, 392–393` | Bölge düğmeleri ve lejant | VERİ |
| `3b/Bina.jsx:112, 213` | `BIDB` soğutma üniteleri ve vurgu | VERİ (bina türü "Veri merkezi") |
| `sabitler.js:14` | `OMURGA_BINA` (BIDB/MUH/TEK/REK) | VERİ (çekirdek ya da dağıtım switch'i barındıran binalar) |
| `sabitler.js:31–35` | Hazır senaryolar (TEK-DS01, MUH-DS01, iki çekirdek) | VERİ (her dağıtım switch'i için ve "bütün çekirdekler" için otomatik üretilir) |
| `App.jsx:132` | Altbilgide "Fırat Üniversitesi" | Kampüse göre: "Bütün veriler sentetiktir." Fırat'ta ek cümle korunur |

### 1.5 Bina şekilleri ve testleri

| Dosya:satır | Değer | Çözüm |
|---|---|---|
| `bina_sekilleri_uret.py:28` | OSM `BBOX` | VERİ (binaların sınır kutusu + pay) |
| `bina_sekilleri_birlestir.py:29` | `KABUL_OSM = {"KUT","EGT","TEK"}` | `bina.sekil_kaynagi` alanı |
| `bina_sekilleri_birlestir.py:32–38` | Bina koduna göre şablon (`REK: T`, ...) | `bina.sekil` alanı; yeni binada varsayılan `BASIT` + `boyutlar()` |
| `bina_cakisma_testi.mjs:75` | Merkez `BIDB` | Kampüs merkezi; test her kampüs için çalışır |

### 1.6 Mutasyon testi

| Dosya:satır | Değer | Çözüm |
|---|---|---|
| `mutasyon_testi.py:48–76` | Belirli kimlikler (`L0118`, `L0002`, `L0048`, `L0495`, `L0004`, `L0024`, `MUH-AS02`, `BIDB-SS02`) | REG (Fırat verisi üzerinde çalışır). Kod taşınınca M12'nin değiştirdiği satır yeni dosyada aranmalı (bölüm 2.4) |

---

## 2. Backend yeniden düzenlemesi (refactor)

### 2.1 Katmanlı paket yapısı

Backend **katmanlı monolit** olarak düzenlenir (ADR-003). Bağımlılık yönü tektir: `api → servisler → alan`. `alan` hiçbir katmana bağlı değildir; `depo` ve `altyapi` dışarıdan takılır.

```
backend/app/
├── main.py                 # Uygulamayı kurar: router'ları bağlar, hangi deponun kullanılacağını seçer (Depends)
├── api/                    # Sunum katmanı: router + pydantic şemalar (DTO). İş kuralı İÇERMEZ.
│   ├── kampusler.py, binalar.py, cihazlar.py, baglantilar.py
│   ├── katalog.py, taslaklar.py, analiz.py
│   └── semalar.py          # İstek/yanıt şemaları (DTO)
├── servisler/              # İş akışları: ekle → doğrula → kaydet → uyarı üret
│   ├── topoloji_servisi.py # Bina/cihaz/bağlantı ekle-düzenle-sil (üç görünüm de bunu çağırır)
│   ├── taslak_servisi.py   # Taslak aç, değişiklik ekle, karşılaştır, onayla (Command, ADR-009)
│   ├── oneri_servisi.py    # Yedek hat önerisi akışı (bölüm 8)
│   └── aktarim_servisi.py  # CSV içe/dışa aktarma
├── alan/                   # Alan katmanı: SAF Python; FastAPI ya da veritabanı import ETMEZ
│   ├── kampus_ayarlari.py  # KampusAyarlari (pydantic) + Fırat varsayılanları
│   ├── depo_arayuzu.py     # Depo arayüzü (Protocol): servislerin ihtiyaç duyduğu okuma/yazma işlemleri
│   ├── geo.py              # mesafe (K9), enlem/boylam yardımcıları
│   ├── graf.py             # load(), graph(), Ctx (impact, service)  ← topoloji_dogrula.py'den taşınır
│   ├── ag_modeli.py        # AgModeli: binalar/cihazlar/bağlantılar + değişiklik uygulama (uygula)
│   ├── kurallar.py         # Genel kurallar (her kampüs) → HATA/UYARI listesi (UC-07); Strategy
│   ├── kapasite.py         # capacity_ext, 20:1
│   ├── senaryolar.py       # scenarios, spof, physical_events (veriye dayalı)
│   ├── oneri.py            # Yedek hat algoritması (Strategy: açgözlü / k_edge_augmentation)
│   └── maliyet.py          # Maliyet tahmini
├── depo/                   # Depo uygulamaları (Repository, ADR-008)
│   ├── csv_deposu.py       # CsvDeposu: bugünkü data/ klasörünü okur
│   ├── sql_deposu.py       # SqlDeposu: PostgreSQL (H1)
│   └── sql_modelleri.py    # Veritabanı tabloları (SQLModel)
└── altyapi/                # Altyapı: veritabanı bağlantısı, yapılandırma
    ├── veritabani.py       # Motor ve oturum (DATABASE_URL)
    └── yapilandirma.py     # .env okuma
```

- **Depo arayüzü nerede?** Arayüz `alan/depo_arayuzu.py`'de tanımlanır, uygulamaları `depo/`'dadır. Böylece bağımlılık içe doğru akar: servisler arayüzü bilir, PostgreSQL'i bilmez (bağımlılığın tersine çevrilmesi, SOLID'in "D"si).
- `scripts/topoloji_dogrula.py` **dosya olarak kalır.** Hesap fonksiyonlarını `backend.app.alan`'dan alır; rapor yazma ve Fırat'a özel (REG) testler bu dosyada kalır. Böylece `python3 scripts/topoloji_dogrula.py` komutu ve raporu aynen çalışır.
- `sys.path` hilesi backend'den kalkar. Yalnızca `scripts/` altındaki betikler depo kökünü yola ekler; bu, araç betikleri için kabul edilebilir.
- **`alan/` paketi veritabanını hiç bilmez.** Girdisi düz Python sözlükleridir. Bunun üç faydası var:
  - Testler veritabanı olmadan çalışır.
  - Taslak "kopya model üzerinde dene" mantığıyla kolayca kurulur.
  - Doğrulayıcı CSV ile de, veritabanı ile de aynı sonucu verir.
- **Testler katmanlara göre ayrılır:** `backend/tests/{alan, servisler, api, depo, firat}`. `firat/` Fırat'a özel regresyon (REG) testleridir.
- **YAGNI:** Bir dosyaya ihtiyaç doğmadan açılmaz; yukarıdaki liste hedeftir, H1'de yalnız taşınan kod ve depo dosyaları açılır.

### 2.2 `KampusAyarlari` nesnesi

Pydantic modeli olarak tanımlanır ve `kampus.ayarlar` (JSONB) alanında saklanır. Varsayılanlar bugünkü Fırat sabitleridir; böylece Fırat sonuçları değişmez.

| Grup | Alanlar (Fırat varsayılanı) |
|---|---|
| K1–K5 | `eszamanli_oran` 0,6 · `cihaz_carpani` 1,2 · `ap_basina_cihaz` 25 · `kablolu_oran` 0,15 · `buyume_payi` 1,2 · `switch_port` 48 |
| K7, K9 | `yedek_hat_esigi` 1500 · `guzergah_katsayisi` 1,3 |
| Kapasite | `asiri_abonelik_hedefi` 20 · `kablosuz_cihaz_mbps` 2 · `kablolu_uc_mbps` 5 · `ogrenci_payi` 0,85 · `uc_port_gbps` 1 · `bina_hatti_gbps` 10 · `dagitim_cekirdek_gbps` 40 |
| Adresleme | `yonetim_ip_sablonu` (altyapı `10.0.0.0/24`, erişim `10.1.{b}.0/24`, AP `10.2.{b}.0/24`) |
| Görünüm | `merkez_enlem`, `merkez_boylam`, `varsayilan_zoom`, `acilis_bolgesi` |

Kaynağı olmayan her ayar `docs/kaynaklar.md`'de "tasarım varsayımı" olarak kalır.

### 2.3 Yirmi iki test: genel kural mı, Fırat'a özel mi?

T1–T15'in adları kodda numarasızdır; numaralar rapordaki sıradan gelir.

| Test | İçerik | Sınıf | Not |
|---|---|---|---|
| T1 | Cihaz kimliği benzersiz | **Genel (HATA)** | Yazma sırasında engeller |
| T2 | Bağlantı kimliği benzersiz | **Genel (HATA)** | |
| T3 | Bağlantının iki ucu var | **Genel (HATA)** | Veritabanında yabancı anahtar ile de korunur |
| T4 | Kendine bağlanan cihaz yok | **Genel (HATA)** | |
| T5 | Aynı iki cihaz arasında aynı türde ikinci bağlantı yok | **Genel (HATA)** | |
| T6 | İzole cihaz yok | **Genel (UYARI)** | Düzenleme sırasında geçici olarak olabilir |
| T7 | Ağ tek parça | **Genel (UYARI)** | |
| T8 | Yönetim IP benzersiz ve özel | **Genel (HATA)** | |
| T9 | Her dağıtım switch'i çekirdeğe bağlı | **Genel (UYARI)** | Dağıtım katmanı olmayan kampüste (bölüm 9) boş geçer |
| T10 | Çekirdekler birbirine bağlı | **Genel (UYARI)** | Tek çekirdekli kampüste "uygulanamaz" |
| T11 | Envanter `topoloji.csv` ile uyumlu | **Genel → UYARI** | Yeni sistemde "binadaki AP/switch sayısı K2/K5 önerisinden az" uyarısı olur |
| T12 | K1–K5 yeniden hesap | **Genel (AYAR ile)** | Yalnızca "hesaplanan" değerli binalara uygulanır |
| T13 | Toplamlar 20.900 / 611 / 21.020 / 617 | **Fırat (REG)** | |
| T14 | Fiber uzunluğu K9 ile tutarlı | **Genel (AYAR ile)** | |
| T15 | Her yedek hat binayı ayakta tutuyor | **Genel (UYARI)** | |
| T16 | Sunucu switch'i ayrımı ve sayılar | **Bölünür** | "Veri merkezinde, iki çekirdeğe bağlı" genel; 2/3/109/2/617 REG |
| T17 | Halka biçimi + toplam 108 | **Bölünür** | Bina başına halka genel (UYARI); 108 REG |
| T18 | K7 ile yedek hat uyumu + 8 bina | **Bölünür** | Kural uyumu genel (UYARI); 8 REG |
| T19 | Senaryo A/B fiziksel ortak arıza | **Fırat (REG)** | SRLG tanımlı olması genel uyarı olabilir |
| T20 | Fiber toplamı 13.517 + bileşenler | **Bölünür** | "Uzunluk yalnız K9 hatlarında" genel; 13.517 REG |
| T21 | Aktif-pasif / aktif-aktif kapasite | **Genel (AYAR ile)** | 20:1 aşımı UC-07 uyarısı olur |
| T23 | Senaryo B envanteri | **Fırat (REG)** | |

**Sonuç:**
- Fırat çalıştırmasında rapor yine **22 test** gösterir; numaralar değişmez.
- Her kampüse şu kurallar uygulanır: **tamamen genel 15 test** (T1–T12, T14, T15, T21) ve bölünen dört testin (T16, T17, T18, T20) genel kısımları; toplam 19 kontrol. Tamamen Fırat'a özel olanlar: T13, T19, T23 ve bölünen testlerin sayı kısımları. Bunlar yazma anında **HATA** (kayıt reddedilir) ya da **UYARI** (kayıt kabul edilir, uyarı panelinde görünür) üretir.
- Fırat'a özel kontroller `backend/tests/firat/` altında pytest olarak da çalışır.

### 2.4 Mutasyon testine etkisi
- `mutasyon_testi.py` bugün `scripts/` klasörünü geçici klasöre kopyalıyor. Taşımadan sonra `backend/app/alan/` de kopyalanmalı ve geçici klasör `PYTHONPATH`'in başına konmalı. Aksi hâlde mutasyon gerçek koda değil, kopyaya uygulanmamış olur.
- M12'nin aradığı `s1 = math.ceil(cihaz * STUDENT_SHARE) ...` satırı `alan/kapasite.py`'ye taşınacak; mutasyon hedef dosyası güncellenmeli. `STUDENT_SHARE` ayara dönüşünce satırın metni de değişir; mutasyon yeni metne göre yazılmalı.
- Kabul ölçütü: taşımadan sonra **13/13** ve hatasız kontrol kopyası çıkış kodu 0.

---

## 3. Veri modeli (PostgreSQL)

### 3.1 Teknoloji seçimi
- **SQLModel** (karar verildi, 24 Kasım):
  - FastAPI ile aynı yazarın kütüphanesi; tablo ve API şeması tek sınıfta yazılır. 5 haftalık süre ve öğrenme eğrisi için en kısa yol.
  - Altında SQLAlchemy 2.0 çalışır. Gerekirse JSONB gibi özel alanlar `sa_column` ile yazılır; işler büyürse doğrudan SQLAlchemy'ye geçilebilir.
- **Alembic:** şema değişiklikleri için. Her tablo değişikliği numaralı bir dosya olur (`alembic upgrade head`). Danışmana "şema nasıl evrildi" sorusunun cevabı da budur.
- **Sürücü:** `psycopg` (sürüm 3). Senkron çalışılır: networkx hesapları zaten CPU'da; async karmaşıklığına gerek yok.
- **PostGIS kullanılmaz.** Mesafe hesabı (K9) Python'da haversine ile yapılıyor ve sonuç doğrulayıcıyla aynı kalmalı. Bu, `docs/mimari.md`'deki eski PostGIS planından bilinçli bir sapmadır.

### 3.2 Tablolar

**Veri merkezi binası (29 Kasım kararı, 30 Kasım'da değişti):** Kampüs tablosunda bina kodu tutulmaz; binada `veri_merkezi_mi` işareti (varsayılan `false`) vardır. Kampüs başına en fazla bir bina işaretlenebilir: kısmi benzersiz indeks `UNIQUE (kampus_id) WHERE veri_merkezi_mi`. Neden? `kampus → bina` FK'si döngüsel ilişki (kampüs → bina → kampüs) yaratırdı; TEXT kod ise bina kodu değişince sessizce bozulurdu. İşaretli bina varsa o kullanılır; yoksa kural uygulanır: **en çok çekirdek + sunucu switch'i barındıran bina, eşitlikte veri sırasında ilk** (`alan/graf.py: veri_merkezi_bul`). Neden yalnız "çekirdeklerin binası" değil? Senaryo B'de çekirdekler BIDB ve KUT'a 1–1 bölünür; sunucu switch'leri sayılınca karar BIDB olur. Sütun tabloda var (30 Kasım); `SqlDeposu` 3 Aralık'ta okuyacak.

**Kayıpsızlık ilkesi:** Fırat CSV'lerindeki her sütun ya bir tablo sütununa ya da `ek` (JSONB) alanına yazılır. Böylece veritabanından geri dışa aktarılan CSV birebir aynı olur. **`ek` alanları (kampus, bina, cihaz, baglanti) yalnız CSV'den gelip tabloda karşılığı olmayan sütunlar içindir;** tabloda sütunu olan bir değer `ek`e yazılmaz.

**Silme kuralları (30 Kasım):** `bina → cihaz` ve `cihaz → bağlantı` FK'leri aşağıdaki ilk taslakta `RESTRICT` idi; uygulamada PostgreSQL varsayılanı `NO ACTION` kullanıldı. İçinde cihaz olan bina tek başına silinemez; kampüs silinince her şey CASCADE ile silinir (ikisi de testli, `backend/tests/altyapi/`). Deney: bu şemada RESTRICT da kampüs silmeyi engellemiyor (cihaz kampüse de CASCADE ile bağlı); NO ACTION varsayılan olduğu ve denetimi ifade sonunda yaptığı için seçildi. Kampüsler arası tutarlılık (cihazın binası aynı kampüste mi?) H2'de servis katmanında denetlenir: ADR-014.

Aşağıdaki SQL ilk taslaktır; güncel ve bağlayıcı şema `backend/app/depo/sql_modelleri.py` ve `backend/alembic/versions/0001_ilk_sema.py`'dir.

```sql
-- Taslak şema; Alembic ile üretilecek. Adlar Türkçe, ASCII.
CREATE TABLE kampus (
  id            SERIAL PRIMARY KEY,
  kod           TEXT UNIQUE NOT NULL,          -- URL'de kullanılır: 'firat', 'ornek-b'
  ad            TEXT NOT NULL,
  aciklama      TEXT,
  sentetik      BOOLEAN NOT NULL DEFAULT TRUE, -- arayüzde "sentetik" rozeti
  ayarlar       JSONB NOT NULL,                -- KampusAyarlari
  surum         INTEGER NOT NULL DEFAULT 1,    -- her onaylı değişiklikte +1 (taslak çakışma kontrolü)
  olusturma     TIMESTAMPTZ NOT NULL DEFAULT now(),
  guncelleme    TIMESTAMPTZ NOT NULL DEFAULT now(),
  ek            JSONB                          -- yalnız tabloda karşılığı olmayan CSV sütunları
);

CREATE TABLE bina (
  id            SERIAL PRIMARY KEY,
  kampus_id     INTEGER NOT NULL REFERENCES kampus(id) ON DELETE CASCADE,
  kod           TEXT NOT NULL,                 -- 'MUH'
  ad            TEXT NOT NULL,
  tur           TEXT NOT NULL,                 -- 'Fakülte', 'Veri merkezi', 'Destek binası', 'İdari'
  kat           INTEGER NOT NULL CHECK (kat >= 1),
  kullanici     INTEGER NOT NULL CHECK (kullanici >= 0),   -- tepe kullanıcı (K1 girdisi)
  kritik        BOOLEAN NOT NULL DEFAULT FALSE,             -- K7
  veri_merkezi_mi BOOLEAN NOT NULL DEFAULT FALSE,           -- 30 Kasım; kampüs başına en fazla bir (kısmi indeks)
  enlem         DOUBLE PRECISION NOT NULL,
  boylam        DOUBLE PRECISION NOT NULL,
  bolge         TEXT,                          -- 'Batı' / 'Orta' / 'Doğu' / 'Çekirdek'
  yerleske      TEXT,
  konum_kaynagi TEXT,
  deger_turu    TEXT,                          -- 'hesaplanan' ya da elle girilen alanların listesi
  elle_degerler JSONB,                         -- ör. BIDB: {"ap":6,"kablolu":60,"sw":2}
  sekil         JSONB,                         -- 3B taban parçaları (GeoJSON benzeri), şablon, çatı türü
  sekil_kaynagi TEXT,                          -- 'OpenStreetMap' / 'temsilî' / ...
  ek            JSONB,                         -- CSV'deki diğer sütunlar (birincil, yedek, kural_yedek...)
  UNIQUE (kampus_id, kod)
);
CREATE UNIQUE INDEX uq_bina_tek_veri_merkezi ON bina (kampus_id) WHERE veri_merkezi_mi;

CREATE TABLE cihaz_katalogu (
  id               SERIAL PRIMARY KEY,
  kampus_id        INTEGER REFERENCES kampus(id) ON DELETE CASCADE,  -- NULL = bütün kampüsler
  model            TEXT NOT NULL,              -- sentetik ad: 'Erişim-48G-4X'
  tur              TEXT NOT NULL,              -- CORE / DISTRIBUTION / ACCESS / SERVER_SWITCH / AP
  port_sayisi      INTEGER NOT NULL,           -- erişim portları
  port_hizi_gbps   NUMERIC NOT NULL,
  uplink_sayisi    INTEGER NOT NULL DEFAULT 0,
  uplink_hizi_gbps NUMERIC,
  birim_fiyat      NUMERIC(12,2),              -- TL
  para_birimi      TEXT NOT NULL DEFAULT 'TRY',
  fiyat_kaynagi    TEXT NOT NULL DEFAULT 'Kasım 2026 tasarım varsayımı'  -- kaynak bulunursa künyesi yazılır
);

CREATE TABLE kablo_turu (
  id             SERIAL PRIMARY KEY,
  kampus_id      INTEGER REFERENCES kampus(id) ON DELETE CASCADE,    -- NULL = bütün kampüsler
  ad             TEXT NOT NULL,                -- 'Tek modlu fiber 10G'
  ortam          TEXT NOT NULL,                -- 'fiber' / 'bakır'
  hiz_gbps       NUMERIC NOT NULL,
  metre_fiyati   NUMERIC(12,2),                -- TL / metre
  sabit_maliyet  NUMERIC(12,2),                -- TL; iki uç modül + işçilik
  para_birimi    TEXT NOT NULL DEFAULT 'TRY',
  fiyat_kaynagi  TEXT NOT NULL DEFAULT 'Kasım 2026 tasarım varsayımı'
);

CREATE TABLE cihaz (
  id            SERIAL PRIMARY KEY,
  kampus_id     INTEGER NOT NULL REFERENCES kampus(id) ON DELETE CASCADE,
  kod           TEXT NOT NULL,                 -- 'MUH-AS02'
  ad            TEXT NOT NULL,
  tur           TEXT NOT NULL,                 -- CORE / DISTRIBUTION / ACCESS / SERVER_SWITCH / AP
  rol           TEXT,                          -- core / distribution / uplink-primary / uplink-backup / access / server / wireless
  bina_id       INTEGER NOT NULL REFERENCES bina(id),       -- NO ACTION (30 Kasım)
  katalog_id    INTEGER REFERENCES cihaz_katalogu(id),
  kat           INTEGER,
  yonetim_ip    INET NOT NULL,
  durum         TEXT NOT NULL DEFAULT 'up',
  ek            JSONB,                         -- region, layer gibi CSV sütunları
  UNIQUE (kampus_id, kod),
  UNIQUE (kampus_id, yonetim_ip)               -- T8
);

CREATE TABLE baglanti (
  id               SERIAL PRIMARY KEY,
  kampus_id        INTEGER NOT NULL REFERENCES kampus(id) ON DELETE CASCADE,
  kod              TEXT NOT NULL,              -- 'L0047'
  kaynak_cihaz_id  INTEGER NOT NULL REFERENCES cihaz(id),   -- NO ACTION (30 Kasım)
  hedef_cihaz_id   INTEGER NOT NULL REFERENCES cihaz(id),   -- NO ACTION (30 Kasım)
  tur              TEXT NOT NULL,              -- BUILDING_UPLINK / DIST_CORE / CORE_INTERCONNECT / SERVER_UPLINK / ACCESS_RING / AP_ACCESS
  kablo_turu_id    INTEGER REFERENCES kablo_turu(id),
  hiz_gbps         NUMERIC NOT NULL,
  uzunluk_m        INTEGER,                    -- yalnız binalar arası; K9 ile hesaplanır
  uzunluk_dayanagi TEXT,
  birincil_yedek   TEXT NOT NULL CHECK (birincil_yedek IN ('PRIMARY','BACKUP')),
  srlg             TEXT,
  durum            TEXT NOT NULL DEFAULT 'up',
  ek               JSONB,                      -- yalnız tabloda karşılığı olmayan CSV sütunları (ör. synthetic_data)
  UNIQUE (kampus_id, kod),
  CHECK (kaynak_cihaz_id <> hedef_cihaz_id)   -- T4
);

CREATE TABLE taslak (
  id           SERIAL PRIMARY KEY,
  kampus_id    INTEGER NOT NULL REFERENCES kampus(id) ON DELETE CASCADE,
  ad           TEXT NOT NULL,
  aciklama     TEXT,
  durum        TEXT NOT NULL DEFAULT 'acik' CHECK (durum IN ('acik','onaylandi','vazgecildi')),
  salt_okunur  BOOLEAN NOT NULL DEFAULT FALSE, -- TRUE: karşılaştırılabilir ama onaylanamaz/değiştirilemez (Senaryo B)
  temel_surum  INTEGER NOT NULL,               -- açıldığı andaki kampus.surum
  olusturma    TIMESTAMPTZ NOT NULL DEFAULT now(),
  kapanis      TIMESTAMPTZ
);

CREATE TABLE taslak_degisiklik (
  id         SERIAL PRIMARY KEY,
  taslak_id  INTEGER NOT NULL REFERENCES taslak(id) ON DELETE CASCADE,
  sira       INTEGER NOT NULL,
  islem      TEXT NOT NULL CHECK (islem IN ('ekle','guncelle','sil')),
  varlik     TEXT NOT NULL CHECK (varlik IN ('bina','cihaz','baglanti')),
  kod        TEXT NOT NULL,                    -- etkilenen kaydın kodu
  veri       JSONB,                            -- yeni değerler (sil için boş)
  UNIQUE (taslak_id, sira)
);
```

**İlişkiler:**
- kampus 1–N bina, cihaz, bağlantı, taslak.
- bina 1–N cihaz.
- cihaz 1–N bağlantı (kaynak ya da hedef olarak).
- katalog 1–N cihaz; kablo_turu 1–N bağlantı.
- taslak 1–N taslak_degisiklik.

**Neden bu tercihler?**
- **Kodlar kampüs içinde benzersiz** (`UNIQUE (kampus_id, kod)`). Böylece "MUH" iki kampüste ayrı ayrı var olabilir. URL'lerde ve CSV'de kod kullanılır, iç kimlik (`id`) görünmez.
- **Taslak, değişiklik listesi olarak tutulur; tabloların kopyası olarak değil.**
  - Karşılaştırma için mevcut model belleğe alınır ve değişiklikler sırayla uygulanır (`AgModeli.uygula`). Sonra iki model aynı analizden geçirilir.
  - Tek kullanıcı olduğu için çakışma riski düşük. Yine de onayda `temel_surum == kampus.surum` kontrol edilir.
  - **Senaryo B** (karar 2) Fırat kampüsüne bağlı, `salt_okunur = TRUE` bir taslaktır: "Senaryo B: CS02 Kütüphane'de (karşılaştırma)". Değişiklik listesi kısadır: `BIDB-CS02` cihazının binası `KUT` olur; CS02'ye giden hatların uzunluğu, dayanağı ve SRLG'si güncellenir (T23 farkın yalnız bunlar olduğunu zaten sınıyor). Salt okunur olduğu için yanlışlıkla onaylanıp Fırat'ın mevcut tasarımını değiştiremez. Arayüzde "Taslaklar" listesinde hazır bir karşılaştırma örneği olarak görünür; taslak özelliğinin de ilk gösterimi olur.
  - Fırat sonradan düzenlenirse (kampüs `surum` artarsa) Senaryo B taslağı yine güncel tasarımın üstüne uygulanarak karşılaştırılır; regresyon güvencesi ise değişmeyen `data/senaryo_b/` CSV'lerindedir.
- **Port doluluğu ayrı bir sütunda tutulmaz,** bağlantı sayısından hesaplanır. Böylece tutarsızlık olmaz.

---

## 4. Docker Compose ve Fırat verisinin aktarılması

### 4.1 `docker-compose.yml` taslağı (yalnızca PostgreSQL)
> 30 Kasım: uygulandı. Sürüm `postgres:18.4-alpine` olarak sabitlendi; port `127.0.0.1:${POSTGRES_PORT:-5432}:5432` (5432 doluysa `.env`'den değiştirilir). Güncel dosya: depo kökündeki `docker-compose.yml`.
```yaml
# Kampüs Ağı Dijital İkizi — geliştirme veritabanı
services:
  db:
    image: postgres:18-alpine          # sürüm H1'de kontrol edilip sabitlenecek
    container_name: dijital-ikiz-db
    restart: unless-stopped
    env_file: .env                     # POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB
    ports:
      - "127.0.0.1:5432:5432"          # yalnızca bu bilgisayardan erişilebilir
    volumes:
      - pgdata:/var/lib/postgresql     # PostgreSQL 18 imajı bu yolu bekler (17 ve öncesi: .../data)
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      retries: 10
volumes:
  pgdata:
```

- **`.env`** (depoya girmez; `.gitignore`'da zaten var) şu anahtarları içerir: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`.
- **`.env.example`** depoya girer; değerler boş ya da açıkça örnektir.
- Backend adresi `backend/app/altyapi/yapilandirma.py` (pydantic-settings) ile kurar: `DATABASE_URL` verilmişse onu, yoksa `POSTGRES_*` parçalarını kullanır; böylece port tek yerde (`.env`) değişir.
- Testler için ayrı veritabanı (`..._test`) aynı konteynerde açılır.
- Not: Docker Desktop komutları `~/.docker/bin` altında. Tuğba'nın terminalinde `.zprofile` ile PATH'te; Claude'un çalıştırdığı kabukta PATH'te görünmüyor. Claude komutları tam yolla çalıştırmalı ya da Tuğba'ya çalıştırtmalı.

### 4.2 Aktarım ve kanıt
Araç (30 Kasım, içe aktarma): `python -m backend.app.servisler.aktarim_servisi ice --kampus firat --ad "Fırat Üniversitesi (örnek kampüs, sentetik veri)" --klasor data --taslak-klasoru data/senaryo_b --taslak-ad "Senaryo B: CS02 Kütüphane'de (karşılaştırma)" [--yeniden]`. Dışa aktarma (30 Kasım, 3 Aralık'tan öne çekildi): `... disa --kampus firat --klasor <boş klasör>/data --taslak "Senaryo B: CS02 Kütüphane'de (karşılaştırma)"`; boş olmayan klasöre yazmaz.

**Uygulanan kararlar (30 Kasım):**
- **Tek işlem:** her şey tek commit; bir satır bile hatalıysa hiçbir şey yazılmaz (kampüs, tohum dahil).
- **Tekrar çalıştırma:** kampüs varsa reddedilir (çıkış kodu 1). `--yeniden`: eski kampüs CASCADE silinir, aynı işlemde baştan yazılır; yeni veri hatalıysa eski veri kalır. Tohum yalnız eksikse eklenir (0002 göçü: `UNIQUE NULLS NOT DISTINCT`).
- **Sütun eşleme:** `depo/aktarim_eslemesi.py` (iki yönlü). Tabloda karşılığı olan sütun o sütuna, olmayan her sütun `ek`e (metin olarak, aynen). Bina: `eszamanli, cihaz, ap, kablolu, port, sw, birincil, birincil_m, yedek, yedek_m, kural_yedek` → `ek` *(1 Aralık'ta değişti, ADR-019: bu 11 sütun ve `deger_turu` artık SAKLANMAZ; içe aktarmada hesapla aynı olduğu denetlenir, okumada `alan/bina_hesabi.py` ile hesaplanır; BIDB'nin elle değerleri `bina.elle_degerler`'de)*; cihaz: `region, layer, synthetic_data` → `ek`; bağlantı: `synthetic_data` → `ek`. Sütun sırası `kampus.ek.csv_basliklari`'nda. GeoJSON özelliği (feature) olduğu gibi `bina.sekil`'e.
- **Veri merkezi:** `veri_merkezi_mi = (tur == 'Veri merkezi')`; tam bir bina olmalı ve `veri_merkezi_bul` ile aynı olmalı, değilse aktarım durur.
- **Kritik (K7):** `topoloji_uret.py` `topoloji.csv`'nin sonuna `kritik` sütunu yazar (BIDB, REK, KUT, TIP). Önceden bu bilgi CSV'de yoktu (`kural_yedek` yalnız ilk nedeni yazıyordu).
- **Katalog/kablo eşleme:** cihaz → türünün tek modeli; kablo → AP_ACCESS bakır, aynı bina çok modlu, farklı bina tek modlu fiber, hız `bandwidth_gbps`. Eşleşme yoksa hata.
- **Senaryo B taslağı:** `alan/fark.py: satir_farki` ile 7 değişiklik (BIDB-CS02 binası/bölgesi + L0001/03/05/07/09/11 uzunluk, dayanak, SRLG); değişiklik verisi CSV sütun adlarıyla. Not: L0009/L0011 Senaryo B'de binalar arası olur ama kablo türü taslakta değişmez; `AgModeli.uygula` (4 Aralık) ya da maliyet (H4) bunu ele almalı. *(2 Aralık: kapandı. Depo, cihazın binası değişince bağlı hatların kablo türünü aynı işlemde yeniler; taslak uygulanınca L0001/L0009/L0011 tek modlu olur. ADR-021 eki.)*

1. `docker compose up -d` → `alembic upgrade head`.
2. **İçe aktarma:** `data/topoloji.csv`, `devices.csv`, `links.csv` → kampüs `firat`; `bina_sekilleri.geojson` → `bina.sekil`. Sentetik katalog ve kablo türleri tohum verisi olarak eklenir (fiyatlar TL, "Kasım 2026 tasarım varsayımı").
   **Senaryo B:** `data/senaryo_b/` ile `data/` karşılaştırılır; aradaki farklar Fırat'a bağlı, salt okunur bir taslağın değişiklik listesi olarak yazılır. `data/senaryo_b/` klasörü silinmez, regresyon testleri onu okumaya devam eder.
3. **Sayım kontrolü:** 20 bina, 733 cihaz, 763 bağlantı, cihaz türü dağılımı 2/3/109/2/617.
4. **Dışa aktarma:** veritabanı → geçici klasöre aynı biçimde CSV.
5. **Kanıt 1 (kayıpsızlık):** her CSV, satırlar koda göre sıralanıp asıl dosyayla karşılaştırılır → fark yok.
6. **Kanıt 2 (doğrulama):** `DT_ROOT=<geçici> python3 scripts/topoloji_dogrula.py` → **22/22**. Ayrıca `data/dogrulama_sonuclari.json` ile karşılaştırılır → aynı.
7. **Kanıt 3 (mutasyon):** `mutasyon_testi.py --veri <geçici>` (yeni parametre) → **13/13**.
8. **Kanıt 4 (Senaryo B taslağı):** Fırat modeli belleğe alınır, Senaryo B taslağı uygulanır, sonuç CSV'ye yazılır → `data/senaryo_b/` ile aynı. (30 Kasım'da öne çekildi: `alan/fark.py: farki_uygula`, `satir_farki`'nin tersi; `disa --taslak` bunu kullanır. `AgModeli.uygula` da bunu kullanacak.)
9. Bu adımlar otomatik teste dönüşür: `backend/tests/firat/test_firat_aktarim.py` (sayılar, Senaryo B taslağı, `SqlDeposu` ile geri okunan satırlar) ve `backend/tests/firat/test_firat_kanitlar.py` (30 Kasım: Kanıt 1–4 ve iki deponun aynı modeli). Böylece ileride kimse fark etmeden veriyi bozamaz.
   **Sonuç (30 Kasım):** beş CSV (Senaryo B dahil) bayt bayt aynı; GeoJSON içerik olarak aynı (JSONB anahtar sırasını saklamaz); dışa aktarılan veriyle 22/22, JSON ve rapor bayt bayt aynı; 13/13.
   **Bilinen sınır:** `enlem`/`boylam` float saklanır; `38.10` gibi sonu sıfırlı bir koordinat `38.1` olarak döner (sayı aynı, metin değil). Fırat verisinde böyle değer yok. Karar (30 Kasım): float kalır, kayıpsızlık koordinatlarda sayısal değer düzeyindedir (ADR-016; `tests/depo/test_sql_deposu.py` bu davranışı belgeler).

---

## 5. API uç noktaları

Bütün kampüse bağlı adresler `/api/kampusler/{kod}/...` altındadır.

**Yazma kuralları:**
- **Yazma yanıtı:** her yazma isteği `{kayit, hatalar: [], uyarilar: [...], ozet}` döndürür. `ozet` şunları içerir: tek hata noktası sayısı, yedeksiz bina sayısı, 20:1 aşan bina sayısı.
- **HATA varsa** kayıt yazılmaz; yanıt 422 olur.
- **Port kuralı (karar 6):** boş portu olmayan cihaza yeni bağlantı eklemek HATA'dır. İçe aktarılan veride (CSV) port aşımı varsa aktarım durmaz; ilgili cihazlar için UYARI üretilir.
- **Bina silme (karar 7):** binada cihaz varsa `DELETE` önce 409 döndürür ve silinecek cihaz ile bağlantıların listesini verir. Arayüz bu listeyle onay ister; kullanıcı onaylarsa istek `?zincir=true` ile tekrarlanır ve hepsi tek işlemde silinir.
- **Kampüs kodu (karar 10):** adreslerde sayısal kimlik değil kampüs kodu kullanılır (`/api/kampusler/firat/...`). Kod kampüs oluşturulurken bir kez verilir ve sonradan değiştirilemez.
- **`?taslak=<id>` verilirse** değişiklik tablolara değil, taslağa yazılır.

| Yöntem | Adres | Görev | UC |
|---|---|---|---|
| GET / POST | `/api/kampusler` | Kampüsleri listele / oluştur | UC-15 |
| GET / PATCH / DELETE | `/api/kampusler/{k}` | Kampüs bilgisi, ayarlar, silme | UC-15 |
| POST | `/api/kampusler/{k}/ice-aktar` | CSV yükle (çok parçalı form); satır satır hata raporu | UC-13 |
| GET | `/api/kampusler/{k}/disa-aktar` | CSV'leri zip olarak indir | — |
| GET / POST | `/api/kampusler/{k}/binalar` | Listele / ekle | UC-03, UC-16 |
| GET / PATCH / DELETE | `/api/kampusler/{k}/binalar/{kod}` | Detay / düzenle / sil (bağlı cihaz varsa 409 + liste; `?zincir=true` ile birlikte silinir) | UC-16 |
| GET / POST | `/api/kampusler/{k}/cihazlar` (`?bina=&tur=`) | Listele / ekle (kod ve yönetim IP otomatik önerilir) | UC-04, UC-17 |
| GET / PATCH / DELETE | `/api/kampusler/{k}/cihazlar/{kod}` | Detay (port doluluğu dahil) / düzenle / sil | UC-04, UC-17 |
| GET / POST | `/api/kampusler/{k}/baglantilar` (`?omurga=true`) | Listele / ekle (uzunluk K9 ile otomatik, port kontrolü) | UC-05, UC-18 |
| GET / PATCH / DELETE | `/api/kampusler/{k}/baglantilar/{kod}` | Detay / düzenle / sil | UC-18 |
| GET | `/api/kampusler/{k}/bina-sekilleri` | 3B taban şekilleri | UC-01 |
| GET | `/api/kampusler/{k}/uyarilar` | Tasarım uyarıları: SPOF, dolu port, 20:1, K kuralı ihlali | UC-07 |
| GET | `/api/kampusler/{k}/dogrulama` | Genel kuralların sonucu (test listesi) | UC-07 |
| POST | `/api/kampusler/{k}/senaryo` | Arıza etki analizi (bugünkü `/api/senaryo`) | UC-10 |
| GET | `/api/kampusler/{k}/yedeklilik` | Yedeksiz binalar ve tek hata noktaları | UC-11 |
| GET | `/api/kampusler/{k}/kapasite` | Kapasite tablosu; `?artis=0.2` ile senaryo | UC-12 |
| GET | `/api/kampusler/{k}/yedek-hat-onerisi` (`?bina=` ya da tümü) | Öneri + uzunluk + maliyet | UC-19 |
| GET | `/api/kampusler/{k}/maliyet` | Mevcut envanterin tahmini maliyeti | UC-20 |
| GET / POST | `/api/kampusler/{k}/taslaklar` | Listele / yeni taslak aç | UC-20 |
| GET / DELETE | `/api/kampusler/{k}/taslaklar/{id}` | Taslak ve değişiklik listesi / vazgeç | UC-20 |
| DELETE | `/api/kampusler/{k}/taslaklar/{id}/degisiklikler/{sira}` | Son değişikliği geri al | UC-20 |
| GET | `/api/kampusler/{k}/taslaklar/{id}/karsilastir` | Önce/sonra: uyarılar, SPOF, 20:1, maliyet farkı, değişen öğeler | UC-20 |
| POST | `/api/kampusler/{k}/taslaklar/{id}/onayla` | Taslağı uygula (tek işlemde; `surum` kontrolü) | UC-20 |
| GET / POST / PATCH | `/api/kampusler/{k}/katalog/cihazlar`, `/api/kampusler/{k}/katalog/kablolar` | Katalog ve kablo türleri: genel + o kampüse özel (H2-K13, 2 Aralık; ilk taslakta `/api/katalog/...`). Şimdilik yalnız GET | — |

- **Eski adresler** (`/api/binalar` vb., karar 9) H1'de `firat` kampüsüne yönlenen takma ad olarak kalır ve **16 Aralık'ta (H3 sonu)** kaldırılır. Böylece geçiş sırasında arayüz hiçbir an bozulmaz, teslimde de tek adres sistemi kalır.
- **Performans:** her değişiklikte tam analiz Fırat'ta kabaca 1 saniyenin altında olmalı (ölçülecek). Gerekirse:
  - SPOF için her elemanı tek tek düşürmek yerine networkx'in `articulation_points` ve `bridges` fonksiyonları kullanılır;
  - sonuç kampüs `surum`'una göre önbelleğe alınır.

---

## 6. Arayüz: üç görünüm, tek veri

Arayüzde aynı kampüs verisini gösteren **üç görünüm** vardır. Üçü de aynı API'yi ve aynı servisleri kullanır; birinde yapılan değişiklik diğerlerinde de görünür (karar 5, ADR-012, ADR-013).

| Görünüm | Rolü | Düzenleme |
|---|---|---|
| **Mantıksal topoloji ekranı** (React Flow, Packet Tracer benzeri) | **Asıl düzenleme ekranı.** Cihazlar düğüm, bağlantılar kenar; cihazlar bina bina gruplanır | Cihaz ekle/sil (katalogdan sürükle-bırak), kablo çek/sil, cihaz ve kablo düzenle |
| **2B harita** (Leaflet) | Fiziksel görünüm: binaların gerçek konumu, omurga hatları, arıza durumu | Bina ekle/düzenle/sil (haritaya tıklayarak konum seçilir) |
| **3B görünüm** (Three.js) | Görüntüleme ve sunum | Yalnız binaya tıklayınca açılan yan panelden **form ile basit cihaz ekleme**. Kablo çekme yok |

### 6.1 Ortak bileşenler (üç görünümde de)

| Bileşen | Davranış |
|---|---|
| **Kampüs seçici** | Üst çubukta açılır liste; adres `?kampus=firat`. Seçilince harita kampüs merkezine gider. "Yeni kampüs" seçeneği (bölüm 7) buradan açılır. |
| **Görünüm sekmeleri** | Üst çubukta: Mantıksal · Harita · 3B. Seçili bina ya da cihaz görünüm değişince de seçili kalır. |
| **Uyarı paneli (UC-07)** | Yan panelde sekme: hata / uyarı / bilgi sayıları; her satıra tıklayınca o anki görünümde ilgili binaya ya da cihaza odaklanır. Her değişiklikten sonra kendini yeniler. |
| **Taslak şeridi** | Ekran üstünde: "Taslak · 3 değişiklik — Karşılaştır · Onayla · Vazgeç · Geri al". Düzenleme başlayınca otomatik olarak bir **taslak** açılır (H4'e kadar doğrudan kaydeder). |
| **Karşılaştırma ekranı** | İki sütun (Önce / Sonra): SPOF, yedeksiz bina, 20:1 aşan bina, uyarı sayısı, toplam maliyet; farklar renkli. Mantıksal ekranda ve haritada eklenen öğeler yeşil, silinenler kırmızı kesik çizgi, değişenler turuncu. Altında değişiklik listesi. |
| **Port doluluğu** | Her switch'te çubuk: "12/48". %80 üstü turuncu, dolu kırmızı. Mantıksal ekranda düğümün üstünde, bina panelinde cihaz satırında. |
| Sil | Seçili öğe için onay penceresi. Bina silinirken (karar 7) "Bu binada N cihaz ve M bağlantı var, hepsi silinsin mi?" sorulur ve liste gösterilir. |

### 6.2 Mantıksal topoloji ekranı (asıl düzenleme)

| Bileşen | Davranış |
|---|---|
| **Bina grupları** | Her bina bir grup kutusudur; içinde o binanın cihazları. Gruplar katlanıp açılabilir (Fırat'ta 733 cihaz tek ekranda kalabalık olur). Çekirdek ve dağıtım switch'leri her zaman görünür. |
| **Cihaz kataloğu** | Solda katalog listesi (switch/AP modelleri: port sayısı, hız, fiyat). Model bir bina grubunun içine sürüklenip bırakılınca cihaz eklenir; kod ve yönetim IP'si otomatik doldurulur, kat sorulur. |
| **Kablo çek** | Bir cihazın bağlantı noktasından diğerine sürüklenir. Kablo türü (fiber/bakır, hız) seçilir; binalar arası hatta K9 uzunluğu otomatik hesaplanır. Boş portu olmayan cihaza bağlanılamaz (karar 6), cihaz soluk gösterilir. |
| **Yerleşim** | İlk açılışta katmanlara göre otomatik yerleşim (çekirdek üstte, dağıtım ortada, binalar altta). Kullanıcı düğümleri taşıyabilir; konumlar mantıksal ekrana özeldir, fiziksel konumu değiştirmez. |
| **Yedek hat önerisi** | Yedeksiz binada "Yedek hat öner": önerilen hat kesik çizgiyle, uzunluğu ve maliyetiyle gösterilir; "Taslağa ekle" düğmesi. Aynı öneri haritada da çizilir. |
| **Arıza** | Cihaza ya da kabloya sağ tıklayınca "Arızalı yap / Hattı kopar"; etkilenen binalar renklenir (UC-10). |

### 6.3 2B harita (fiziksel görünüm)

| Bileşen | Davranış |
|---|---|
| **Bina ekle** | "Bina ekle" düğmesi → haritaya tıkla → form (kod, ad, tür, kat, kullanıcı, kritik). Sistem K1–K5'e göre önerilen AP/switch sayısını gösterir; "önerilen cihazları da ekle" kutusu. |
| Bina düzenle / sil | Bina panelinde; konum sürüklenerek değiştirilirse K9 uzunlukları yeniden hesaplanır. |
| **Arıza durumu** | Binalar ayakta / kısmi / çevrimdışı renkleriyle; omurga hatları birincil/yedek çizgi türüyle. |
| Cihaz ve kablo | Haritada eklenmez; bina panelindeki "Mantıksal ekranda aç" düğmesi o binanın grubuna gider. |

### 6.4 3B görünüm

| Bileşen | Davranış |
|---|---|
| **Görüntüleme** | Bugünkü sahne (bina şekilleri, gece/gündüz, bölgelere uçuş). Taslak açıksa 3B de taslağı gösterir. |
| **Panelden cihaz ekleme** | Binaya tıklayınca açılan yan panelde "Cihaz ekle" formu: tür, kat, katalog modeli. Kod ve IP otomatik. Mantıksal ekrandakiyle **aynı servis** çağrılır. Takvim sıkışırsa kırpılır (bölüm 11.2). |
| **Yeni binalar** | Şekli olmayan yeni bina, `BASIT` şablonla kat ve kullanıcıdan otomatik boyutlanır (`boyutlar()` mantığı frontend'e ya da API'ye taşınır). Bölge düğmeleri ve vurgular veriden üretilir (bölüm 1.4). |
| Kablo çekme | **Yok** (ADR-013: derinlik, iç mekân ve kamera sorunları). |

---

## 7. Yeni kampüs oluşturma

1. **Boş başlangıç (zorunlu):**
   - "Yeni kampüs" formu: kod, ad, harita merkezi (haritaya tıklayarak), kural ayarları (varsayılan: Fırat katsayıları, açıkça "tasarım varsayımı" etiketiyle).
   - Kampüs boş açılır. Uyarı paneli ilk adımları yönlendirir: "Çekirdek switch yok", "Hiç bina yok".
   - Önerilen sıra: veri merkezi binası → çekirdek switch'ler → (varsa) dağıtım → binalar → bağlantılar.
2. **CSV içe aktarma (zorunlu):**
   - Biçim `data/` ile aynıdır, yalnızca zorunlu sütunlar istenir. `topoloji.csv` için: kod, ad, tür, kat, kullanıcı, enlem, boylam (bölge isteğe bağlı). Diğer sütunlar varsa korunur.
   - Aktarım tek işlemdir: bir satır hatalıysa hiçbiri yazılmaz. Rapor satır numarasıyla hata verir (UC-13).
   - Örnek bir şablon CSV `docs/` altında verilir.
3. **OSM içe aktarma (isteğe bağlı, ilk kırpılacak):**
   - `bina_sekilleri_uret.py` mantığıyla, binaların sınır kutusundan OSM poligonları çekilir ve en yakın binayla eşleştirilir.
   - İnternet gerektirir; Overpass bu ağda engelli olduğu için ana API kullanılıyor.
   - Uzak eşleşmeler kabul edilmez, bina şablonla çizilir.

---

## 8. Yedek hat önerisi algoritması

**Amaç:** Yedeksiz bir binanın, tek bir arızada (birincil hat, birincil dağıtım switch'i ya da yukarı bağlantı switch'i) çevrimdışı kalmamasını en düşük maliyetle sağlamak.

### 8.1 Bina bazında öneri (önerilen ana yöntem)
Basit ve savunması kolay olduğu için ana yöntem budur.

1. **Kaynak cihaz:**
   - Binanın birincil yukarı bağlantısını taşımayan ve boş portu olan bir erişim switch'i seçilir; Fırat'taki `AS02` mantığı.
   - Tek switch'li binada aynı switch kullanılır ve "switch arızasına karşı korumaz" notu düşülür.
2. **Aday hedefler:**
   - Birincil dağıtım switch'i **dışındaki** bütün dağıtım switch'leri. Dağıtım katmanı olmayan kampüste: birincil çekirdek dışındaki çekirdek.
   - Başka bir binanın erişim switch'i aday değildir (karar 8). Danışman "erişim katmanı transit olabilir" derse yalnızca aday listesi genişler; algoritmanın geri kalanı değişmez.
3. **Her aday için:**
   - uzunluk = K9 (haversine × güzergâh katsayısı)
   - maliyet = uzunluk × `metre_fiyati` + `sabit_maliyet` (+ boş port yoksa yeni switch maliyeti)
4. **Sınama:** aday bağlantı modelin kopyasına eklenir; `Ctx.impact` ile her tek arıza denenir. Bina hiçbirinde çevrimdışı kalmamalıdır.
5. **Seçim:** sınamayı geçen en ucuz aday seçilir; ilk 3 aday alternatif olarak gösterilir.

**Değerlendirme deneyi (tezde kullanılabilir):** Fırat'taki 8 yedek hat geçici olarak silinir ve algoritma bu 8 bina için çalıştırılır. Önerilen hedefler, elle tasarlanmış K7 hatlarıyla (Batı→Orta, Orta→Doğu, Doğu→Orta) karşılaştırılır. Farklar raporlanır; maliyete göre daha yakın bir dağıtım seçilmesi beklenebilir.

### 8.2 Kampüs geneli öneri (isteğe bağlı)
- networkx `k_edge_augmentation(G, k=2, avail=adaylar)` fonksiyonu kullanılır. `avail` her aday kenara maliyet ağırlığı verir; bu ortamda denendi, ağırlıkla çalışıyor.
- Grafik bina düzeyinde kurulur: her bina tek düğüm, dağıtım ve çekirdek switch'leri ayrı düğüm.
- **Sınırlılıklar:**
  - Ağırlıklı 2-kenar artırma NP-zor bir problemdir; networkx **yaklaşık** bir çözüm verir. En ucuz çözüm garanti edilmez.
  - Kenar bağlılığı **düğüm** arızasını (dağıtım switch'inin çökmesini) kapsamaz. Bu yüzden sonuç 8.1'deki `Ctx.impact` sınamasından tekrar geçirilir.
  - Yalnızca K7'ye göre yedek gereken binalarla sınırlamak için grafik buna göre süzülür.
- Zaman kalmazsa kırpılır (bölüm 11).

---

## 9. İkinci sentetik örnek kampüs

**Karar (4):** Gerçek bir üniversiteye benzemeyen **kurgusal** bir kampüs: "Örnek Kampüs B (kurgusal)". Fırat'tan bilerek farklı olsun ki genelleştirme gerçekten sınansın.

| Özellik | Fırat (örnek A) | Örnek B |
|---|---|---|
| Bina sayısı | 20 | 7 (veri merkezi + rektörlük, 3 fakülte, kütüphane, spor salonu) |
| Katman | Üç katman (çekirdek–dağıtım–erişim) | **İki katman (collapsed core):** dağıtım switch'i yok, binalar doğrudan iki çekirdeğe bağlı |
| Bölge | 3 bölge, 2 yerleşke | Tek bölge |
| Kullanıcı | ~21.000 | ~4.000 (bir bina ≥ 1.500 → K7 ile yedekli) |
| Yedek hat | Komşu bölgenin dağıtımına | İkinci çekirdeğe |

- **Neden iki katman?** Kodda "dağıtım switch'i her zaman vardır" varsayımı saklıysa bu kampüs onu hemen ortaya çıkarır. Literatürde de karşılığı var: Paguigan vd. (2022) küçük yerleşkede collapsed-core önerir (`docs/kaynaklar.md`).
- **Üretim:** genel bir üretici (`scripts/ornek_kampus_uret.py`) bir kampüs tanım dosyasından (bina listesi + ayarlar) K1–K9 ile CSV üretir. Fırat'ın kendi betikleri dokunulmadan kalır.
- **Konum:** Haritada gerçek bir kuruma ait gibi görünmeyecek, boş bir alana yerleştirilir. Arayüzde ve belgelerde "kurgusal" ibaresi yer alır.
- **Kendi regresyon sayıları** (bina/cihaz/bağlantı) ilk üretimde kaydedilir ve testlere eklenir.

---

## 10. Haftalık görev listesi

Bugün 24 Kasım (Salı); açık sorular cevaplandı. 25 Kasım planın son kez gözden geçirilmesi içindir.

### H1 · 26 Kasım – 3 Aralık: Refactor + veritabanı
> **29 Kasım'da kaydırıldı:** 26–28 Kasım'da kod yazılmadı (plan ve belgeler tamamlandı). Refactor 29–30 Kasım'a, veritabanı 1–3 Aralık'a kaydı; H2 4 Aralık'ta başlar ve 6 güne sıkıştırıldı.

| Gün | Görev | Bitti ölçütü |
|---|---|---|
| 29 Kas (Paz) ✅ | `alan/geo.py` (K9 mesafe; tek kaynak), `alan/graf.py` (graph, Ctx), `alan/kampus_ayarlari.py` (Fırat varsayılanları), `alan/depo_arayuzu.py` + `depo/csv_deposu.py`; doğrulayıcı ve `main.py` yeni paketi kullanır, `main.py`'den `sys.path` kalktı; mutasyon testi `backend/`'i de kopyalar; `alan/` ve `depo/` birim testleri | 22/22, 13/13, pytest 36; `docs/dogrulama_raporu.md`, `docs/mutasyon_testi.md`, `data/dogrulama_sonuclari.json` ve API yanıtları **birebir aynı** (golden master) |
| 29 Kas (Paz) ✅ *(30 Kasım işi öne çekildi)* | `alan/kapasite.py` (`capacity_ext`, 20:1) ve `alan/senaryolar.py` (`scenarios`, `spof`, `physical_events`) taşındı; `uplinks` → `alan/graf.py`; M12 hedef dosyası `alan/kapasite.py`; VERİ maddeleri veriden (veri merkezi, çekirdek, sunucu ve dağıtım switch'leri, SRLG grupları: `Ctx.veri_merkezi`, `Ctx.sunucu_switchleri`, `Ctx.dagitimlar`); KUT/BIDB–KUT olayları ve REG sayıları doğrulayıcıda; testler `backend/tests/alan/` (genel, sentetik küçük ağ) ve `backend/tests/firat/` (REG) olarak ayrıldı | 22/22, 13/13, pytest 60; golden master (iki rapor, JSON, API yanıtları) **birebir aynı** |
| 1 Ara (Sal) ✅ *(30 Kasım'da öne çekildi)* | `docker-compose.yml`, `.env.example`, `altyapi/veritabani.py`; SQLModel tabloları (`depo/sql_modelleri.py`) + Alembic ilk göç (**taslak tabloları dahil**, Senaryo B için); kurulum adımları belgeye. **Yapılan:** `postgres:18.4-alpine`; `altyapi/yapilandirma.py` (pydantic-settings) + `veritabani.py`; 8 tablo, `bina.veri_merkezi_mi` + kısmi indeks, NO ACTION; `tests/altyapi/` (Docker kapalıyken DB testleri atlanır); ADR-014 | `docker compose up -d` → sağlıklı; `alembic upgrade head` tabloları kuruyor; `downgrade` geri alıyor; `alembic check` farksız. 22/22, 13/13, pytest 76 (Docker kapalı: 61 geçti + 15 atlandı); golden master **birebir aynı** |
| 2 Ara (Çar) ✅ *(30 Kasım'da öne çekildi)* | İçe aktarma (Fırat + sentetik katalog/kablo tohumu, TL) + Senaryo B farkının salt okunur taslak olarak yazılması. **Yapılan:** `servisler/` açıldı (`aktarim_servisi.py`, `aktarim_eslemesi.py`), `alan/fark.py`, göç 0002, `topoloji.csv`'ye `kritik` sütunu (4.2'deki kararlar) | Sayılar 20/733/763 ve 2/3/109/2/617; Senaryo B taslağında yalnız CS02 ve ilgili hatlar var (7 değişiklik). Veritabanından geri okunan satırlar CSV ile birebir aynı. 22/22, 13/13, pytest 106 (Docker kapalı: 74 + 32 atlandı); rapor dosyaları aynı |
| 3 Ara (Per) ✅ *(30 Kasım'da öne çekildi)* | Dışa aktarma + kayıpsızlık testi + `mutasyon_testi.py --veri`; `SqlDeposu`; okuma uç noktaları veritabanından (`/api/kampusler/{kod}/...`); eski adresler takma ad; `api.js` kampüs parametresi. **Yapılan:** `depo/sql_deposu.py`, `aktarim_eslemesi.py` → `depo/`; `alan/fark.py: farki_uygula` (Kanıt 4 öne çekildi); `servisler/kampus_servisi.py` (okuma mantığı `main.py`'den birebir taşındı, önbellek); `api/` açıldı (`bagimliliklar`, `semalar`, `kampus_okuma`: tek router fabrikası, eski + yeni adres); `DEPO_TURU` (sql/csv), veritabanı yoksa 503 (ADR-015) | CSV farkı yok (bayt bayt); dışa aktarılan veriyle 22/22 (JSON ve rapor aynı) ve 13/13; iki depo aynı modeli veriyor; API golden master: CSV-API = SQL-API, eski = yeni adres (`bina-sekilleri` yalnız anahtar sırası farklı). 22/22, 13/13, pytest 160 (Docker kapalı: 100 + 60 atlandı); rapor dosyaları aynı |

### H2 · 4 – 9 Aralık: CRUD API ✅ (2 Aralık'ta tamamlandı; takvimin bir hafta önünde)
| Gün | Görev | Bitti ölçütü |
|---|---|---|
| 4 Ara ✅ *(1 Aralık'ta öne çekildi; 1b)* **Yapılan:** `alan/ag_modeli.py` (`AgModeli.uygula`, `ozet`), `alan/kurallar.py` (Strategy: GECERSIZ/CAKISMA/UYARI, yalnız yeni bulgular; T4, T6), `alan/hatalar.py`, `YazilabilirDepo`/`KampusDeposu` (`SqlDeposu.uygula` tek işlem + `surum`, `SqlKampusDeposu`, `CsvKampusDeposu` 405), `servisler/topoloji_servisi.py`, `GET/POST /api/kampusler`, hata → HTTP `main.py`; `spof` arızasız çevrimdışı binayı saymaz (Fırat'ta fark yok); veritabanı hatalarından yalnız bilinen kısıtlar çevrilir (UNIQUE 409, FK ekle/güncelle 422, FK sil 409, CHECK 422; diğerleri 500 + log); bulgu kimliği (kural, öğe); ADR-017, ADR-018. pytest 218 (Docker kapalı: 135 + 83 atlandı), 22/22, 13/13, golden master aynı | `api/` router'lara bölünür + `servisler/` açılır; `AgModeli` (bellekte model, `uygula(degisiklik)`), HATA/UYARI ayrımı, genel kuralların uyarı üretmesi | Birim testleri: her genel kural için bir "bozuk" ve bir "sağlam" örnek; Fırat + Senaryo B taslağı = `data/senaryo_b/` (kanıt 4) |
| 5 Ara *(2a ✅ 1 Aralık'ta öne çekildi: hesaplanan bina sütunları saklanmaz, okumada hesaplanır — `alan/bina_hesabi.py`, `SqlDeposu.binalar`, içe aktarma denetimi, `KampusAyarlari.yedek_hat_esigi`; Fırat yeniden içe aktarıldı, dışa aktarılan 5 CSV bayt bayt aynı; ADR-019. pytest 234 (Docker kapalı: 148 + 86 atlandı), 22/22, 13/13, golden master aynı)* *(2b ✅ 2 Aralık'ta öne çekildi: `POST/PATCH/DELETE /api/kampusler/{k}/binalar` (`api/binalar.py`); `alan/bina_degisiklikleri.py` (K9 uzunlukları, zincirli silme 409 + `?zincir=true`); kurallar `tek-veri-merkezi` (409), `K7-yedek-hat-eksik`, `K2-ap-eksik`, `K5-switch-eksik` (UYARI); `AgModeli` "sonra" modelinde hesaplanan bina sütunlarını yeniler; yanıtta `ap_onerilen`/`sw_onerilen`; DTO sınırları 422; ADR-020. Kampüs PATCH/DELETE ve `GET .../binalar/{kod}` yapılmadı. pytest 312 (Docker kapalı: 178 + 134 atlandı), 22/22, 13/13, golden master aynı)* | Kampüs ve bina CRUD (bina taşınınca K9 uzunlukları yeniden hesaplanır; içi dolu binada 409 + liste, onayla `?zincir=true`) | Uç nokta testleri; Fırat REG bozulmuyor |
| 6 Ara *(3a ✅ 2 Aralık'ta öne çekildi: `POST/PATCH/DELETE /api/kampusler/{k}/cihazlar` + `GET .../cihazlar/oneri` (`api/cihazlar.py`); `alan/cihaz_onerisi.py` (kod, ad, IP; şablonlar `KampusAyarlari.yonetim_*`); kurallar `T8-ip-gecersiz` (422), `T8-ip-cakisma` (409), `cihaz-bina-kat` (422); model istekte ya da türün varsayılanı (`cihaz.katalog_id`, `AgModeli.cihaz_modelleri`); bağlı cihaz silme 409 + `?zincir=true`; `GET /api/kampusler/{k}/katalog/cihazlar` (H2-K13); IP önerisi + IP boş bırakılabilir (H2-K12, Alembic 0003); ADR-021. pytest 388 (Docker kapalı: 216 + 172 atlandı), 22/22, 13/13, golden master aynı. Cihaz taşıma ✅ ayrı commit: `PATCH .../cihazlar/{kod}` `bina`; `alan/cihaz_tasima.py`; CS02 → KUT = Senaryo B (fark: 6 dayanak metni), kablo türü depoda yenilenir; ADR-021 eki; pytest 398 (Docker kapalı: 223 + 175 atlandı). 3b ✅: port doluluğu (`alan/port_dolulugu.py`, H2-K6), kural `port-dolu` (409, yalnız kablosu eklenen/modeli değişen cihaz), `GET .../cihazlar/{kod}` (model + port); dolu AP'ye kablo reddediliyor (`test_firat_port.py`); ADR-021 eki 2; pytest 412 (Docker kapalı: 235 + 177 atlandı))* | Cihaz CRUD + katalog + port kontrolü + kod/IP önerisi | Dolu switch'e bağlantı reddediliyor (test) |
| 7 Ara *(4a ✅ 2 Aralık'ta öne çekildi: `POST/PATCH/DELETE /api/kampusler/{k}/baglantilar` (`api/baglantilar.py`); tür/yön/hız uçlardan (`alan/baglanti_turu.py`, H2-K4; ACCESS → CORE izinli); rol eksik olana göre; PATCH yalnız yedek (yer değiştirme) ve SRLG; kurallar `T5-ayni-kablo`, `ust-hat-siniri` (409); `GET .../katalog/kablolar`; ADR-023. pytest 459 (Docker kapalı: 264 + 195 atlandı), 22/22, 13/13, golden master aynı. 4b ✅: Alembic 0004 `kablo_turu.azami_uzunluk_m` (tasarım varsayımı), `kablo-mesafe` UYARI, kablo türü tek kaynak `alan/kablo_turu.py`, durum kuralları `SPOF`, `20:1-asimi`, `port-asimi`, `GET .../uyarilar` (Fırat 25 SPOF + 9; CSV = SQL), yazma 0,2–0,5 sn; ADR-022; pytest 478 (Docker kapalı: 278 + 200 atlandı))* | Bağlantı CRUD + kablo türü + otomatik uzunluk | Yeni binalar arası hat K9 ile doğru uzunlukta (test) |
| 8 Ara *(kısmen ✅ 2 Aralık: `/uyarilar` (4b) ve performans ölçümü (yazma 0,2–0,5 sn, `/uyarilar` 0,28 sn; ADR-022). Kalan `/dogrulama`, `/yedeklilik`, `/kapasite` → H3 tamponu (16 Ara); CSV uç noktaları → H4 (22 Ara, ikinci kampüsün içe aktarılması); bölüm 12, "H2'den kalanlar")* | `/uyarilar`, `/dogrulama`, `/yedeklilik`, `/kapasite`; performans ölçümü; CSV içe/dışa aktarma uç noktaları + satır numaralı hata raporu | Fırat'ta tam analiz < 1 sn (ölçüm kaydedilir); bozuk CSV'de hiçbir satır yazılmıyor (test) |
| 8 Ara (ek) ✅ *(1 Aralık'ta öne çekildi; ayrıca birincil hattı olmayan bina atlanır, yeni binada KeyError yok; 2 Aralık 4c: yalnız HİÇ hattı olmayan bina atlanır, yalnız yedeği kalan binada yedek birincil sayılır. Golden master farkı: yok)* | `capacity_ext`: yalnız yedek hattı bağlı dağıtım switch'lerini de dağıtım tablosuna ekle (aktif-aktif yükü görünsün); golden master bilinçli olarak güncellenir, farkı açıklanır | `test_kapasite.py`'de D2 tabloda ve aktif-aktif yükü 0,08 Gbps (şimdiki `"D2" not in d` beklentisi tersine çevrilir); golden master farkı gösterilip açıklanır (Fırat'ta her dağıtımın birincil binası olduğu için fark çıkmaması beklenir; çıkarsa nedeni yazılır) |
| 9 Ara *(kısmen ✅ 2 Aralık, H2 kapanışı: bütün testler yeşil; OpenAPI Türkçe özet/açıklama/hata kodları + `tests/api/test_openapi.py`; eski adreslerin bölünen etiketi düzeltildi. `maliyet.py` → H4 (18 Ara, maliyet tahmini ile birlikte))* | Test tamamlama, OpenAPI açıklamaları, `maliyet.py` ilk sürüm | Bütün testler yeşil; `/docs` sayfası Türkçe açıklamalı |

### H3 · 10 – 16 Aralık: Düzenleme arayüzü (mantıksal topoloji ekranı + harita + 3B panel)

> **7 Aralık 2026:** Bu tablonun yerini `docs/arayuz_tasarimi.md` bölüm 9 aldı (P0–P11, 8–16 Aralık; kararlar K1–K14, ADR-026…030). Aşağıdaki satırlar tarihçe için duruyor; içerikleri (Fırat sabitlerinin kaldırılması, eski adreslerin kaldırılması, `GET binalar/{kod}`) yeni parçalara dağıtıldı.
| Gün | Görev | Bitti ölçütü |
|---|---|---|
| 10 Ara | Kampüs seçici + görünüm sekmeleri (Mantıksal · Harita · 3B); frontend'deki Fırat sabitlerinin kaldırılması (bölüm 1.4) | Fırat 2B/3B görünümü birebir aynı; sabitlerde `BIDB`/`MUH`/`REK` kalmadı (grep) |
| 11 Ara | **React Flow ekranı iskeleti:** cihazlar düğüm, bağlantılar kenar, bina grupları (katlanır), katmanlara göre otomatik yerleşim; seçili öğe görünümler arası paylaşılır | Fırat'ın 733 cihazı ve 763 bağlantısı açılıyor; gruplar katlanıp açılıyor; ekran akıcı (ölçülür) |
| 12 Ara | Cihaz kataloğu paneli + **sürükle-bırak ile cihaz ekleme** + cihaz silme + port doluluk göstergesi | Katalogdan bırakılan cihaz kaydediliyor ve haritadaki bina panelinde de görünüyor |
| 13 Ara | **Kablo çekme** (bağlantı noktasından sürükleme), kablo türü seçimi, boş port kontrolü, K9 uzunluğu; kablo silme | Dolu switch'e kablo çekilemiyor (arayüz + API 422); binalar arası hattın uzunluğu gösteriliyor |
| 14 Ara | Haritada bina ekle/düzenle/sil (karar 7 onay penceresi dahil) + uyarı paneli + tıklayınca odaklanma (her görünümde) | Haritadan eklenen bina mantıksal ekranda boş grup olarak çıkıyor; yedeksiz bina eklenince uyarı anında çıkıyor |
| 15 Ara | 3B: yan panelden form ile cihaz ekleme; yeni binalar şablonla; bölgeler veriden; çakışma testi yeni binalarla | 3B'den eklenen cihaz mantıksal ekranda görünüyor; `bina_cakisma_testi.mjs` geçiyor |
| 16 Ara | Eski API adreslerinin kaldırılması (karar 9) + tampon gün + danışmana kısa gösterim | Uçtan uca senaryo: haritada bina → mantıksal ekranda cihaz ve kablo → uyarı → 3B'de görünüm; kodda `/api/binalar` gibi eski adres kalmadı (grep) |

### H4 · 17 – 23 Aralık: Taslak, öneri, maliyet, ikinci kampüs
| Gün | Görev | Bitti ölçütü |
|---|---|---|
| 17 Ara | Taslak uç noktaları (tablolar H1'de kuruldu); yazma uç noktalarına `?taslak=`; salt okunur taslak koruması | Taslaktaki değişiklik asıl tabloyu değiştirmiyor; Senaryo B onaylanamıyor (test) |
| 18 Ara | Karşılaştırma (iki modeli analiz et, farkı çıkar) + maliyet tahmini (TL) | `/karsilastir` önce/sonra sayılarını doğru veriyor; Senaryo B karşılaştırması doğrulama raporundaki A/B sonuçlarıyla aynı (test) |
| 19 Ara | Taslak şeridi + karşılaştırma ekranı + onayla/vazgeç/geri al | Taslak onaylanınca harita ve uyarılar güncelleniyor |
| 20 Ara | Yedek hat önerisi (8.1) + uç nokta + Fırat geri bulma deneyi | 8 binanın her biri için geçerli öneri; deney tablosu `docs/`'a |
| 21 Ara | Öneri arayüzü ("Taslağa ekle"); zaman kalırsa 8.2 | Öneri taslağa eklenip karşılaştırmada görünüyor |
| 22 Ara | İkinci örnek kampüs: genel üretici + içe aktarma | Örnek B 2B/3B'de açılıyor; genel kurallar çalışıyor |
| 23 Ara | Örnek B'de çıkan Fırat varsayımı hatalarının düzeltilmesi | İki kampüste bütün testler yeşil |

### H5 · 24 – 31 Aralık: Test, rapor, teslim
| Gün | Görev | Bitti ölçütü |
|---|---|---|
| 24 Ara | Elle uçtan uca test senaryoları (her UC için bir senaryo), hata düzeltme | Senaryo listesi ve sonuçları belgede |
| 25 Ara | Eksik testler, performans, kurulum belgesi (sıfırdan kurulum denemesi) | Temiz klasörde kurulum belgesiyle çalışıyor |
| 26 Ara | Belgeler: mimari, kullanım durumları durumu, kaynaklar (fiyatlar), diyagram görselleri | Belgeler kodla tutarlı |
| **27 Ara** | **Kod dondurma:** etiket `v1.0`; sonrasında yalnız kritik hata düzeltmesi | `git tag v1.0` |
| 28–30 Ara | Bitirme raporu, sunum, ekran görüntüleri ve demo videosu | Rapor ve sunum taslağı tamam |
| **31 Ara** | **Teslim** | — |

---

## 11. Riskler, kırpma sırası, kararlar

### 11.1 Riskler
| Risk | Etki | Önlem |
|---|---|---|
| Taşıma sırasında doğrulama sonucunun sessizce değişmesi | Danışmana sunulan 22/22 güvenilmez olur | Her adımda rapor için `git diff` boş olmalı; kayıpsızlık testi otomatik |
| Veritabanı ve ORM öğrenme eğrisi | H1 kayar | Tek tablo ile başla; Alembic'i ilk gün kur; tampon gün 16 Aralık |
| Her değişiklikte tam analiz yavaş | Arayüz takılır | `articulation_points`/`bridges`; sürüme göre önbellek; ikili arıza (S6) yalnız raporda |
| Taslak mantığının karmaşıklığı | H4 yetişmez | Değişiklik listesi yaklaşımı; geri al yalnız "son değişiklik" |
| Saklı Fırat varsayımları | İkinci kampüste hatalar | Örnek B bilerek iki katmanlı; H4'te bir gün yalnız bunun için |
| Birim fiyatların kaynağı yok | Maliyet tahmini sorgulanır | Hepsi TL ve "Kasım 2026 tasarım varsayımı" etiketli; arayüzde "tahmini, sentetik" ibaresi; kaynak bulunursa `fiyat_kaynagi` alanına künye yazılır ve `docs/kaynaklar.md`'ye eklenir |
| 3B'de yeni binaların çakışması | Görsel bozulma | Çakışma testi her kampüs için; yeni bina en az 8 m kuralı uyarısı |
| Mantıksal ekranda 733 düğüm kalabalık ya da yavaş | Ekran kullanılmaz hâle gelir | Bina grupları varsayılan katlı; yalnız açılan grubun cihazları çizilir; 11 Aralık'ta ölçülür |
| React Flow öğrenme eğrisi | H3 kayar | 11 Aralık yalnız iskelete ayrıldı; düzenleme özellikleri 12–13 Aralık'a bölündü |
| Docker/PATH sorunları | Kurulum aksar | `.env.example`, adım adım belge; komutlar tam yolla |
| Tek kişi, 5 hafta | Kapsam yetişmez | Aşağıdaki kırpma sırası |

### 11.2 Kırpma sırası (ilk kırpılacak en üstte)
1. OSM'den bina şekli içe aktarma (yeni kampüste şablon şekil yeterli)
2. **3B panelden cihaz ekleme** (3B salt görüntülemeye döner; cihaz mantıksal ekrandan eklenir, ADR-013)
3. Kampüs geneli öneri (`k_edge_augmentation`, 8.2)
4. Katalog ve kablo türü düzenleme ekranı (tohum veri + API yeterli)
5. Kapasite senaryosu (UC-12) arayüzü
6. CSV içe aktarmanın arayüzü (komut satırı aracı kalır)
7. Taslakta "geri al" (yalnız vazgeç/onayla kalır)
8. Bölge/yerleşke filtreleme (UC-02)

**Kırpılmayacak çekirdek:** veritabanı + kayıpsız aktarım, CRUD API, mantıksal topoloji ekranında düzenleme (cihaz ve kablo), haritada bina ekleme, uyarı paneli, taslak karşılaştırma ve onay, bina bazında yedek hat önerisi, temel maliyet tahmini, ikinci örnek kampüs.

### 11.3 Kararlar (açık soru kalmadı)

Bütün sorular 24 Kasım 2026'da cevaplandı:

| # | Soru | Karar |
|---|---|---|
| 1 | ORM | SQLModel |
| 2 | Senaryo B | Fırat'a bağlı, salt okunur taslak; `data/senaryo_b/` regresyon için kalır |
| 3 | Fiyatlar | TL, "Kasım 2026 tasarım varsayımı"; kaynak bulunursa eklenir |
| 4 | İkinci kampüs | Kurgusal ad ve konum |
| 5 | Düzenleme | Asıl düzenleme mantıksal topoloji ekranında (React Flow); haritada bina ekleme; 3B'de panelden form ile cihaz ekleme (29 Kasım'da güncellendi; ilk hâli: yalnız 2B, 3B salt görüntüleme) |
| 6 | Port aşımı | Yeni kabloda HATA; içe aktarılan veride UYARI |
| 7 | İçinde cihaz olan bina silme | Önce onay istenir; onaylanınca cihaz ve bağlantılarıyla birlikte silinir |
| 8 | Yedek hat hedefleri | Şimdilik yalnız dağıtım/çekirdek switch'i |
| 9 | Eski API adresleri | 16 Aralık'ta (H3 sonu) kaldırılır |
| 10 | Adreslerde kampüs | Kampüs kodu: `/api/kampusler/firat/...` |

**Danışmana sorulacak (projeyi beklemeye almaz):** Yedek hat başka bir binanın switch'ine bağlanabilir mi (erişim katmanı transit)? *(H2'de bu bağlantı şimdilik 422; cevap "evet" olursa UYARI olur: bölüm 12, H2-K4.)* Cevap "evet" olursa yalnızca yedek hat önerisinin aday listesi genişler (bölüm 8.1). Bu soru `CLAUDE.md`'deki "Açık kararlar" bölümünde de var.

---

## 12. H2 kararları (1–2 Aralık 2026)

> **Adlandırma (2 Aralık):** Bu kararlar **H2-K1 … H2-K15** diye yazılır. Neden? **K1–K9** adları projede zaten topoloji kurallarına aittir (`docs/topoloji.md`: K2 AP sayısı, K7 yedek hat, K9 fiber uzunluğu …). Kod yorumlarında "karar K10", "(K12)" gibi geçen karar referansları aynı gün H2-K… olarak düzeltildi. "K9" düz yazılmışsa topoloji kuralıdır (fiber uzunluğu), "H2-K9" yazılmışsa bu bölümdeki karardır (yalnız yeni bulgular).

Her satır: karar · kısa gerekçe · ilgili ADR · durum (2 Aralık).

| # | Karar | Gerekçe | ADR | Durum |
|---|---|---|---|---|
| H2-K1 | Yazma = değişiklik listesi; depoda tek `uygula(liste)` (Command). | H4'te taslak onayı aynı yoldan geçer; ikinci yazma yolu yazılmaz. | ADR-017 | ✅ 1b |
| H2-K2 | CSV deposu salt okunur, yazmada 405; bellek içi sahte depo yalnız `tests/`. | `data/` (golden master) bozulmasın; yeniden başlatınca kaybolan "yazılmış gibi" değişiklik (sessiz kayıp) olmasın. | ADR-017 | ✅ 1b |
| H2-K3 | Bina sütunları saklanan / hesaplanan diye ayrılır; hesaplananlar okumada üretilir. | Cihaz/bağlantı değişince bayatlayan ikinci kopya olmasın (tek doğruluk kaynağı). | ADR-019 | ✅ 2a |
| ↳ ek | **K1–K4 ara değerleri:** `eszamanli`, `cihaz`, `kablolu`, `port` saklanmaz; `kullanici` + `KampusAyarlari`'ndan hesaplanır; BIDB'de `elle_degerler`. | Kural girdisi saklanır, sonucu değil. | ADR-019 | ✅ 2a |
| ↳ ek | **ap/sw:** ikisi de verilir: `ap`/`sw` = sayılan, `ap_onerilen`/`sw_onerilen` = K2/K5 hedefi; sayılan < öneri → UYARI. | Envanter (ne var) ile tasarım hedefi (ne olmalı) ayrı görünür. | ADR-019, ADR-020 | ✅ 2a/2b |
| ↳ ek | **Kayıpsızlık:** dışa aktarma hesaplanan sütunları cihaz/bağlantılardan yeniden üretir; içe aktarma bunları saklamaz ama denetler. | Kanıt 1 "dosya aynı" iken "hesap doğru" kanıtına dönüşür (Fırat'ta 5 CSV bayt bayt aynı). | ADR-019 | ✅ 2a |
| ↳ ek | **kural_yedek:** saklanmaz, K7 kuralından üretilir. | Metin de kuralın sonucudur. | ADR-019 | ✅ 2a |
| H2-K4 | Bağlantı türü ve yönü uç türlerinden çıkarılır (kullanıcı seçmez). Tabloda tanımsız eşleşme 422 ("tanımsız bağlantı türü"): ACCESS↔ACCESS farklı binada, DISTRIBUTION↔DISTRIBUTION vb. **Erişim katmanı transit** danışmana soruldu; onaylanırsa 422 yerine UYARI ("erişim katmanı transit"); bunun için `uplinks()` ve `capacity_ext` uyarlanmalı. | HATA = fiziken imkânsız/tutarsız; UYARI = mümkün ama kötü tasarım. | ADR-011 eki (parça 4), ADR-023 | ✅ 4a (tablo; ACCESS → CORE izinli; transit 422) |
| H2-K5 | Aynı iki cihaz arasında aynı türde ikinci kablo 409. | Doğrulayıcının T5 kuralıyla aynı. | ADR-018, ADR-023 | ✅ 4a (`T5-ayni-kablo`) |
| H2-K6 | Port sayımı: kapasite = katalog port + uplink sayısı; her kablo 1 port. Hıza göre port ayrımı zaman kalırsa; port numaraları (Gi0/1) kapsam dışı. | Basit, açıklanabilir; Fırat katalog içinde kalıyor (en çok erişimde 11×1G + 3×10G, dağıtımda 11×10G + 2×40G). | ADR-021 eki 2 | ✅ 3b (kural `port-dolu` 409; detay `GET .../cihazlar/{kod}`) |
| H2-K7 | Kablo–mesafe sınırı `kablo_turu.azami_uzunluk_m`'de (göçle). Değerler tasarım varsayımı: Cat6 100 m, OM4 10G 400 m, OM4 40G 150 m, OS2 10.000 m; `docs/kaynaklar.md`'de bekleyenlere eklenir, kaynak uydurulmaz. | Sınır koda değil veriye; kaynak bulunursa yalnız değer değişir. | ADR-022 | ✅ 4b (Alembic 0004, `kablo-mesafe` UYARI) |
| H2-K8 | DELETE yanıtı 200 + `{uyarilar, ozet}` (204 değil). | Kablo silmenin asıl sonucu "bina artık SPOF" uyarısıdır; 204 bunu taşıyamaz. | ADR-018 | ✅ 2b/3a |
| H2-K9 | Yanıtta yalnız bu değişikliğin getirdiği yeni bulgular + önce→sonra özet; bulgu kimliği (kural, öğe). | Fırat'taki 25 SPOF her yanıtta tekrar edilmez; eski sorun ilgisiz yazmayı engellemez. | ADR-018 | ✅ 1b |
| H2-K10 | 404 adresteki kayıt yok; 422 gövde tek başına geçersiz (başka kampüsün ucu dahil); 409 mevcut durumla çakışma (kod/IP var, dolu port, yinelenen kablo, onay gerektiren silme); 405 CSV deposu. | Arayüze ne yapılacağını söyler: 422'de form düzeltilir, 409'da durum değişmeli. | ADR-018 | ✅ 1b |
| H2-K11 | Kod, tür ve bağlantı uçları değiştirilemez; sil + ekle. | Taslakta (H4) kod anahtardır. | ADR-020, ADR-021, ADR-023 | ✅ bina/cihaz/bağlantı (422) |
| H2-K12 | Cihaz kodu verilmezse üretilir; IP boş bırakılabilir. | Mantıksal ekranda sürükle-bırak ile hızlı ekleme. | ADR-021 | ✅ 3a — **değişti** (aşağıda) |
| H2-K13 | Katalog adresi `/api/kampusler/{k}/katalog/{cihazlar,kablolar}` (genel + o kampüse özel). | Katalog hep bir kampüs açıkken istenir; kampüse özel model o kampüste görünür. | ADR-021, ADR-023 | ✅ cihazlar (3a), kablolar (4a) |
| H2-K14 | `/uyarilar` parça 4'te; `/dogrulama`, `/yedeklilik`, `/kapasite`, CSV uç noktaları ve `maliyet.py` H3 tamponuna / H4'e. | H2'nin 6 günü CRUD ve kurallara yetsin. | ADR-022 | ✅ `/uyarilar` (4b); diğerleri ⏳ |
| H2-K15 | Bağlantısı olan cihaz silinirken 409 + liste; `?zincir=true` ile tek işlemde (bina silmeyle aynı). | Dağıtım switch'inin kazara silinmesini önler; arayüz tek onay penceresi kullanır. | ADR-021 | ✅ 3a |

**2 Aralık cihaz soruları:**
- **Silme:** H2-K15.
- **Cihaz taşıma:** evet; 3a'nın sonunda ayrı commit. K9 uzunlukları, bina içi/arası durumu ve kablo türü (çok modlu ↔ tek modlu) tek işlemde güncellenir. Kabul testi: CS02 → KUT = `data/senaryo_b/`; kablo türü farkı (Senaryo B'deki bilinen eksiklik) ayrıca raporlanır. ✅ 2 Aralık: satırlar Senaryo B ile aynı, fark yalnız 6 hattın dayanak metni; L0001/L0009/L0011 tek modlu fibere geçer; bilinen eksiklik kapandı (ADR-021 eki)
- **Katalog modeli:** istekte seçilir, yoksa türün varsayılanı (katalogda o türün ilk kaydı); türü uymayan model 422. ✅ 3a (ADR-021)

**Uygulanırken değişenler:**
- **H2-K12 (2 Aralık):** IP önerisi eklendi; IP yine de boş bırakılabilir. Gerekçe: yeni cihazlar Fırat düzenini sürdürür (`MUH-AP065` → `10.2.3.65`); şablonlar `KampusAyarlari`'nda; öneri yazma kilidi içinde üretilir. Gövdede `"yonetim_ip": null` = IP'siz cihaz, alan gönderilmezse öneri. Alembic 0003 `cihaz.yonetim_ip`'yi boş bırakılabilir yaptı; IP'siz cihazda T8 bulgu üretmez (ADR-021).
- **H2-K13 (2 Aralık):** ilk uygulamadaki `/api/katalog/cihazlar` kaldırıldı, adres kampüsün altına taşındı.
- **ADR numaraları kaydı:** planda kablo–mesafe sınırı ADR-020 olacaktı; 2b (bina yazma) ADR-020, 3a (cihaz yazma) ADR-021 oldu. Kablo–mesafe sınırı **ADR-022** olacak; bu yüzden 4a'nın kararı (bağlantı yazma) ADR-023 oldu.

**H2 kırpma sırası** (ilk kırpılacak en üstte): (1) kablo–mesafe uyarısı (H2-K7), (2) bağlantı PATCH, (3) taşımada K9 yeniden hesabı, (4) kod üretimi.
**Kırpılmaz:** dolu port, kampüsler arası denetim (ADR-014), zincirli silme, değişiklik listesi, önbellek temizliği, saklanan/hesaplanan ayrımı.

### H2'den kalanlar (2 Aralık, H2 kapanışı)

H2'de "zaman kalırsa / sonraya" diye ertelenen her şey ve kaldığı hafta. Kırpma sırası bölüm 11.2 ve H2 kırpma sırası (yukarıda) geçerlidir.

| İş | Nereden | Kaldığı yer |
|---|---|---|
| `/dogrulama`, `/yedeklilik`, `/kapasite` uç noktaları | H2-K14 | H3 tamponu (16 Ara) |
| Kampüs PATCH/DELETE (ad, açıklama, ayarlar; silme) | plan bölüm 5, 2b notu | H3 (10 Ara, kampüs seçici ile) |
| `GET .../binalar/{kod}` (tek bina detayı) | 2b notu | H3 (14 Ara, haritada bina düzenle) |
| CSV içe/dışa aktarma uç noktaları + satır numaralı hata raporu | H2-K14, 8 Ara | H4 (22 Ara, ikinci kampüsün içe aktarılması); komut satırı aracı var; arayüzü kırpma 6. |
| `maliyet.py` (envanter ve taslak maliyeti) | H2-K14, 9 Ara | H4 (18 Ara); kablo türü `SqlDeposu.baglanti_kablo_turleri` / `AgModeli.kablo_turu`'ndan |
| Doğrulayıcının T8'i IP'siz cihaza göre (H2-K12) ve Fırat'a özgü beklenen değerler (733, 108, 13.517) | ADR-021, CLAUDE.md | H4 (22–23 Ara, ikinci kampüs) |
| Erişim katmanı transit: 422 → UYARI (`uplinks()`, `capacity_ext` uyarlanır) | H2-K4, ADR-011 | Danışman cevabına bağlı; gelirse H4 (23 Ara) |
| Hıza göre port ayrımı (1G kablo 10G porta) | H2-K6 | Zaman kalırsa (H4 sonu); kırpılabilir |
| Katalog ve kablo türü ekleme/düzenleme (POST/PATCH) | ADR-021 | Kırpma 4.; zaman kalırsa H4 |
| Bakır AP kablosunun 100 m sınırı (bina içi uzunluk tanımsız) | ADR-022 | Gelecek çalışma |
| Üçten fazla / aktif-aktif üst hat (en fazla iki üst hat sınırı) | ADR-023 | Gelecek çalışma |
| Eski `/api/...` adreslerinin kaldırılması | karar 9 | H3 (16 Ara; plan) |

