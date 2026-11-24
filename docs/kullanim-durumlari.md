# Kullanım Durumları

> **Not:** Kapsam 24 Kasım 2026'da değişti. Sistem artık herhangi bir üniversite kampüsü için kullanılabilecek bir ağ tasarım aracıdır; Fırat Üniversitesi örnek kampüstür. Telemetriye dayanan kullanım durumları "gelecek çalışma" olarak işaretlenmiştir. Ayrıntı: `CLAUDE.md`.

Örnekler `docs/topoloji.md` dosyasındaki Fırat örnek kampüsüne göre verilmiştir: gerçek bina konumları, üç bölge (Batı, Orta, Doğu), iki yerleşke, üç katmanlı yapı ve yedek hatlar. Aynı kullanım durumları başka bir kampüs için de geçerlidir.

## Aktörler

| Aktör         | Tür   | Açıklama                                                                                                                                                                     |
| ------------- | ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ağ yöneticisi | İnsan | Sistemin tek kullanıcısıdır. Kampüs ağını görüntüler; kampüs, bina, cihaz ve kablo ekler, düzenler, siler; taslakları karşılaştırıp onaylar; arıza ve kapasite analizi yapar. |

## Kullanım durumları

Öncelik: **Z** = zorunlu, **Ö** = önemli, **İ** = isteğe bağlı (zaman kalırsa), **G** = gelecek çalışma (bu sürümde yapılmaz).

### Görüntüleme

| No    | Kullanım durumu           | Aktör         | Kısa açıklama                                                                                                                                         | Fırat örneğindeki karşılığı                                | Öncelik |
| ----- | ------------------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | ------- |
| UC-01 | Kampüs ağını 3D görüntüle | Ağ yöneticisi | Bina, cihaz ve ağ bağlantılarını üç boyutlu ortamda (ve 2B haritada) gösterir; binaların durumunu (ayakta, kısmi etkilenmiş, çevrimdışı) renkle yansıtır | 19 bina + veri merkezi, çekirdek–dağıtım–erişim katmanları | Z       |
| UC-02 | Kampüs ağını filtrele     | Ağ yöneticisi | Görünümü bir bölgeye ya da yerleşkeye daraltır                                                                                                        | K6 bölge kuralı, iki yerleşke                              | İ       |
| UC-03 | Bina detayını incele      | Ağ yöneticisi | Seçilen binanın kullanıcı sayısını, AP ve switch sayısını, bağlı olduğu dağıtım switch'ini ve yedek hattını gösterir                                  | Topoloji tablosundaki bina satırı                          | Z       |
| UC-04 | Cihaz detayını incele     | Ağ yöneticisi | Seçilen switch ya da AP'nin türünü, binasını, katını, yönetim adresini, bağlı olduğu cihazları ve port doluluğunu gösterir                            | BIDB-CS01/02, MUH/TEK/REK-DS01, erişim switch'leri, AP'ler | Z       |
| UC-05 | Hat detayını incele       | Ağ yöneticisi | Seçilen fiber hattın türünü (birincil/yedek), kapasitesini, uzunluğunu, beklenen (sentetik) yükünü ve uçlarındaki cihazları gösterir                  | K7 yedek hat, K8 kapasite, K9 fiber uzunluğu               | Z       |

### Kampüs ve topoloji düzenleme

| No    | Kullanım durumu                | Aktör         | Kısa açıklama                                                                                                                                                                                                 | Fırat örneğindeki karşılığı                  | Öncelik |
| ----- | ------------------------------ | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- | ------- |
| UC-13 | Topolojiyi içe aktar           | Ağ yöneticisi | Bina, cihaz ve hat bilgilerini CSV dosyalarından seçilen kampüse aktarır. Zorunlu alanları ve kayıtlar arasındaki bağlantı tutarlılığını kontrol eder; hatalı kayıtları kullanıcıya bildirir.                 | `data/topoloji.csv`, `devices.csv`, `links.csv` | Z       |
| UC-15 | Kampüs oluştur                 | Ağ yöneticisi | Yeni bir kampüs tanımlar (ad, harita merkezi, bölgeler). Kampüs boş başlar ya da UC-13 ile veri içe aktarılır. Kampüsler arasında geçiş yapılabilir.                                                           | Fırat örnek kampüs; ikinci örnek kampüs       | Z       |
| UC-16 | Bina ekle, düzenle, sil        | Ağ yöneticisi | Haritada konum seçerek bina ekler; ad, tür, kat ve kullanıcı sayısını düzenler; binayı siler. Silinen binanın cihaz ve hatlarının ne olacağı kullanıcıya gösterilir.                                            | 20 bina, K1–K6 kuralları                      | Z       |
| UC-17 | Cihaz ekle, düzenle, sil       | Ağ yöneticisi | Bir binaya switch ya da AP ekler, cihazın türünü ve katını düzenler, cihazı siler. Port kapasitesi ve katman kuralları denetlenir.                                                                              | 733 cihaz, K2 ve K5 kuralları                 | Z       |
| UC-18 | Kablo ekle, düzenle, sil       | Ağ yöneticisi | İki cihaz arasına bağlantı (kablo) ekler; türünü (birincil/yedek), kapasitesini düzenler, bağlantıyı siler. Fiber uzunluğu K9 kuralıyla otomatik hesaplanır.                                                    | 763 bağlantı, K7–K9 kuralları                 | Z       |
| UC-20 | Taslağı karşılaştır ve onayla  | Ağ yöneticisi | UC-16 – UC-19 değişiklikleri önce bir taslakta yapılır. Sistem taslağı mevcut tasarımla önce/sonra olarak karşılaştırır: etkilenen binalar, tek hata noktaları, tasarım uyarıları ve maliyet tahmini. Kullanıcı taslağı onaylar ya da vazgeçer. | Doğrulama testleri, SPOF listesi              | Z       |

### Analiz ve öneri

| No    | Kullanım durumu                   | Aktör         | Kısa açıklama                                                                                                                                                                                                                       | Fırat örneğindeki karşılığı                        | Öncelik |
| ----- | --------------------------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- | ------- |
| UC-07 | Tasarım uyarılarını görüntüle     | Ağ yöneticisi | Analiz motorunun her değişiklikten sonra ürettiği tasarım uyarılarını listeler: tek hata noktası (SPOF), dolu port, 20:1 aşırı abonelik aşımı, kural ihlali (K1–K9). Telemetriden bağımsızdır.                                       | 25 tek hata noktası, K8 kapasite, K1–K9            | Ö       |
| UC-10 | Arıza senaryosu çalıştır          | Ağ yöneticisi | Seçilen bir cihazı veya fiber hattı simülasyon ortamında devre dışı bırakır. Arızanın ağ üzerindeki etkilerini analiz ederek bağlantısı kesilen binaları, alternatif yedek yolları ve yedek bağlantıya geçebilen binaları gösterir. | Dağıtım switch'leri, birincil ve yedek hatlar (K7) | Z       |
| UC-11 | Yedeklilik analizini görüntüle    | Ağ yöneticisi | Yedek hattı olmayan binaları ve tek arıza noktalarını tespit ederek listeler. Öneri için UC-19 kullanılır.                                                                                                                          | Yedekli 8 bina / yedeksiz 11 bina (K7)             | Ö       |
| UC-12 | Kapasite senaryosu çalıştır       | Ağ yöneticisi | Kullanıcı sayısı arttığında hangi hatların ve AP'lerin kapasitesinin aşılacağını hesaplar                                                                                                                                           | K1–K2 kuralları, K8 kapasite                       | İ       |
| UC-19 | Yedek hat önerisi al              | Ağ yöneticisi | Yedeksiz bir bina için sistem, komşu bölgenin dağıtım switch'ine giden yedek hat önerir; hattın uzunluğunu (K9) ve maliyet tahminini gösterir. Kullanıcı öneriyi taslağa ekleyebilir (UC-20).                                       | Yedeksiz 11 bina, K7 ve K9                         | Ö       |

### Gelecek çalışma (bu sürümde yapılmaz)

Bu kullanım durumları telemetri verisine dayanır. Telemetri, simülatör ve MQTT kapsam dışı kaldığı için gelecek çalışmalara bırakılmıştır. İlgili eski dosyalar `arsiv/` klasöründedir.

| No    | Kullanım durumu                         | Aktör                | Kısa açıklama                                                                                                                     | Öncelik |
| ----- | --------------------------------------- | -------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ------- |
| UC-06 | Simüle Edilmiş Telemetriyi İzle         | Ağ yöneticisi        | Hat doluluğu, gecikme, cihaz durumu ve Wi-Fi istemci sayısı gibi ölçümleri düzenli aralıklarla günceller ve gösterir                | G       |
| UC-08 | Uyarıyı onayla                          | Ağ yöneticisi        | Uyarının görüldüğünü ve ilgilenildiğini kaydeder                                                                                  | G       |
| UC-09 | Geçmiş ağ durumunu tekrar oynat         | Ağ yöneticisi        | Seçilen tarih ve saatteki ağ durumunu telemetri geçmişinden yeniden gösterir                                                      | G       |
| UC-14 | Simüle Edilmiş Telemetri Üret ve Gönder | Telemetri simülatörü | Telemetri simülatörü, tanımlı sanal ağ cihazları ve bağlantılar için belirli aralıklarla ölçüm verileri üretir ve sisteme iletir. | G       |

## Özet

| Öncelik          | Kullanım durumları                               | Sayı |
| ---------------- | ------------------------------------------------ | ---- |
| Zorunlu          | UC-01, 03, 04, 05, 10, 13, 15, 16, 17, 18, 20    | 11   |
| Önemli           | UC-07, 11, 19                                    | 3    |
| İsteğe bağlı     | UC-02, 12                                        | 2    |
| Gelecek çalışma  | UC-06, 08, 09, 14                                | 4    |

Numaralar değiştirilmemiştir; eski belgelerdeki atıflar geçerliliğini korur. Yeni kullanım durumları UC-15'ten başlar.

## Kapsam dışı bırakılanlar

- **Kimlik doğrulama (sisteme giriş yapma):** Proje bir prototip olarak geliştirildiği için kullanıcı girişi yoktur. Sistemin tek kullanıcısı ağ yöneticisidir. Gerçek bir kurulumda üniversitenin mevcut kimlik doğrulama sistemiyle (örn. LDAP/SSO) entegrasyon gerekecektir; bu, gelecek çalışmalar kapsamındadır.
- **Gerçek ağdan veri:** Sistemdeki bütün ağ verileri sentetiktir. Gerçek bir kampüs ağıyla canlı veri entegrasyonu bu projenin kapsamı dışındadır.
- **Telemetri, simülatör ve MQTT:** gelecek çalışma (yukarıdaki tablo).
- **Batfish–FRR yapılandırma analizi:** gelecek çalışma. Adresleme verisi ve tasarım belgesi `arsiv/` klasöründe saklanmaktadır.
