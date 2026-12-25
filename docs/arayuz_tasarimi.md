# Arayüz tasarımı (H3–H4)

> **Danışman geri bildirimi (7 Aralık 2026):** Altyapı iyi; görsel taraf güzel ve profesyonel olsun.
>
> **Karar (7 Aralık 2026):** İlk taslakta 10 ekran vardı. "Canlı durum" ve "Zaman çizelgesi" ayrı ekran olmaktan çıkarıldı; içerikleri ilgili ekranlara taşındı. "Analiz" grafikli bir pano olarak ayrı ekran kaldı. **Sonuç: 7 ana ekran + Ayarlar.**

Bütün veriler sentetiktir. Arayüzde "sentetik" ibaresi korunur (CLAUDE.md, değişmez kural 1).

---

## 1. Tasarım dili

### Tema ve renkler

Koyu tema, "ağ izleme merkezi" havası.

| Rol | Renk |
| --- | --- |
| Zemin | `#0B1220` |
| Panel | `#111A2E` |
| İkinci panel | `#0E1628` |
| Kenar | `#1E2A44` |
| Metin | `#E6EDF7` |
| İkincil metin | `#8B9BB8` |
| Vurgu: tek modlu fiber, birincil eylem | `#38BDF8` |
| Vurgu: dağıtım | `#7DD3FC` |

### Durum renkleri (her ekranda aynı)

| Durum | Renk |
| --- | --- |
| Yedekli | `#34D399` |
| Uyarı / yedeksiz | `#FBBF24` |
| SPOF / çevrimdışı / arıza | `#F87171` |
| Taslakta değişen | `#A78BFA` |

### Yazı tipleri

| Kullanım | Yazı tipi |
| --- | --- |
| Metin | Inter |
| Başlık | Space Grotesk |
| Kodlar (`MUH-AS01`, `L0047`) | JetBrains Mono |

### Kablo çizimi

| Özellik | Anlamı |
| --- | --- |
| Çizgi biçimi | Birincil düz, yedek kesikli |
| Kalınlık | Hız (1G ince, 40G kalın) |
| Renk | Kablo türü: tek modlu mavi, çok modlu mor, bakır gri |

SPOF olan cihaz ya da kablo **kırmızı halka** ile işaretlenir.

### Erişilebilirlik

- Metin kontrastı ≥ 4.5:1
- Tıklanır alanlar ≥ 44 px
- İkon düğmelerinde `aria-label`

---

## 2. Ortak iskelet (her ekranda)

Üst çubukta soldan sağa:

| Öğe | Açıklama |
| --- | --- |
| Kampüs seçici | "Fırat · sentetik ▾" |
| Sekmeler | Mantıksal, Harita, 3B, Uyarılar, Analiz, Katalog, Taslaklar |
| Sağlık sayaçları | SPOF, yedeksiz bina, 20:1 aşımı, çevrimdışı bina; her yazmadan sonra canlı güncellenir |
| "Taslak modu" düğmesi | |
| Ayarlar ikonu | Ayarlar ekranını açar |

---

## 3. Nerede ne eklenir?

| İş | Ekran | Nasıl |
| --- | --- | --- |
| Bina ekle / taşı | Harita | "+ Bina ekle" → haritaya tıkla → form; taşımak için sürükle |
| Cihaz ekle | Mantıksal | Sol katalog paletinden sürükleyip bina grubuna bırak (kod / IP / model otomatik) |
| Cihaz ekle (alternatif) | 3B | Binaya tıkla → yan panel formu |
| Kablo ekle | Mantıksal | Cihaz kenarındaki noktadan diğer cihaza sürükle (tür / hız / uzunluk / rol otomatik); bağlanamayacak cihazlar sürüklerken soluk |
| Düzenle / sil | Seçili öğe → sağ panel | İçi dolu silmede onay penceresi (409 listesi → `?zincir=true` ile onay) |
| Yeni cihaz modeli | Katalog | |

---

## 4. Ekranlar (öncelik sırasıyla)

| # | Ekran | Hafta | Not |
| --- | --- | --- | --- |
| 1 | Mantıksal topoloji | H3 | En önemli |
| 2 | Harita 2B | H3 | |
| 3 | Uyarılar | H3 | |
| 4 | Katalog | H3 | |
| 5 | Analiz panosu | H3 sonu / H4 | |
| 6 | 3B | H3 | Kırpılabilir |
| 7 | Taslaklar (+ Geçmiş) | H4 | |
| + | Ayarlar | H4 | İkon menüsünden |

### 4.1 Mantıksal topoloji (H3, en önemli)

- React Flow.
- Katmanlı yerleşim: çekirdek üstte, dağıtım ortada, bina grupları altta.
- Bina grupları açılır / kapanır (733 cihaz tek seferde gösterilmez).
- Sol katalog paleti; port doluluk çubuğu; sağ panelde seçili cihaz.
- **Arıza simülasyonu:** cihaz / kablo → "Arıza simüle et" → `/senaryo`. Etkilenen binalar kırmızı, yedeğe geçenler vurgulu. Gerçek veri değişmez. Aynı durum Harita ve 3B'de de görünür.
- **Canlı durum:** seçili cihaz panelinde "Çalışıyor / Çalışmıyor" düğmesi. `cihaz.durum` alanını değiştirir, kaydedilir, Geçmiş'e yazılır. Simülasyondan farkı: bu gerçek durumdur. Otomatik telemetri gelecek çalışmadır.

### 4.2 Harita 2B (H3)

- Mevcut Leaflet ekranı geliştirilir.
- Binalar durum renginde.
- Bina ekle / taşı.
- Fiber hatlar (yedek kesikli).
- OSM atfı görünür.

### 4.3 Uyarılar (H3)

- `/uyarilar` listesi; kurala göre gruplu ve filtreli.
- "Göster" ile ilgili cihaza gidilir.
- Seçili uyarının açıklaması + "Nasıl düzeltirim?" ipucu.
- Açıklama = bulgunun `mesaj`ı, önem = `seviye`; ipucu kuralın kendisinden gelir (`alan/kurallar.py: Kural.ipucu`, P6a). Arayüz ipucunu yalnız gösterir.

### 4.4 Katalog (H3)

- Cihaz modeli kartları: port, fiyat ("Kasım 2026 tasarım varsayımı"), kullanım sayısı.
- Kablo türleri tablosu (azami uzunluk "tasarım varsayımı").
- "Yeni model" formu: `POST katalog/cihazlar` (P7a, ADR-033). Yalnız ekleme; yeni model o kampüse özel; korunan kampüste kapalı. Düzenleme ve silme gelecek çalışma.

### 4.5 Analiz panosu (H3 sonu / H4)

- Hazır senaryolar: bir dağıtım, iki çekirdek, bir binanın iki hattı, ortak kanal (SRLG), bina yangını.
- Sonuç kartları: çevrimdışı bina, kaybedilen AP, yedeğe geçen bina.
- Etkilenen bina tablosu.
- Binalara göre 20:1 grafiği (eşik çizgisiyle).
- Dağıtım arızası tablosu.

### 4.6 3B (H3, kırpılabilir)

- Mevcut Three.js sahnesi korunur (gerçek bina şekilleri).
- Eklenecekler: durum renkleri, arızada kırmızı, binaya tıkla → yan panel ~~+ basit cihaz ekleme formu~~.
- **Kırpıldı (8 Aralık, Tuğba): 3B'de basit cihaz ekleme formu.** Proje kuralı: **düzenleme yalnız 2B'de (Mantıksal, Harita); 3B görüntülemedir.** 3B yan panelinde yazma düğmesi (Düzenle / Taşı / Sil, cihaz ekleme) yoktur; yerine aynı seçimle Harita'yı açan "Harita'da düzenle" bağlantısı vardır. Gerekçe: tek düzenleme yeri kullanıcıya ve teste sadelik getirir; 3B sahnesi ağır (başsız tarayıcıda yazılımla çizilen WebGL ana iş parçacığını meşgul ediyor, P5b'de 3B'deki düzenleme e2e adımı zamanlamaya bağlı düştü). Simülasyon ("Arızalı yap") yazma değildir, 3B'de kalır.
- Katlara ayırma: zaman kalırsa.
- **Kablolar (25 Aralık, ADR-041, ADR-042):** 2B'de yol güzergâhı boyunca; 3B'de çatıdan çatıya ışık kemeri, yol yalnız "Fiziksel güzergahı göster" ile. Varsayılan nötr açık mavi, bina seçilince kablo türü rengi (OS2 sarı), yedek kesikli. 3B gece açılır. Mantıksal ekranın renkleri (bölüm 1) değişmedi.

### 4.7 Taslaklar (H4)

İki sekme:

| Sekme | İçerik |
| --- | --- |
| Taslaklar | Değişiklik listesi (eklenen / değişen / silinen), önce → sonra sayaçlar, topoloji farkı, yedek hat önerisi ("hayalet çizgi"), maliyet, onayla / sil |
| Geçmiş | Olay günlüğü listesi (canlı durum değişiklikleri dahil) ve sürümlere göre SPOF grafiği (ayrıntı aşağıda) |

**Karar (7 Aralık 2026): Geçmiş sekmesi = olay günlüğü (seçenek A).**

- Her başarılı yazmada aynı işlemde bir günlük tablosuna bir kayıt yazılır:

  | Alan | İçerik |
  | --- | --- |
  | Değişiklikler | Uygulanan değişiklik listesi |
  | Zaman | Yazmanın zamanı |
  | Sürüm | Kampüs sürümü (`kampus.surum`) |
  | Özet | Önce → sonra: `spof`, `yedeksiz_bina`, `asiri_abonelik_20_1`, `cevrimdisi_bina` |

- Canlı durum değişiklikleri (Çalışıyor / Çalışmıyor) de bu günlüğe düşer.
- Geçmiş sekmesi bu listeyi ve sürümlere göre SPOF grafiğini gösterir.
- **Kapsam dışı (gelecek çalışma):** "eski sürümü taslak olarak aç" ve "iki sürümü karşılaştır". Bu, CLAUDE.md'deki "geçmişi tekrar oynatma" kapsam dışı kararıyla tutarlıdır.

### 4.8 Ayarlar (H4, ikon menüsünden)

- Kampüsler: listele / ekle.
- Tasarım varsayımları tablosu (her biri "tasarım varsayımı" etiketli; ilk sürümde yalnız gösterim):

  | Kural | Değer |
  | --- | --- |
  | K1 | 0,6 |
  | K1b | 1,2 |
  | K2 | 25 |
  | K3 | 0,15 |
  | K4 | 1,2 |
  | K5 | 48 |
  | K7 | 1.500 |
  | Aşırı abonelik | 20:1 |
  | K9 | 1,3 |

- IP planı.

### Öneri (karar bekliyor): Yol izleme

Binaya tıklanınca veri merkezine giden birincil / yedek yollar vurgulanır; ortak eleman ya da ortak SRLG varsa uyarı verilir. Yeri: Mantıksal ekranın sağ paneli.

---

## 5. Takvim

| Tarih | İş |
| --- | --- |
| 8–10 Aralık | Ortak iskelet + Mantıksal topoloji + arıza simülasyonu |
| 11–13 Aralık | Harita (bina ekle / taşı) + Uyarılar + Katalog |
| 14–16 Aralık | Analiz panosu + 3B eklemeleri + canlı durum düğmesi + tampon |
| 17–23 Aralık (H4) | Taslaklar (+ Geçmiş) + yedek hat önerisi + maliyet + Ayarlar + ikinci kurgusal kampüs |
| 24–27 Aralık | Test, düzeltme (27 Aralık kod dondurma) |
| 28–31 Aralık | Rapor, sunum (31 Aralık teslim) |

## 6. Kırpma sırası (takvim sıkışırsa)

| Sıra | Kırpılan |
| --- | --- |
| 1 | Geçmiş sekmesi → yalnız liste |
| 2 | 3B eklemeleri |
| 3 | Ayarlar → yalnız gösterim |
| 4 | Analiz panosunda grafikler azaltılır (senaryo + tablo kalır) |

**Kırpılmaz:** Mantıksal topoloji, arıza simülasyonu, Harita'da bina ekleme, Uyarılar, Taslaklar, Katalog'da "Yeni model" formu (7 Aralık kararı: danışmanın ilk isteği "parçaları kendimiz ekleyebilelim").

H3 içindeki ayrıntılı kırpma sırası bölüm 9'dadır.

---

## 7. Backend'de henüz olmayanlar (7 Aralık kod durumuna göre)

Bazı ekranlar bugünkü API'de olmayan bir uca ya da veriye dayanıyor. Bu bölüm tasarımı değiştirmez; yalnız hangi işin arayüzden önce backend gerektirdiğini gösterir.

| Ekran / özellik | Gereken | Bugün |
| --- | --- | --- |
| Katalog → "Yeni model" | Katalog yazma ucu | **P7a'da eklendi** (ADR-033): `POST katalog/cihazlar`, kampüse özel, yalnız ekleme |
| Mantıksal → Canlı durum düğmesi | Cihazın `durum` alanını değiştiren yazma | Cihaz PATCH gövdesi (`CihazGuncelle`) `durum` almıyor |
| Taslaklar → Geçmiş | Olay günlüğü tablosu (4.7'deki karar) ve her yazmada aynı işlemde kayıt | `kampus.surum` yalnız bir sayaç; günlük tablosu yok. Önce → sonra özetin dört alanı her yazmada zaten hesaplanıyor (`alan/ag_modeli.py`) |

Karar (7 Aralık 2026): Geçmiş sekmesi olay günlüğüdür (4.7). "Eski sürümü taslak olarak aç" ve "iki sürümü karşılaştır" kapsam dışıdır (gelecek çalışma). Bu, CLAUDE.md'deki "geçmişi tekrar oynatma" kararıyla tutarlıdır.

---

## 8. Taslak çizimler

Tasarım kanvası: https://claude.ai/artifact/74xoapdxrcFqAfHjty8hDV

10 ekranlı ilk taslaktır. Köşeli parantezli değerler örnektir. Canlı durum ve Zaman çizelgesi çizimlerinin içerikleri yukarıdaki ekranlara taşındı.

---

## 9. H3 kararları (7 Aralık 2026)

Uygulama planı: P0–P11, 8–16 Aralık. Eski `genellestirme_plani.md` H3 günlük tablosunun yerini bu bölüm aldı. Gerekçeler ADR-026…030'dadır (`docs/mimari_kararlar.md`).

### Parçalar

| # | Tarih | Parça | Backend eklemesi |
| --- | --- | --- | --- |
| P0 ✅ | 8 Ara (7 Ara’da bitti) | Belgeler: H3 kararları, ADR-026…030, CLAUDE.md kapsam dışı | — |
| P1 ✅ | 8 Ara (7 Ara’da bitti) | Frontend temeli + ortak iskelet (tasarım dili, üst çubuk, kampüs seçici, sekmeler, sağlık sayaçları); mevcut Harita ve 3B iskeletin içine taşınır; Fırat sabitleri veriden türetilir | — |
| P2 ✅ | 9 Ara (7 Ara’da bitti) | Mantıksal topoloji (okuma): React Flow, katmanlı yerleşim, gruplar, kablo çizim dili, seçili öğe paneli, port çubuğu | — |
| P3 ✅ 8 Ara | 9–10 Ara | Mantıksal (yazma): paletten cihaz ekleme, kablo çekme, düzenle/sil, 409 onay penceresi | Bağlanabilir aday ucu |
| P4 ✅ 8 Ara | 10 Ara | Arıza simülasyonu: Mantıksal, Harita ve 3B'de aynı anda | `/senaryo` yanıtında kopan cihazlar, yedeğe geçen binalar, devreye giren yedek hatlar (ADR-032) |
| P5 ✅ 8 Ara | 11 Ara | Harita: bina ekle/taşı/sil; şekilsiz bina 3B'de kutu; koyu zemin + isteğe bağlı OSM (K14) | Taşımada şekil kaydırma; `GET binalar/{kod}` (P5a) |
| P6a ✅ 8 Ara | 12 Ara | Uyarılar (backend): her kural (Strategy, 16 kural) kendi "Nasıl düzeltirim?" ipucunu taşır (`Kural.ipucu(model)`); `/uyarilar` ve yazma yanıtlarındaki her bulguda `kural`, `seviye` (önem), `oge`, `mesaj` (açıklama), `ipucu`. İpucundaki sınırlar ayardan/katalogdan okunur, tasarım varsayımı ibaresi korunur. Kuralların davranışı değişmedi | `BulguDTO.ipucu` |
| P6b ✅ 8 Ara | 12 Ara | Uyarılar (arayüz): kurala göre gruplu liste (grup başlığında sayı); filtreler (kural, bina, seviye) ve kod araması; her satırda "Göster" (cihaz/kablo → `/mantiksal?secili=…`, bina → `/harita?secili=…`); açılır "Nasıl düzeltirim?" ipucu; uyarı yoksa olumlu boş durum; simülasyon açıkken listenin gerçek durumu gösterdiği belirtilir; bildirimler sağ paneli, harita lejantını ve OSM atfını örtmeyecek yere taşınır (öneri: üst çubuğun altı, ortada), Playwright genişlik testinde çakışma denetlenir. **Uygulandı:** `ekranlar/Uyarilar/` + `alan/uyarilar.js` (gruplama, filtre, "Göster" adresi; kural hesabı yok); grup başlığı backend'den: her kural Türkçe adını taşır (`Kural.kural_adi`, yanıtta `kural_adi`); bildirim süresi başarı 4 sn, uyarı/hata listesi 8 sn, diğer 7 sn, ✕ klavyeyle; bildirimler `<main>` içinde, sağ panelin solundaki görünümün üst ortasında (`top: 96px`; genişlik iki yanda 236 px bırakır); `e2e/genislik.spec.js` 5 genişlikte Harita (panel, lejant, OSM atfı, araçlar) ve Mantıksal (panel, React Flow panelleri, kontroller, mini harita) ile kesişme olmadığını ölçer | — |
| P7a ✅ 8 Ara | 13 Ara | Katalog (backend, ADR-033): yalnız ekleme, yeni model adresteki kampüse özel; kurallar `alan/katalog.py` (ad, tür, port, hız, fiyat: 422; aynı ad: 409; bulguda kural adı, ipucu, form alanı); `GET katalog/cihazlar`'da `genel` ve `kullanim`; korunan kampüse 403 | `POST katalog/cihazlar`; kullanım sayısı |
| P7b ✅ 8 Ara | 13 Ara | Katalog (arayüz): türe göre gruplu model kartları (port, hız, fiyat "tasarım varsayımı", kullanım sayısı), kablo türleri tablosu, "Yeni model" formu (hatalar alanın altında ipucuyla, korunan kampüste, CSV'de ve simülasyonda kapalı); kullanım yalnız sayı (vurgulama sonraya) | — |
| P8a ✅ 8 Ara | 14 Ara | Analiz (backend): `GET analiz/kapasite` (bina başına 20:1, büyükten küçüğe; eşik ve dayanağı yanıtta; aşan sayısı = /uyarilar'daki 20:1; veri merkezi ve hatsız bina "hesaplanamayan") ve `GET analiz/yedeklilik` (N-1: her dağıtım, çekirdek ve sunucu switch'i tek başına arızalı, satırda switch türü; her satır `/senaryo` ile aynı; en kötüden iyiye). Hesap `alan/analiz.py` (capacity_ext ve senaryo_etkisi'ni yeniden kullanır), sonuç kampüs modeliyle önbellekte | `GET /kapasite`, `GET /yedeklilik` |
| P8b ✅ 8 Ara | 14 Ara | Analiz (arayüz): 4 sonuç kartı, 20:1 yatay çubuk grafiği (elle SVG, eşik çizgisi), N-1 tablosu ("Simülasyonda aç"; etkisiz satır soluk + "✓ etkisiz", karar backend'in `etkisiz` alanı); ekran yalnız çizer (`alan/analiz.js`: ölçekleme), oran/eşik/sıra backend'den; aşan çubukta "⚠ … aşım" (renk tek başına değil); çubuk → Harita, BIDB "Hesaplanamayan" notu | — |
| P9 | 15 Ara | Canlı durum düğmesi | Cihaz PATCH'te `durum` |
| P10 | 15–16 Ara | 3B eklemeleri (kırpılabilir; **3B'de cihaz ekleme formu kırpıldı**, 8 Aralık: düzenleme yalnız 2B'de, bölüm 4.6) | — |
| P11 | 16 Ara | Tampon: eski `/api` adreslerinin kaldırılması, uçtan uca deneme, danışmana gösterim | Eski router silinir |

**Takvim kontrolü:** 10 Aralık akşamı (P4 sonu) plan ile gerçek karşılaştırılır ve raporlanır.

**Takvim kontrolü yapıldı (8 Aralık, P4 sonu; plan 10 Aralık akşamıydı):**

| Parça | Plan | Gerçek | Fark |
| --- | --- | --- | --- |
| P0, P1 | 8 Ara | 7 Ara | 1 gün önde |
| P2 | 9 Ara | 7 Ara | 2 gün önde |
| P3 (P3a + P3b) | 9–10 Ara | 8 Ara | 2 gün önde |
| P3c korunan kampüs (plan dışı, 8 Aralık kazası) | — | 8 Ara | ek iş, takvimi kaydırmadı |
| P4 | 10 Ara | 8 Ara | 2 gün önde |

Sonuç: H3 planın 2 gün önünde. Kırpma gerekmiyor; P5 (11 Ara) 9 Aralık'ta başlayabilir.

### Teknik kararlar

| # | Konu | Karar | ADR |
| --- | --- | --- | --- |
| K1 | Topoloji kütüphanesi | `@xyflow/react` 12 (React Flow) | 027 |
| K2 | Katmanlı yerleşim | Elle: çekirdek / dağıtım / bina grupları sabit satırlarda, grup içi kat ve tür sırasıyla | 027 |
| K3 | Stil | CSS değişkenleri + CSS Modules | 026 |
| K4 | Sunucu verisi | TanStack Query 5 (yazmadan sonra ilgili sorgular geçersiz kılınır) | 026 |
| K5 | Ortak arayüz durumu | React Context + useReducer | 026 |
| K6 | Sekmeler | react-router 7 (adres: kampüs + sekme + seçili öğe) | 026 |
| K7 | 733 cihazda performans | Gruplar varsayılan kapalı; AP'ler switch altında sayaç düğümünde; hedef açma/kapama < 200 ms | 027 |
| K8 | Bağlanamayan cihazları soluk gösterme | Backend aday ucu (kural tek yerde) | 028 |
| K9 | Canlı durumun analize etkisi | `down` cihaz analizde arızalı sayılır; simülasyon bunun üstüne eklenir | 030 |
| K10 | Elle denemelerin verisi | Ayrı kampüs `firat-deneme` (içe aktarma Tuğba'nın onayıyla) | 026 |
| K11 | Fontlar | `@fontsource` paketleri (yerel; demoda internet gerekmez) | 026 |
| K12 | Analiz grafikleri | Elle SVG | 026 |
| K13 | Frontend testleri | Vitest + Testing Library; Playwright duman testi H5'te | 026 |
| K14 | 2B harita karosu | ~~CARTO koyu karo~~ → **güncellendi (7 Aralık):** varsayılan karosuz koyu zemin; OSM karosu CSS filtresiyle koyulaştırılmış, isteğe bağlı katman (atıf görünür, OSM karo kullanım kurallarına uyulur). P5'te uygulanır. **Uygulandı (8 Aralık, P5b):** `Harita2B`: karo yok, `--zemin`; "OSM zemini" düğmesi `tile.openstreetmap.org` karosunu `.osm-koyu` filtresiyle açar, atıf "© OpenStreetMap katkıcıları"; tercih tarayıcıda (`harita.osm`, okunamazsa kapalı) | 026 |

### Kırpma sırası (H3)

| Sıra | Kırpılan |
| --- | --- |
| 1 | P10 3B eklemeleri (şekilsiz bina kutusu P5'te olduğu için yeni bina yine görünür) |
| 2 | P8 Analiz grafikleri azaltılır (senaryo + tablo kalır) |
| 3 | P9 canlı durum H4 başına kayar |

**Kırpılmaz:** Mantıksal (P2–P3), arıza simülasyonu (P4), Harita bina ekleme (P5), Uyarılar (P6), Katalog + "Yeni model" formu (P7).

**Yol izleme:** H3'te yok; zaman kalırsa H4'te değerlendirilir.

### Kontrol sonuçları (7 Aralık, kod okundu)

| Konu | Bugün | Karar |
| --- | --- | --- |
| Bina taşınınca şekil | Kaymıyor: `sekil` yalnız içe aktarmada yazılıyor | P5: konum değişince şekil aynı işlemde Δenlem/Δboylam kadar kaydırılır (ADR-029) |
| Şekli olmayan bina 3B'de | Hiç çizilmiyor | P5: kat × 3,5 m yükseklikte basit kutu (mevcut veride BIDB 3 kat = 10,5 m) (ADR-029) |
| Şekil kaynağı ve atıf | 3 bina OpenStreetMap, 17 bina temsilî; 3B lejantında "© OpenStreetMap katkıcıları", 2B'de karo atfı var | Koyu temada da görünür kalır; taşınan OSM binasında kaynak korunur |
| 2B karo (P1 elle kontrolünde görüldü) | CARTO karoları (açık ve koyu) API anahtarı olmadan "API KEY REQUIRED" filigranıyla geliyor; P1 öncesinde de aynı adres | Karar (Tuğba, 7 Aralık): K14 güncellendi (yukarıdaki tablo); P5'te uygulanır |
| 3B'de boş beyaz etiket kutuları (IIBF, SPB çevresi) | P1 öncesinden: kutu derinlik testsiz, yazı derinlik testli çiziliyordu; çakışma yüzünden aşağı kaydırılan etiketin yazısı başka binanın arkasında kalıyordu | P1'de düzeltildi: yazı da derinlik testsiz (`Etiketler.jsx`) |

### Ekran genişlikleri (7 Aralık, P1 elle kontrol bulgusu)

Arayüz tek bir ekrana göre değil, yaygın genişliklere göre tasarlanır: **1024** (desteklenen en küçük), **1280** (projektör), **1366** (en yaygın laptop), **1440**, **1920** px. Hiçbir genişlikte sayfa yatay kaymaz.

- Üst çubuk ≥ 1680 px'te tek satır, 1024–1679 px'te iki satır (sekmeler alt satırda), 1024 altında üç satır.
- Kampüs seçici kısa adı gösterir ("Fırat Üniversitesi" + "sentetik" rozeti); uzun ad listede ve ipucunda.
- Sayaçlar 1280 px altında kısa etiketle (SPOF, Yedeksiz, 20:1, Çevrimdışı); tam etiket ve açıklama ipucunda.
- Yan panel genişliği ekranla değişir (280–380 px) ve kapatılabilir (görünümün sağ kenarındaki düğme).
- 1024 px altında "Bu uygulama en az 1024 px genişlikte en iyi görünür." notu.
- Kanıt: `frontend/e2e/genislik.spec.js` (Playwright, `npm run test:e2e`): 5 genişlikte + 800 px'te `scrollWidth <= innerWidth` ve üst çubukta ekran dışına taşan öğe yok; ekran görüntüleri `frontend/test-sonuclari/` (depoya girmez). K13'teki uçtan uca testin ilk adımı.

