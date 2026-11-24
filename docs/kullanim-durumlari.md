# Kullanım Durumları

Bu liste, `docs/topoloji.md` dosyasındaki ağ topolojisine göre ayarlanmıştır: gerçek bina konumları, üç bölge (Batı, Orta, Doğu), iki yerleşke, üç katmanlı yapı ve yedek hatlar.

## Aktörler

| Aktör                | Tür    | Açıklama                                                                                                         |
| -------------------- | ------ | ---------------------------------------------------------------------------------------------------------------- |
| Teknik personel      | İnsan  | Ağı izler, cihaz ve hat detaylarına bakar, uyarıları takip eder. Senaryo çalıştıramaz, topolojiyi değiştiremez.  |
| Ağ yöneticisi        | İnsan  | Görüntüleme ile izleme ve uyarı işlevlerini kullanır; ayrıca analiz ve senaryo çalıştırır, topolojiyi yönetir.   |
| Telemetri simülatörü | Sistem | Ağ cihazlarının ölçümlerini (hat doluluğu, gecikme, cihaz durumu, Wi-Fi istemci sayısı) üretip sisteme gönderir. |

## Kullanım durumları

Öncelik: **Z** = zorunlu, **Ö** = önemli, **İ** = isteğe bağlı (zaman kalırsa).

### Görüntüleme

| No    | Kullanım durumu           | Aktör                          | Kısa açıklama                                                                                                                                               | Topolojideki karşılığı                                     | Öncelik |
| ----- | ------------------------- | ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | ------- |
| UC-01 | Kampüs ağını 3D görüntüle | Teknik personel, Ağ yöneticisi | Bina, cihaz ve ağ bağlantılarını üç boyutlu ortamda gösterir; cihazların ve bağlantıların güncel durumlarını telemetri verileriyle dijital modele yansıtır. | 19 bina + veri merkezi, çekirdek–dağıtım–erişim katmanları | Z       |
| UC-02 | Kampüs ağını filtrele     | Teknik personel, Ağ yöneticisi | Görünümü Batı, Orta veya Doğu bölgesine; Mühendislik veya Rektörlük Yerleşkesi'ne daraltır                                                                  | K6 bölge kuralı, iki yerleşke                              | İ       |
| UC-03 | Bina detayını incele      | Teknik personel, Ağ yöneticisi | Seçilen binanın kullanıcı sayısını, AP ve switch sayısını, bağlı olduğu dağıtım switch'ini ve yedek hattını gösterir                                        | Topoloji tablosundaki bina satırı                          | Z       |
| UC-04 | Cihaz detayını incele     | Teknik personel, Ağ yöneticisi | Seçilen switch ya da AP'nin port durumu, CPU, sıcaklık ve VLAN bilgilerini gösterir                                                                         | BIDB-CS01/02, MUH/TEK/REK-DS01, erişim switch'leri, AP'ler | Z       |
| UC-05 | Hat detayını incele       | Teknik personel, Ağ yöneticisi | Seçilen fiber hattın türünü (birincil/yedek), kapasitesini, uzunluğunu, anlık yükünü ve uçlarındaki cihazları gösterir                                      | K7 yedek hat, K8 kapasite, K9 fiber uzunluğu               | Z       |

### İzleme ve uyarı

| No    | Kullanım durumu                 | Aktör                          | Kısa açıklama                                                                                                                                                                                                  | Topolojideki karşılığı | Öncelik |
| ----- | ------------------------------- | ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ------- |
| UC-06 | Simüle Edilmiş Telemetriyi İzle | Teknik personel, Ağ yöneticisi | Telemetri simülatörü tarafından üretilen hat doluluğu, gecikme, cihaz durumu ve Wi-Fi istemci sayısı gibi ölçümleri düzenli aralıklarla günceller ve gösterir; hatları doluluk seviyelerine göre renklendirir. | Tüm cihaz ve hatlar    | Z       |
| UC-07 | Uyarıları görüntüle             | Teknik personel, Ağ yöneticisi | Eşik aşımı, cihaz kapanması ve hat kopması gibi olayları listeler                                                                                                                                              | Tüm cihaz ve hatlar    | Ö       |
| UC-08 | Uyarıyı onayla                  | Teknik personel, Ağ yöneticisi | Uyarının görüldüğünü ve ilgilenildiğini kaydeder                                                                                                                                                               | —                      | İ       |

### Analiz ve senaryo

| No    | Kullanım durumu                 | Aktör         | Kısa açıklama                                                                                                                                                                                                                       | Topolojideki karşılığı                             | Öncelik |
| ----- | ------------------------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- | ------- |
| UC-09 | Geçmiş ağ durumunu tekrar oynat | Ağ yöneticisi | Seçilen tarih ve saatteki ağ durumunu yeniden gösterir                                                                                                                                                                              | Telemetri geçmişi                                  | Ö       |
| UC-10 | Arıza senaryosu çalıştır        | Ağ yöneticisi | Seçilen bir cihazı veya fiber hattı simülasyon ortamında devre dışı bırakır. Arızanın ağ üzerindeki etkilerini analiz ederek bağlantısı kesilen binaları, alternatif yedek yolları ve yedek bağlantıya geçebilen binaları gösterir. | Dağıtım switch'leri, birincil ve yedek hatlar (K7) | Z       |
| UC-11 | Yedeklilik analizini görüntüle  | Ağ yöneticisi | Yedek hattı olmayan binaları ve tek arıza noktalarını tespit ederek listeler. Mevcut ağ topolojisine göre alternatif bağlantı güzergâhları önerir.                                                                                  | Yedekli 8 bina / yedeksiz 11 bina (K7)             | Ö       |
| UC-12 | Kapasite senaryosu çalıştır     | Ağ yöneticisi | Kullanıcı sayısı arttığında hangi hatların ve AP'lerin kapasitesinin aşılacağını hesaplar                                                                                                                                           | K1–K2 kuralları, K8 kapasite                       | İ       |

### Veri yönetimi

| No    | Kullanım durumu                         | Aktör                | Kısa açıklama                                                                                                                                                                                                       | Topolojideki karşılığı | Öncelik |
| ----- | --------------------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ------- |
| UC-13 | Topolojiyi içe aktar                    | Ağ yöneticisi        | Cihaz, hat ve bina bilgilerini data/topoloji.csv dosyasından sisteme aktarır. Aktarım sırasında zorunlu alanları ve kayıtlar arasındaki bağlantı tutarlılığını kontrol eder; hatalı kayıtları kullanıcıya bildirir. | Z                      |
| UC-14 | Simüle Edilmiş Telemetri Üret ve Gönder | Telemetri simülatörü | Telemetri simülatörü, tanımlı sanal ağ cihazları ve bağlantılar için belirli aralıklarla ölçüm verileri üretir ve sisteme iletir.                                                                                   | Tüm cihaz ve hatlar    | Z       |

## Özet

| Öncelik      | Kullanım durumları                | Sayı |
| ------------ | --------------------------------- | ---- |
| Zorunlu      | UC-01, 03, 04, 05, 06, 10, 13, 14 | 8    |
| Önemli       | UC-07, 09, 11                     | 3    |
| İsteğe bağlı | UC-02, 08, 12                     | 3    |

## Kapsam dışı bırakılanlar

- **Kimlik doğrulama (sisteme giriş yapma):** Proje bir prototip ve demo olarak geliştirildiği için kullanıcı girişi bu sürümde yer almaz.Sistemdeki tüm ağ verileri ve telemetri ölçümleri simülasyon yoluyla oluşturulacağından, gerçek kampüs ağıyla canlı veri entegrasyonu bu projenin kapsamı dışındadır. Teknik personel ve ağ yöneticisi rolleri arasındaki ayrım, arayüzde rol seçimiyle gösterilir. Gerçek bir kurulumda üniversitenin mevcut kimlik doğrulama sistemiyle (örn. LDAP/SSO) entegrasyon gerekecektir; bu, gelecek çalışmalar kapsamında değerlendirilmiştir.
