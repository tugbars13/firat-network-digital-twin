# Kampüs Ağı Dijital İkizi

Üniversite kampüslerinin bilgi işlem ağı için 2B/3B, etkileşimli bir dijital ikiz
ve ağ tasarım aracı. Ağ yöneticisi kampüs ağını harita üzerinde görür; bina,
cihaz ve kablo ekleyip düzenler; değişiklikleri önce bir taslakta deneyip
önceki hâliyle karşılaştırır ve arıza senaryolarının etkisini önceden analiz eder.

Sistem her üniversite kampüsü için kullanılabilecek şekilde tasarlanmaktadır.
**Fırat Üniversitesi örnek kampüstür.** Bütün ağ verileri **sentetiktir**; yalnızca
fakülte adları ve bina konumları kamuya açık kaynaklardan alınmıştır.

## Kapsam
- Çekirdek, dağıtım ve erişim katmanlarından oluşan kampüs ağ topolojisi
- 3B ve 2B kampüs görünümü; bina ve cihaz detayı
- Arayüzden bina, cihaz ve kablo ekleme, düzenleme, silme (planlanan)
- Taslak modu: önce/sonra karşılaştırma ve onay (planlanan)
- Arıza simülasyonu ve etki analizi; tasarım uyarıları (tek hata noktası, kapasite aşımı, kural ihlali)
- Otomatik yedek hat önerisi ve maliyet tahmini (planlanan)

Gelecek çalışma (bu sürümde yok): telemetri/simülatör/MQTT, Batfish–FRR
yapılandırma analizi. İlgili eski dosyalar `arsiv/` klasöründedir.

## Teknolojiler
Python (FastAPI, networkx), React, Three.js (react-three-fiber), Leaflet,
PostgreSQL ve Docker (planlanan)

## Klasör yapısı
- `data/` — Fırat örnek kampüsünün sentetik verisi
- `scripts/` — veri üreticileri ve doğrulayıcılar
- `backend/` — API ve analiz motoru
- `frontend/` — web arayüzü
- `docs/` — proje belgeleri ve diyagramlar; `docs/araclar/` belge görsellerini çizen betikler
- `arsiv/` — kapsam dışı kalan, gelecek çalışma için saklanan dosyalar

Çalıştırma adımları için `PROJECT_SUMMARY.md` (bölüm 6) dosyasına bakınız.

## Proje bilgisi
Yazılım Mühendisliği Bitirme Projesi · Fırat Üniversitesi · 2026
Danışman: Resul DAŞ
