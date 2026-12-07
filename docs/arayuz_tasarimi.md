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

### 4.4 Katalog (H3)

- Cihaz modeli kartları: port, fiyat ("Kasım 2026 tasarım varsayımı"), kullanım sayısı.
- Kablo türleri tablosu (azami uzunluk "tasarım varsayımı").
- "Yeni model" formu (backend'de katalog yazma ucu gerekir).

### 4.5 Analiz panosu (H3 sonu / H4)

- Hazır senaryolar: bir dağıtım, iki çekirdek, bir binanın iki hattı, ortak kanal (SRLG), bina yangını.
- Sonuç kartları: çevrimdışı bina, kaybedilen AP, yedeğe geçen bina.
- Etkilenen bina tablosu.
- Binalara göre 20:1 grafiği (eşik çizgisiyle).
- Dağıtım arızası tablosu.

### 4.6 3B (H3, kırpılabilir)

- Mevcut Three.js sahnesi korunur (gerçek bina şekilleri).
- Eklenecekler: durum renkleri, arızada kırmızı, binaya tıkla → yan panel + basit cihaz ekleme formu.
- Katlara ayırma: zaman kalırsa.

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

**Kırpılmaz:** Mantıksal topoloji, arıza simülasyonu, Harita'da bina ekleme, Uyarılar, Taslaklar.

---

## 7. Backend'de henüz olmayanlar (7 Aralık kod durumuna göre)

Bazı ekranlar bugünkü API'de olmayan bir uca ya da veriye dayanıyor. Bu bölüm tasarımı değiştirmez; yalnız hangi işin arayüzden önce backend gerektirdiğini gösterir.

| Ekran / özellik | Gereken | Bugün |
| --- | --- | --- |
| Katalog → "Yeni model" | Katalog yazma ucu | `katalog/cihazlar` ve `katalog/kablolar` yalnız okuma (GET) |
| Mantıksal → Canlı durum düğmesi | Cihazın `durum` alanını değiştiren yazma | Cihaz PATCH gövdesi (`CihazGuncelle`) `durum` almıyor |
| Taslaklar → Geçmiş | Olay günlüğü tablosu (4.7'deki karar) ve her yazmada aynı işlemde kayıt | `kampus.surum` yalnız bir sayaç; günlük tablosu yok. Önce → sonra özetin dört alanı her yazmada zaten hesaplanıyor (`alan/ag_modeli.py`) |

Karar (7 Aralık 2026): Geçmiş sekmesi olay günlüğüdür (4.7). "Eski sürümü taslak olarak aç" ve "iki sürümü karşılaştır" kapsam dışıdır (gelecek çalışma). Bu, CLAUDE.md'deki "geçmişi tekrar oynatma" kararıyla tutarlıdır.

---

## 8. Taslak çizimler

Tasarım kanvası: https://claude.ai/artifact/74xoapdxrcFqAfHjty8hDV

10 ekranlı ilk taslaktır. Köşeli parantezli değerler örnektir. Canlı durum ve Zaman çizelgesi çizimlerinin içerikleri yukarıdaki ekranlara taşındı.
