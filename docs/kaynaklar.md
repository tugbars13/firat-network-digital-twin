# Kaynaklar

Bu dosya, modeldeki hangi bilginin hangi kaynağa dayandığını ve kaynağın içeriğinin nasıl doğrulandığını gösterir. Kural numaraları `docs/topoloji.md` dosyasındaki boyutlandırma kurallarına karşılık gelir.

## 1. Verinin türüne göre kaynak durumu

| Tür | Kapsam | Kaynak durumu |
|---|---|---|
| **A. Gerçek coğrafi veri** | Fakülte isimleri, bina konumları, iki yerleşkeli kampüs yapısı | Kamuya açık kaynaklar (bölüm 2) |
| **B. Sentetik tasarım parametresi** | Cihaz, kullanıcı, AP ve switch sayıları; IP adresleri; bağlantılar; kapasiteler; yedeklilik ilişkileri | Projenin tasarımıdır. Bazı katsayılar kaynaklarla desteklenmiştir (bölüm 3); desteklenmeyenler açıkça varsayım olarak işaretlenmiştir (bölüm 5). |
| **C. Simülasyon verisi** | Arıza senaryoları ve beklenen (sentetik) trafik | Kaynağı yoktur; `scripts/topoloji_dogrula.py` içinde kurallarla hesaplanır. Telemetri (gecikme, paket kaybı, CPU, bellek) gelecek çalışmaya bırakılmıştır; eski üretici `arsiv/scripts/telemetri_uret.py` |

## 2. Coğrafi veriler (A)

- **Fakülte listesi:** Fırat Üniversitesi, fakülteler mezuniyet töreni duyurusu. https://www.firat.edu.tr/tr/page/event/fakulteler-mezuniyet-toreni-ikinci-grup-7452
- **İki ana yerleşke (Mühendislik ve Rektörlük):** Fırat Üniversitesi SKS Daire Başkanlığı, ulaşım sayfası. https://sksdab.firat.edu.tr/en/page/26447
- **Bina konumları:** Google Haritalar ve OpenStreetMap aramaları (Kasım 2026); Arkeoloji ve Etnografya Müzesi için Wikipedia. Her binanın konum kaynağı `data/topoloji.csv` içindeki `konum_kaynagi` sütunundadır. Merkez Yemekhane'nin konumu doğrulanamamıştır.

- **OpenStreetMap'ten içe aktarılan kampüs (13 Aralık, ADR-034):** `firat-osm` kampüsünün binaları (şekil ve konum) ve kampüs sınırı OpenStreetMap'ten alınır (Overpass API; Fırat sınırı OSM way 438269427; veri tarihi kampüs açıklamasında ve `kampus.sinir_kaynagi`'nda yazılıdır). Lisans: Open Database License (ODbL). Atıf: "© OpenStreetMap katkıcıları"; uygulamada Harita'nın köşesinde, kampüs açıklamasında ve her bina şeklinde (`properties.atif`) görünür. https://www.openstreetmap.org/copyright. OSM'deki bina çizimlerinin bir kısmı Microsoft Building Footprints içe aktarımıdır (OSM'de `source` etiketi); bunlar OSM verisi olarak ODbL ile kullanılır. Google Haritalar verisi kullanılmaz. Not: asıl `firat` kampüsünün bugünkü 20 noktasından 16'sının `konum_kaynagi` sütunu "Google Haritalar"dır; `firat-osm` onaylanıp Fırat'ın yerine geçince bu kaynak kalkar.

- **Overture Maps'ten içe aktarılan kampüs (13 Aralık, ADR-035):** binalar (şekil ve konum) Overture Maps Foundation'ın 2026-11-18.0 sürümündeki `buildings` temasından, bina adları içine düşen `places` kayıtlarından alınır (https://overturemaps.org; `overturemaps` 2.1.2 Python aracıyla indirildi). Kampüs sınırı yine OpenStreetMap'tendir (way 438269427). Lisans her kaydın `sources[].license` alanında yazılıdır: Fırat sınırını kapsayan indirmede bütün binalar (OpenStreetMap ve Microsoft ML Buildings kaynaklı) **ODbL-1.0**; ad veren Meta kaynaklı yerler **CDLA-Permissive-2.0**. Atıf: "© OpenStreetMap katkıcıları, Overture Maps Foundation" (2B Harita ve 3B lejantında, sürüm ve veri setleriyle). Her binada şekil kaynağı (`sekil_kaynagi`), ad kaynağı (`ad_kaynagi`) ve Overture kimliği (`ek.overture`) saklanır. Ham indirme depoda değildir (`/Users/tuvba/gecici_eslestirme/`, depo dışı).

- **Bina adları dosyası (24 Aralık, ADR-038):** `data/firat_bina_adlari.csv`. Bina kimliği ve konumu Overture Maps Foundation 2026-11-18.0'dan (alt kaynak satır satır: OpenStreetMap ya da Microsoft ML Buildings; © OpenStreetMap katkıcıları, ODbL 1.0). Adlar ve türler ağ yöneticisinin (Tuğba) haritaya bakarak girdiği bilgidir (`ad_kaynagi` "elle" ya da "onaylı eşleşme"); resmî kayıt değildir, yazılı bir kaynağa dayanmaz.

## 3. Tasarım parametrelerini destekleyen kaynaklar (B)

"İçerik doğrulaması" sütunu, kaynakta atıf yapılan bilginin gerçekten bulunduğunun nasıl kontrol edildiğini gösterir.

| Kaynak | Desteklediği kural | Kaynakta bulunan bilgi | İçerik doğrulaması |
|---|---|---|---|
| Okumura & Fujimura (2023) | K1, K1b, AP sayısı karşılaştırması | Ders günlerinde ~12.000 günlük öğrenci kullanıcı; 9:00–18:00 arasında aynı anda 4.000–7.000 kullanıcı (%33–58); kullanıcı başına 1,2–1,3 cihaz; merkezi Wi-Fi'de 630 AP | Tam metin okundu |
| Mohottige vd. (2022) | K1; doluluk–Wi-Fi ilişkisi (telemetri simülatörü için; gelecek çalışma) | Derse gelen öğrencilerin ortalama %18'i Wi-Fi'ye bağlanmıyor; kayıtlı öğrenci sayısı derse gelenden belirgin şekilde fazla | Tam metin okundu |
| Florwick & Whiteaker (2013), Cisco | K2, K1b, K8 | Tipik ofiste AP hücresi başına en fazla 20–30 kullanıcı; kullanıcılar birincil cihazın yanında ikinci bir cihaz taşır; erişim katmanı 20:1 aşırı abonelikle tasarlanır | Rehberin web sürümü okundu. K2'de kaynak yalnız 20–30 aralığını verir; kullanılan 25 bu aralıktan seçilmiş tasarım değeridir (bölüm 5) |
| Teare & Paquet (2006) | Üç katmanlı hiyerarşik yapı | Erişim, dağıtım ve çekirdek katmanlarından oluşan hiyerarşik model | **Yalnızca Google Akademik özeti görüldü; tam metin okunmadı.** Rapordan önce ilgili bölüm okunmalıdır. |
| Paguigan vd. (2022) | Üç katman yerine iki katman tartışması | Tek binalı, ~45 personel ve ~600 öğrencili yerleşkede maliyet gerekçesiyle iki katmanlı (collapsed-core) yapı önerilmiş | Tam metin okundu. Not: "iki katman daha ucuz" iddiası makalede bir firma web sayfasına dayanır; yalnızca örnek olarak kullanılmalıdır. |
| Swapna vd. (2025) | Benzer çalışma | Üç binalı ana kampüs ve şube kampüste hiyerarşik tasarım, bölüm başına VLAN, dağıtım katmanında yedeklilik | Tam metin okundu. Not: yazım kalitesi düşüktür; yalnızca destekleyici örnek olarak kullanılmalıdır. |

## 4. Kaynakça (APA)

- Cisco Systems. (t.y.). *Cisco 10GBASE SFP+ modules data sheet*. https://www.cisco.com/c/en/us/products/collateral/interfaces-modules/transceiver-modules/data_sheet_c78-455693.html (yalnız arama özeti görüldü)
- Cisco Systems. (t.y.). *Cisco 40GBASE QSFP modules data sheet*. https://cisco.com/c/en/us/products/collateral/interfaces-modules/transceiver-modules/data_sheet_c78-660083.html (yalnız arama özeti görüldü)
- Fiber Optic Association. (2022). *Fiber optic cable color codes*. https://www.thefoa.org/tech/ColCodes.htm
- Fiber Optic Association. (t.y.). *Designing premises cabling systems*. https://thefoa.org/tech/ref/premises/design.html
- Florwick, J., & Whiteaker, J. (2013). *Wireless LAN design guide for high density client environments in higher education*. Cisco Systems. https://www3-realm.cisco.com/en/US/prod/collateral/wireless/ps5678/ps10981/design_guide_c07-693245.html
- Kipp, S. (2012, 13 Haziran). *10GbE standardized to 400 meters on OM4 fiber*. Ethernet Alliance. https://ethernetalliance.org/blog/2012/06/13/10gbe-standardized-to-400-meters-on-om4-fiber/
- Mohottige, I. P., Gharakheili, H. H., Moors, T., & Sivaraman, V. (2022). Modeling classroom occupancy using data of WiFi infrastructure in a university campus. *IEEE Sensors Journal, 22*(10), 9981–9996.
- Okumura, M., & Fujimura, S. (2023). Wireless LAN operation and behavioral inferences from usage analysis. In *Proceedings of the 2023 ACM SIGUCCS Annual Conference (SIGUCCS '23)*. ACM. https://doi.org/10.1145/3539811.3579565
- Paguigan, J. S., Albino, M. G., & Costales, J. A. (2022). An assessment and design of campus network using collapsed-core architecture. In *2022 IEEE 10th International Conference on Information, Communication and Networks (ICICN)* (pp. 10–14). IEEE. https://doi.org/10.1109/ICICN56848.2022.10006457
- Swapna, K., Nandeeshwar, B., Aravind, A., Gagan, B., & Ravi, B. (2025). Campus network design using Cisco Packet Tracer. In *2025 10th International Conference on Signal Processing and Communication (ICSC)* (pp. 45–50). IEEE. https://doi.org/10.1109/ICSC64553.2025.10968176
- Teare, D., & Paquet, C. (2006). *Campus network design fundamentals*. Cisco Press.

## 5. Kaynağı olmayan tasarım varsayımları

Aşağıdaki değerler hiçbir kaynağa atfedilmemiştir. Raporda "tasarım varsayımı" olarak sunulmalıdır.

| Değer | Nerede | Not |
|---|---|---|
| AP başına 25 eşzamanlı cihaz (K2) | `KampusAyarlari.ap_basina_cihaz` (önceden `topoloji_uret.py`) | **Aralık kaynaklı, değer tasarım varsayımı:** Florwick & Whiteaker (2013, Cisco) AP hücresi başına 20–30 kullanıcı verir; 25 bu aralıktan seçilmiş tasarım değeridir. "Nasıl düzeltirim?" ipucunda da böyle yazılır (`K2-ap-eksik`, H3 P6a) |
| Kablolu uç oranı %15 (K3) | `topoloji_uret.py` | Kaynak taraması sürüyor |
| %20 büyüme payı (K4) | `topoloji_uret.py` | Kaynak taraması sürüyor |
| 48 portlu switch, kat başına en az bir switch (K5) | `topoloji_uret.py` | Kaynak taraması sürüyor |
| Fiber güzergâh katsayısı 1,3 (K9) | `topoloji_uret.py`, `ag_modeli_uret.py` | Güzergâh katsayısı (route factor / detour index) kavramı literatürde tanımlıdır, ancak 1,3 değeri için kaynak bulunmamıştır |
| Bina içi kablo payı: her uçta 20 m | `alan/guzergah.py: BINA_ICI_PAY_M` | Tasarım varsayımı (25 Aralık, ADR-040): girişten kabine yatay + düşey yol ve servis payı; kaynak yok |
| Kampüs dışındaki yol için ceza katsayısı 10 | `alan/guzergah.py: KAMPUS_DISI_CEZA` | Tasarım varsayımı (ADR-040): dışarıda kazı izni ve başkasının arazisi gerekir. 2–20 arası aynı sonucu verir; uzunluğa girmez |
| Binanın bağlanacağı yol en çok 150 m uzakta | `alan/guzergah.py: EN_UZAK_YOL_M` | Tasarım varsayımı (ADR-040); uzaksa "güzergâh yok" |
| Yedek hat eşiği 1.500 kullanıcı ve kritik hizmet listesi (K7) | `topoloji_uret.py` | Tasarım kararı |
| Çekirdek çift bağlantısı, bina içi katlar arası Ethernet halkası (10 Gbps, RSTP ile döngü önleme), 40 Gbps çekirdek arası kapasite, 1 Gbps AP portu | `ag_modeli_uret.py` | Tasarım kararı (ikinci denetimde "40 Gbps yığın" düzeltildi) |
| Senaryo B: CS02'nin Kütüphane (KUT) binasına taşınması | `ag_modeli_uret.py` → `data/senaryo_b/` | Yalnızca karşılaştırma; konum ve uzunluklar sentetik |
| OSM'de `building:levels` yoksa kat = 2 | `alan/osm_kampus.py: VARSAYILAN_KAT` (komut satırında `--varsayilan-kat`) | Tasarım varsayımı (13 Aralık, ADR-034). Neden 2? Veritabanı en az 1 kat ister; 1 kat 3B'de binayı yassı bir plaka gibi gösterir. Fırat'ın OSM'deki 55 çiziminin hiçbirinde kat etiketi yok. Değer düzenlenebilir; ağ yöneticisi gerçek katı girince 3B yüksekliği de aynı oranda değişir. Hangi binada OSM'den geldiği bina kaydındaki `ek.osm_kat_etiketi`'nde |
| OSM'den gelen binada kullanıcı sayısı 0 | `alan/osm_kampus.py` | Uydurma sayı yazılmasın diye "bilinmiyor" anlamında 0; ağ yöneticisi girer. K2/K5 yine de her kata en az bir AP ve switch önerir |
| OSM etiketinden bina türü (kütüphane, spor tesisi, hastane, yurt, yemekhane, fakülte, diğer; çıkarılamıyorsa "Belirsiz") | `alan/osm_kampus.py: TUR_KURALLARI` | Eşleme tasarım kararıdır; yalnız binanın kendi OSM etiketleri kullanılır (konumdan tahmin yok) |
| Overture'dan gelen binada kat = 2 (Overture `num_floors` yoksa; Fırat'ta hiçbir binada yok) | `alan/overture_kampus.py` (`--varsayilan-kat`) | Tasarım varsayımı (ADR-035); OSM'deki gerekçeyle aynı |
| Overture yerinin bina adı vermesi için güven ≥ 0,7 ve binaya özgü kategori | `alan/overture_kampus.py: AD_GUVEN_ESIGI, BINA_KATEGORILERI` | Tasarım varsayımı (ADR-035). Eşik, 13 Aralık raporundaki ATM/kafe gibi yanlış eşleşmeleri ve düşük güvenli kayıtları dışarıda bırakmak için seçildi; ölçüm değil |
| Bina eşleşmesinde aday sınırları: eski noktaya en çok 120 m, taban alanı en az 300 m² | `backend/app/alan/bina_eslesme.py: KONUM_SINIRI_M, EN_KUCUK_ADAY_M2` | Tasarım varsayımı (ADR-038): yalnız öneriyi sınırlar, kararı ağ yöneticisi verir |
| Küçük yapı sınırı 100 m² (yalnız rapor) ve küçük yapı eşiği 0 (hepsi alınır) | `alan/overture_kampus.py: KUCUK_YAPI_SINIRI_M2, EN_KUCUK_ALAN_M2` (`--en-kucuk-alan`) | Tasarım varsayımı (ADR-035). 100 m² altındaki yapılar (trafo, kulübe olabilir) sayılır ama alınır; eşik verilirse adsız, yersiz ve sınıfsız olanlar alınmaz |
| 3B zemini: yollar, yeşil alan, orman, spor sahası, otopark, su | `backend/app/alan/osm_zemin.py`, kayıt `kampus.ek["zemin"]` (ADR-036) | **OpenStreetMap** (© OpenStreetMap katkıcıları, ODbL); firat-osm için veri tarihi 2026-12-13T21:42:36Z. Yalnız 3B görüntü; ağ hesaplarına girmez |
| 3B yol genişliği yol sınıfından (ör. primary 11 m, service 4,5 m, footway 2 m) ve dere genişliği | `backend/app/alan/osm_zemin.py: YOL_GENISLIGI, SU_YOLU_GENISLIGI` | **Görsel tasarım varsayımı** (14 Aralık), ölçüm değil: OSM'de `width` etiketi çoğu yolda yok |
| 3B ağaç yoğunluğu: orman 1/250 m², yeşil alan 1/1500 m², en çok 600 ağaç | `frontend/src/alan/zemin3b.js: AGAC_YOGUNLUGU, AGAC_UST_SINIRI` | **Görsel tercih** (14 Aralık); konumlar sözde rastgele, gerçek ağaç değil |
| 3B çatı rengi bina türüne göre: Fakülte, Rektörlük, Yurt kiremit; diğerleri gri | `frontend/src/alan/sahne3b.js: catiRengiCinsi` | **Görsel tercih** (14 Aralık, Tuğba), veri değil: OSM ve Overture'da çatı rengi yoktur. Kampüse göre değil türe göre verilir; Fırat ve firat-osm aynı kurala uyar. Çatı biçimi (kırma, tonoz, düz) ayrı karardır |
| 3B'de temsilî şablonun 8 m boşluk için 0,4×'e kadar küçültülmesi | `frontend/src/alan/sahne3b.js: binaOlcekleri, EN_KUCUK_OLCEK` | Görsel tercih (14 Aralık): şablon boyutu uydurmadır; Fırat'ta MUH, AKM, IIBF, SUR ~0,65×. Gerçek (OSM/Overture) şekil küçültülmez |
| Eşzamanlı kablosuz cihazların %85'i öğrenci, %15'i personel | `topoloji_dogrula.py` | Tasarım varsayımı (aktif-aktif bölüşüm için) |
| Cihaz başına 2 Mbps, kablolu uç başına 5 Mbps beklenen trafik | `topoloji_dogrula.py` | Tasarım varsayımı |
| Maliyet tahmini birim fiyatları (switch, AP, fiber metre başına, sabit kablo maliyeti) | `backend/app/depo/aktarim_eslemesi.py` (`CIHAZ_KATALOGU`, `KABLO_TURLERI`) → `cihaz_katalogu` ve `kablo_turu` tabloları (30 Kasım tohum verisi; H4 maliyet tahmini) | Türk lirası (TL); her fiyat "Kasım 2026 tasarım varsayımı" olarak işaretlidir (`fiyat_kaynagi` alanı). Model adları genel ve sentetiktir, marka yoktur. Değerler: aşağıdaki tablo. Kaynak bulunursa künyesi `fiyat_kaynagi` alanına ve bu belgeye eklenir |
| Kablo türü kuralı: AP → bakır; aynı bina → çok modlu fiber (OM4); farklı bina → tek modlu fiber (OS2) | `alan/kablo_turu.py: kablo_turu_sec` (2 Aralık'ta tek kaynağa taşındı; önceden `aktarim_eslemesi.py: kablo_turu_adi`) | Tasarım kararı (kısa mesafede çok modlu fiber, uzun mesafede tek modlu fiber yaygın uygulamadır; bu çalışmada kaynakla desteklenmemiştir) |
| Kablo türü azami uzunlukları: Cat6 ve Cat6A 100 m, OM4 10G 400 m, OM4 40G 150 m, OS2 10G ve 40G 10.000 m (H2-K7) | `kablo_turu.azami_uzunluk_m` (Alembic 0004; tohum ve `CAT6A_POE`, `aktarim_eslemesi.py`) | **Kısmen kaynaklı (25 Aralık, ADR-039).** OM4 10G (10GBASE-SR) 400 m ve OM4 40G 150 m: Kipp (2012). Bakır 100 m kanal = 90 m kalıcı bağlantı + en çok 10 m ara kablo: Fiber Optic Association. OS2 10G (10GBASE-LR) ve 40G (40GBASE-LR4) 10 km: Cisco modül veri sayfaları; **yalnız arama özetinde görüldü, sayfa açılamadı**, rapordan önce okunmalıdır. IEEE 802.3 ve ANSI/TIA-568 metinlerinin kendisi okunmadı. Arayüzdeki "tasarım varsayımı" ibaresi korunur. Aşım UYARI'dır (`kablo-mesafe`, ADR-022) |
| AP kablosu Cat6A PoE, bina içi omurga OM4, binalar arası OS2 seçimi; Cat6A fiyatı 35 TL/m + 200 TL sabit | `alan/kablo_turu.py`, `aktarim_eslemesi.py: CAT6A_POE` (yalnız `firat-osm`; Fırat örnek kampüsü Cat6 kalır) | Seçim tasarım kararı, fiyat "Kasım 2026 tasarım varsayımı" (ADR-039) |
| Kablo renkleri: OS2 sarı, OM4 turkuaz, bakır gri | `frontend/src/alan/kablo_renkleri.js` (ADR-041) | OS2 ve OM4: Fiber Optic Association'ın TIA-598 özeti (25 Aralık'ta okundu; standardın kendisi okunmadı). Tablo bina içi kablolar içindir, dış ortam kabloları genelde siyahtır; istisnalar olabilir. **Bakır grisi ve ekrandaki tonlar tasarım varsayımı** |
| Yönetim IP planı: altyapı `10.0.0.0/24`, erişim/sunucu `10.1.{b}.0/24`, AP `10.2.{b}.0/24` | `KampusAyarlari.yonetim_*` (H2 3a; önceden `ag_modeli_uret.py`) | Tasarım kararı (RFC 1918 özel blok içinde) |
| Şekli olmayan binanın 3B kutusu: 24 m × 24 m taban, yükseklik kat × 3,5 m | `frontend/src/alan/bina_kutusu.js` (`KUTU_KENAR_M`, `KAT_YUKSEKLIGI_M`; ADR-029, H3 P5) | **Tasarım varsayımı**, yalnız görselleştirme (analize girmez). 24 m, Fırat'taki en küçük temsilî şablonun (~25 m) yakınıdır; 3,5 m kat yüksekliği mevcut sentetik veriyle aynı orandır (BIDB 3 kat = 10,5 m). İkisi de ölçüm ya da kaynak değildir |

**Tohum fiyatları (Kasım 2026 tasarım varsayımı, TL; kaynaksız):**

| Cihaz modeli (sentetik) | Birim fiyat |
|---|---|
| Çekirdek switch 32×40G | 650.000 |
| Dağıtım switch 24×10G + 4×40G | 280.000 |
| Erişim switch 48×1G + 4×10G | 55.000 |
| Sunucu switch 48×10G + 6×40G | 320.000 |
| Kablosuz erişim noktası (çift bant) | 18.000 |

| Kablo türü | TL/metre | Sabit (iki uç modül + işçilik) |
|---|---|---|
| Bakır Cat6 1G | 25 | 150 |
| Çok modlu fiber OM4 10G (bina içi) | 45 | 6.000 |
| Çok modlu fiber OM4 40G (bina içi) | 45 | 24.000 |
| Tek modlu fiber OS2 10G (binalar arası) | 60 | 12.000 |
| Tek modlu fiber OS2 40G (binalar arası) | 60 | 40.000 |

Arşivlenen (gelecek çalışma) varsayımlar: alt ağ boyutlandırmada %25 adres payı ve OSPF maliyetleri (`arsiv/scripts/adresleme_uret.py`), telemetri formülleri (`arsiv/scripts/telemetri_uret.py`). Bu değerler bu sürümde kullanılmaz.
