# Sistem Bağlamı ve Mimari

> **Not:** Kapsam 24 Kasım 2026'da değişti. Sistem herhangi bir üniversite kampüsü için kullanılabilecek bir ağ tasarım aracıdır; Fırat Üniversitesi örnek kampüstür. Telemetri/simülatör/MQTT ve Batfish–FRR gelecek çalışmalara bırakılmıştır. Ayrıntı: `CLAUDE.md`.

Bu belge iki diyagramı açıklar. Diyagramlar C4 modeline göre çizilmiştir (Brown, *The C4 model for visualising software architecture*, c4model.com). C4, bir yazılımı yakından uzağa doğru seviyelerle anlatır. Burada ilk iki seviye kullanılmıştır:

- **Seviye 1, Bağlam:** Sistem tek bir kutudur. Kimin kullandığı ve hangi dış sistemlerle konuştuğu gösterilir.
- **Seviye 2, Kapsayıcılar:** Sistemin içi açılır. Ayrı çalışan yazılım parçaları ve aralarındaki iletişim gösterilir.

Kaynak dosyalar: `docs/diagrams/baglam.puml`, `docs/diagrams/mimari.puml` (PlantUML + C4-PlantUML). Görseller aynı klasörde `.png` ve `.svg` olarak bulunur.

> **Durum (30 Kasım 2026):** Web arayüzü (3B + 2B) ve okuma API'si çalışıyor. API veriyi PostgreSQL'den okuyor (`DEPO_TURU=sql`, varsayılan) ya da Docker'sız çalışmak için CSV/GeoJSON dosyalarından (`DEPO_TURU=csv`). Adresler `/api/kampusler/{kod}/...`; eski `/api/...` adresleri 16 Aralık'a kadar Fırat'a yönlenir. Katmanlar: `api/` → `servisler/` → `alan/`, depo `depo/` (ADR-003, ADR-008, ADR-015). Düzenleme (CRUD), taslak modu, yedek hat önerisi ve maliyet tahmini planlanandır (yol haritası H2–H4, `CLAUDE.md`). Fırat Üniversitesi'nin gerçek ağına hiçbir bağlantı yoktur.

## 1. Bağlam diyagramı

![Bağlam diyagramı](diagrams/baglam.png)

| Öğe | Tür | Sistemle ilişkisi |
|---|---|---|
| Ağ yöneticisi | Kişi | Sistemin tek kullanıcısı. Kampüs ağını görüntüler; kampüs, bina, cihaz ve kablo ekler, düzenler, siler; taslakları karşılaştırıp onaylar; arıza analizi yapar, yedek hat önerisi alır (UC-01 – UC-05, UC-07, UC-10 – UC-13, UC-15 – UC-20) |
| Örnek kampüs verisi | Dış kaynak | Fırat örnek kampüsü (ve ikinci örnek kampüs) için kurallarla üretilmiş binalar, cihazlar ve bağlantılar; CSV olarak içe aktarılır (UC-13) |
| Açık harita verisi (OpenStreetMap) | Dış kaynak | Bina konumu ve taban şekli; bir kerelik indirilip önbelleğe alınır |
| Fırat Üniversitesi gerçek ağı | Kapsam dışı | Bağlantı yoktur; diyagramda bunun açıkça görülmesi için yer alır |
| Telemetri simülatörü, Batfish, FRR | Gelecek çalışma | Bu sürümde yoktur; diyagramda gösterilmez |

Kişi, kullanım durumu diyagramındaki aktörle aynıdır (`docs/kullanim-durumlari.md`). Böylece iki diyagram birbiriyle tutarlıdır.

## 2. Mimari diyagram (kapsayıcılar)

![Mimari diyagram](diagrams/mimari.png)

| Kapsayıcı | Teknoloji | Görevi | Durum |
|---|---|---|---|
| Web arayüzü | React, Three.js, Leaflet | 3B/2B kampüs görünümü, detay panelleri, arıza senaryosu; düzenleme ekranları, taslak karşılaştırma, tasarım uyarıları | Görüntüleme ve arıza senaryosu hazır; düzenleme planlanan (H3–H4) |
| API ve analiz motoru | Python, FastAPI, networkx | Topolojiyi sunar; kampüs/bina/cihaz/bağlantı ekleme-düzenleme-silme; doğrulama kuralları ve tasarım uyarıları; "şu koparsa ne olur" hesabı; yedek hat önerisi; maliyet tahmini | Okuma ve arıza hesabı hazır; CRUD, öneri ve maliyet planlanan (H2, H4) |
| Veritabanı | PostgreSQL (Docker) | Kampüsler, binalar, cihazlar, bağlantılar, taslaklar | Planlanan (H1) |

**Veri nasıl akar?**

1. Örnek kampüs verisi (CSV) API aracılığıyla veritabanına içe aktarılır.
2. Web arayüzü seçilen kampüsün topolojisini REST ile ister ve 3B/2B olarak çizer.
3. Ağ yöneticisi bina, cihaz ya da kablo eklediğinde, düzenlediğinde ya da sildiğinde değişiklik önce bir **taslağa** yazılır.
4. API her değişiklikten sonra doğrulama kurallarını ve etki analizini çalıştırır, tasarım uyarılarını üretir ve isteğe bağlı olarak yedek hat önerisi ile maliyet tahminini hesaplar.
5. Arayüz taslağı mevcut tasarımla önce/sonra olarak karşılaştırır. Ağ yöneticisi onaylarsa taslak mevcut tasarım olur.
6. Kullanıcı bir arıza senaryosu seçtiğinde API etkiyi hesaplar; arayüz etkilenen binaları gösterir.

**Neden bu teknolojiler?**

| Seçim | Gerekçe |
|---|---|
| PostgreSQL | Kampüs, bina, cihaz ve bağlantılar arasındaki ilişkileri (yabancı anahtar) ve tutarlılığı veritabanı düzeyinde korur; taslaklar ayrı tutulabilir |
| Docker | Veritabanını her bilgisayarda aynı şekilde, tek komutla çalıştırır |
| FastAPI | Python ile hızlı API yazımı; otomatik belge (`/docs`) ve veri doğrulama (pydantic) |
| networkx | Doğrulama betiğinde zaten kullanılan grafik kütüphanesi; arıza etkisi ve yedek hat önerisi aynı grafik üzerinde hesaplanır |
| Three.js (react-three-fiber) | Tarayıcıda 3B kampüs görünümü |
| Leaflet | Gerçek harita üzerinde 2B görünüm ve konum seçme |

## 3. Kapsam sınırı

- Gerçek ağ cihazlarından veri **alınmaz**; bütün ağ verileri sentetiktir.
- Kullanıcı girişi ve rol yönetimi bu prototipin kapsamında değildir; tek kullanıcı ağ yöneticisidir (bkz. `docs/kullanim-durumlari.md`).
- Telemetri, simülatör ve MQTT gelecek çalışmalara bırakılmıştır.
- Batfish–FRR analizi gelecek çalışmalara bırakılmıştır. Hazırlanmış adresleme verisi ve tasarım belgesi `arsiv/` klasöründedir.
