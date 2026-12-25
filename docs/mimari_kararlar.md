# Mimari Kararlar (ADR)

> Her karar kısa bir **ADR** (Architecture Decision Record, mimari karar kaydı) olarak yazılır: **Bağlam** (sorun ne), **Seçenekler**, **Karar**, **Gerekçe**, **Bedeli** (bu kararla neyi kaybettik / neyi göze aldık).
> Bir karar değişirse eskisi silinmez; durumu "Yerini aldı: ADR-0xx" olur ve yeni ADR yazılır.
> Bütün veriler sentetiktir; Fırat Üniversitesi örnek kampüstür. Bu belgede kaynak gösterilmeyen değerlendirmeler tasarım değerlendirmesidir.

| No | Karar | Tarih | Durum |
|---|---|---|---|
| ADR-001 | Kapsam genelleştirme (her kampüs, Fırat örnek) | 24 Kasım 2026 | Kabul |
| ADR-002 | Batfish–FRR ve telemetri gelecek çalışmaya | 24 Kasım 2026 | Kabul |
| ADR-003 | Katmanlı monolit | 29 Kasım 2026 | Kabul |
| ADR-004 | PostgreSQL | 24 Kasım 2026 | Kabul |
| ADR-005 | Docker ile çalıştırma | 24 Kasım 2026 | Kabul |
| ADR-006 | SQLModel + Alembic | 24 Kasım 2026 | Kabul |
| ADR-007 | Refactor: önce taşı, sonra değiştir + golden master | 24 Kasım 2026 | Kabul |
| ADR-008 | Repository deseni (CSV → PostgreSQL) | 29 Kasım 2026 | Kabul |
| ADR-009 | Taslak = değişiklik listesi (Command) | 24 Kasım 2026 | Kabul |
| ADR-010 | Yedek hat önerisi: açgözlü algoritma | 24 Kasım 2026 | Kabul |
| ADR-011 | Küçük kararlar | 24 Kasım 2026 | Kabul |
| ADR-012 | Mantıksal topoloji editörü (React Flow) | 29 Kasım 2026 | Kabul |
| ADR-013 | 3B'de düzenleme kapsamı | 29 Kasım 2026 | Kabul (ilk hâli: 3B salt görüntüleme) |
| ADR-014 | Kampüsler arası tutarlılık servis katmanında | 30 Kasım 2026 | Kabul |
| ADR-015 | Depo seçimi yapılandırmadan; veritabanı yoksa 503 | 30 Kasım 2026 | Kabul |
| ADR-016 | Koordinatlar float kalır (kayıpsızlık sayısal düzeyde) | 30 Kasım 2026 | Kabul |
| ADR-017 | Yazma = değişiklik listesi; tek `uygula`; CSV salt okunur | 1 Aralık 2026 | Kabul |
| ADR-018 | Kurallar Strategy; GECERSIZ/CAKISMA/UYARI; yanıt biçimi ve HTTP kodları | 1 Aralık 2026 | Kabul |
| ADR-019 | Bina sütunları: saklanan / hesaplanan (tek doğruluk kaynağı) | 1 Aralık 2026 | Kabul |

---

## ADR-001 · Kapsam genelleştirme: her kampüs, Fırat örnek

- **Bağlam:** İlk sürüm yalnız Fırat kampüsünün sabit bir modeliydi. Bina kodları, sayılar ve katsayılar koda gömülüydü; kullanıcı ağı değiştiremiyordu.
- **Seçenekler:** (a) Yalnız Fırat'a özel bir dijital ikiz olarak kalmak. (b) Herhangi bir kampüs için kullanılabilen, düzenlenebilir bir tasarım aracı yapmak; Fırat örnek kampüs olur.
- **Karar:** (b). Fırat örnek kampüs olarak gelir; ikinci, kurgusal bir örnek kampüs eklenir.
- **Gerekçe:**
  - Bir aracın genel olduğu ancak ikinci bir kampüsle kanıtlanabilir.
  - Ağ yöneticisinin gerçek işi tasarımı değiştirip etkisini görmektir; salt görüntüleme bu işi karşılamaz.
  - Fırat'a özel sayılar (733 cihaz, 108 halka, 13.517 m) silinmez, regresyon testi olarak kalır.
- **Bedeli:** İş yükü belirgin biçimde artar: veritabanı, CRUD ve düzenleme arayüzü gerekir. Koda saklanmış Fırat varsayımlarının tek tek ayıklanması gerekir (`genellestirme_plani.md` bölüm 1).

## ADR-002 · Batfish–FRR ve telemetrinin gelecek çalışmaya bırakılması

- **Bağlam:** Eski planda yapılandırma analizi (Batfish–FRR) ve simüle telemetri (simülatör + MQTT) vardı. ADR-001 ile birlikte 5 haftaya sığmayacakları görüldü.
- **Seçenekler:** (a) Hepsini yapmaya çalışmak. (b) Yalnız telemetriyi bırakmak. (c) İkisini de gelecek çalışmaya bırakmak.
- **Karar:** (c). İlgili dosyalar silinmeden `arsiv/` klasörüne taşındı. UC-06, 08, 09, 14 "gelecek çalışma" olarak işaretlendi.
- **Gerekçe:**
  - İkisi de düzenleme ve tasarım aracının çekirdeğine katkı vermez.
  - Bağlılık analizi (networkx) yedeklilik ve arıza etki sorularını zaten cevaplıyor.
  - Telemetri sentetik olacağı için gerçek bir bilgi de katmazdı.
- **Bedeli:** Yönlendirme düzeyinde (protokol, yapılandırma) doğrulama yapılamaz; analiz yalnız fiziksel/mantıksal bağlılık düzeyindedir. Erişim katmanının transit olup olamayacağı gibi sorular bu yüzden danışmana bırakılır.

## ADR-003 · Katmanlı monolit

- **Bağlam:** Backend tek bir `main.py`'den ve `scripts/` klasöründen `sys.path` hilesiyle alınan koddan oluşuyor. CRUD, taslak, öneri ve maliyet eklenince bu yapı taşınamaz hâle gelir.
- **Seçenekler:** (a) Tek dosyada büyütmeye devam etmek. (b) Mikroservisler (analiz, CRUD, taslak ayrı servisler). (c) Katmanlı monolit: tek uygulama, içeride `api → servisler → alan`, yanında `depo` ve `altyapi`.
- **Karar:** (c). Klasörler: `backend/app/{api, servisler, alan, depo, altyapi}`.
- **Gerekçe:**
  - Tek kullanıcı, tek makine, tek geliştirici; mikroservisin getirdiği ağ çağrıları, ayrı dağıtım ve veri tutarlılığı sorunlarını gerektirecek bir yük yok.
  - Katmanlar sayesinde `alan` (ağ modeli, etki analizi) veritabanı ve FastAPI olmadan test edilir.
  - Doğrulayıcı da arayüz de aynı `alan` kodunu kullanır; sonuçlar aynı kalır.
- **Bedeli:** Tek dosyaya göre daha çok dosya ve dosyalar arası atlama olur. Katmanları ayrı ölçeklemek mümkün değildir; bu projede buna ihtiyaç da yoktur.

## ADR-004 · PostgreSQL

- **Bağlam:** Veri CSV dosyalarından okunuyor. Birden çok kampüs, düzenleme ve taslak için kalıcı ve tutarlı bir depo gerekiyor. Veri ilişkisel: kampüs → bina → cihaz → bağlantı.
- **Seçenekler:** (a) SQLite. (b) PostgreSQL. (c) MongoDB (belge veritabanı). (d) Neo4j (çizge veritabanı).
- **Karar:** (b) PostgreSQL.
- **Gerekçe:**
  - Yabancı anahtar, `UNIQUE`, `CHECK` kısıtları ve işlem (transaction) desteği; T1–T5 ve T8 gibi kurallar veritabanında da korunur.
  - `JSONB` (kampüs ayarları, bina şekli, CSV'nin ek sütunları) ve `INET` (yönetim IP'si) türleri hazır.
  - MongoDB'de ilişki ve bütünlük uygulama koduna kalır. Neo4j çizge sorgusunda güçlüdür, ama çizge hesapları zaten networkx ile bellekte yapılıyor ve ayrı bir sorgu dili (Cypher) öğrenmek gerekir.
  - **Dürüst not:** Tek kullanıcılı bu prototip için **SQLite da büyük ölçüde yeterli olurdu**; kurulum gerektirmez. PostgreSQL'in seçilmesinin asıl nedenleri `JSONB`/`INET`, gerçek bir kurulumdaki çok kullanıcılı kullanıma hazır olması ve sektörde yaygın olmasıdır.
- **Bedeli:** Ayrı bir sunucu süreci gerekir (ADR-005, Docker). Testler için ayrı bir test veritabanı açılır.

## ADR-005 · Docker ile çalıştırma

- **Bağlam:** PostgreSQL'in bir şekilde kurulması gerekiyor. Proje danışmanın ya da jürinin bilgisayarında da aynı biçimde çalışmalı.
- **Seçenekler:** (a) PostgreSQL'i doğrudan macOS'a kurmak (Homebrew / Postgres.app). (b) Docker Compose ile yalnız veritabanı konteyneri. (c) Her şeyi (backend + frontend + veritabanı) konteynerde çalıştırmak.
- **Karar:** (b). `docker-compose.yml` yalnız PostgreSQL'i çalıştırır; backend ve frontend her zamanki gibi yerelde çalışır.
- **Gerekçe:**
  - Sürüm dosyada sabitlenir; `docker compose up -d` her bilgisayarda aynı veritabanını kurar ve kaldırması da kolaydır.
  - Backend ve frontend yerelde kalınca hata ayıklama ve hızlı yeniden yükleme (`--reload`, Vite) bozulmaz.
  - Port yalnız `127.0.0.1`'e açılır; şifreler `.env`'de durur, depoya girmez.
- **Bedeli:** Docker Desktop'ın kurulu ve **açık** olması gerekir (motor kapalıyken konteyner başlamaz). Disk ve bellek kullanır. Docker komutlarının PATH sorunu kurulum belgesinde anlatılır.

## ADR-006 · SQLModel + Alembic

- **Bağlam:** Python'dan veritabanına erişmek ve şema değişikliklerini izlemek gerekiyor. Süre kısa, ekip tek kişi.
- **Seçenekler:** (a) Ham SQL (`psycopg`). (b) SQLAlchemy 2.0 ORM. (c) SQLModel (SQLAlchemy'nin üstünde, pydantic tabanlı). Şema için: elle SQL dosyaları ya da Alembic göçleri.
- **Karar:** SQLModel + Alembic; sürücü `psycopg` 3, senkron çalışma.
- **Gerekçe:**
  - SQLModel, FastAPI ile aynı yazarın kütüphanesidir; tablo sınıfı ve pydantic şeması aynı dille yazılır, öğrenme eğrisi kısadır.
  - Altında SQLAlchemy çalışır; `JSONB` gibi özel alanlar `sa_column` ile yazılır, gerekirse doğrudan SQLAlchemy'ye inilebilir.
  - Alembic ile her şema değişikliği numaralı bir dosya olur; "şema nasıl evrildi" sorusunun cevabı budur, `downgrade` ile geri alınabilir.
- **Bedeli:** SQLModel, SQLAlchemy'ye göre daha genç ve belgesi daha incedir; karmaşık durumlarda iki kütüphaneyi birlikte bilmek gerekir. Katmanlı mimaride tablo sınıfları `depo/`'da kalmalı, `alan/` bunları import etmemelidir (ADR-003).

## ADR-007 · Refactor yöntemi: önce taşı, sonra değiştir + golden master

- **Bağlam:** Analiz kodu (`load`, `graph`, `Ctx`) `scripts/topoloji_dogrula.py` içinde. Katmanlı yapıya taşınırken danışmana sunulan 22/22 ve 13/13 sonuçlarının sessizce değişmesi en büyük risk.
- **Seçenekler:** (a) Taşırken bir yandan da düzeltmek ve genelleştirmek. (b) Sıfırdan yeniden yazmak. (c) Önce davranışı hiç değiştirmeden taşımak, sonra küçük adımlarla değiştirmek; her adımda çıktıyı eskisiyle karşılaştırmak.
- **Karar:** (c). Kanıt olarak **golden master** (altın kopya) kullanılır: `docs/dogrulama_raporu.md` ve `data/dogrulama_sonuclari.json` taşımadan sonra `git diff` ile birebir aynı olmalıdır.
- **Gerekçe:**
  - Bir adımda yalnız bir şey değiştiği için sonuç değişirse nedeni hemen bulunur.
  - Golden master, mevcut kodun her ayrıntısı için ayrı birim testi yazmadan "davranış aynı kaldı" demeyi sağlar.
  - Doğrulayıcı (22), mutasyon testi (13) ve pytest her adımdan önce ve sonra çalışır.
- **Bedeli:** Adım sayısı artar; bazı çirkin kodlar bir süre olduğu gibi taşınır. Golden master "aynı" olduğunu kanıtlar, "doğru" olduğunu kanıtlamaz; doğruluk mevcut testlere dayanır.

## ADR-008 · Repository deseni (CSV → PostgreSQL geçişi)

- **Bağlam:** Bugün veri CSV'den okunuyor, H1'de PostgreSQL'e geçilecek. Geçiş sırasında arayüzün ve doğrulayıcının bozulmaması, testlerin veritabanı olmadan da koşabilmesi gerekiyor.
- **Seçenekler:** (a) Servislerin içinde doğrudan CSV okuyup sonra SQL'e çevirmek. (b) Bir depo arayüzü (Python `Protocol`) tanımlayıp iki uygulama yazmak: `CsvDeposu` ve `SqlDeposu`.
- **Karar:** (b). Arayüz alan tarafında tanımlanır (bağımlılık içe doğru); `depo/` iki uygulamayı içerir. Hangisinin kullanılacağına `main.py` FastAPI `Depends` ile karar verir.
- **Gerekçe:**
  - Servisler "veri nereden geliyor" sorusunu bilmez; CSV'den SQL'e geçiş tek bir satırdır.
  - Kayıpsız aktarım kanıtı kolaylaşır: iki depo aynı Fırat modelini vermelidir (aynı test, iki depo).
  - Birim testleri bellek içi ya da CSV deposuyla hızlı çalışır.
- **Bedeli:** Bir soyutlama katmanı daha eklenir. İki uygulamanın aynı davranması ortak testlerle sürekli sınanmalıdır. Taslak ve CRUD gibi yazma işleri yalnız `SqlDeposu`'nda olacaksa `CsvDeposu` salt okunur kalır (YAGNI).
- **Uygulama (30 Kasım):** `depo/sql_deposu.py` yazıldı; ters eşleme `depo/aktarim_eslemesi.py: kayittan_satira` (dosya bu yüzden `servisler/`'den `depo/`'ya taşındı: depo → servisler bağımlılığı oluşmasın). İki deponun aynı satırları, aynı grafı, aynı senaryo ve SPOF sonuçlarını verdiği `tests/firat/test_firat_kanitlar.py`'de sınanır. Seçim `api/bagimliliklar.py`'de (ADR-015).

## ADR-009 · Taslak = değişiklik listesi (Command)

- **Bağlam:** Kullanıcı değişiklikleri önce taslakta yapacak, önce/sonra karşılaştırıp onaylayacak. Taslağın nasıl saklanacağı seçilmeli.
- **Seçenekler:** (a) Her taslak için tabloların tam kopyası. (b) Asıl tablolarda `taslak_id` sütunu ile işaretli satırlar. (c) Taslağı sıralı bir değişiklik listesi olarak saklamak (`ekle / guncelle / sil` + veri); her değişiklik bir **Command** nesnesi.
- **Karar:** (c). Tablolar: `taslak` ve `taslak_degisiklik`. Karşılaştırmada mevcut model belleğe alınır, değişiklikler sırayla uygulanır (`AgModeli.uygula`), iki model aynı analizden geçer.
- **Gerekçe:**
  - Kopya tutulmaz, veri tutarsızlığı olmaz; değişiklik listesi aynı zamanda "ne değişti" raporudur.
  - "Son değişikliği geri al" listeden son kaydı silmekten ibarettir.
  - Senaryo B de aynı yapıyla salt okunur bir taslak olarak saklanabilir (ADR-011).
- **Bedeli:** Karşılaştırma her seferinde modeli yeniden kurup değişiklikleri uygular; Fırat boyutunda hızlı olması beklenir ama ölçülmelidir. Taslak açıkken kampüs değişirse çakışma olabilir; onayda `temel_surum == kampus.surum` kontrolü yapılır.

## ADR-010 · Yedek hat önerisi: açgözlü algoritma, `k_edge_augmentation` isteğe bağlı

- **Bağlam:** Yedeksiz bir binaya tek arızada çevrimdışı kalmayacak, en ucuz yedek hat önerilmeli. Öneri hocaya adım adım anlatılabilmeli.
- **Seçenekler:** (a) Bina bazında açgözlü (greedy) yöntem: adayları üret, maliyete göre sırala, `Ctx.impact` sınamasını geçen en ucuzunu seç. (b) Kampüs geneli: networkx `k_edge_augmentation(k=2)` ile maliyet ağırlıklı kenar ekleme. (c) Tam sayılı programlama (ILP) ile en iyi çözüm.
- **Karar:** (a) ana yöntem; (b) zaman kalırsa ek özellik; (c) kapsam dışı.
- **Gerekçe:**
  - (a) her bina için az sayıda aday olduğundan hızlıdır ve her adımı açıklanabilir.
  - Her öneri arıza etki analiziyle gerçekten sınanır; "öneri binayı gerçekten koruyor mu" sorusu kesin cevaplanır.
  - (b) kenar bağlılığına bakar, dağıtım switch'inin çökmesini (düğüm arızası) kapsamaz ve ağırlıklı durumda yaklaşık çözüm verir; bu yüzden tek başına yeterli değildir.
- **Bedeli:** Açgözlü yöntem bina bazında karar verir; kampüs genelinde toplam maliyetin en düşük olduğunu garanti etmez (iki binanın ortak bir hatla korunabileceği durumları kaçırabilir).

## ADR-011 · Küçük kararlar

Tek tek ADR gerektirmeyecek kadar küçük, ama "neden?" diye sorulabilecek kararlar:

- **Kurgusal ikinci kampüs:** Gerçek bir üniversiteye benzemeyen "Örnek Kampüs B (kurgusal)". *Gerekçe:* gerçek veri yasağı (değişmez kural 1) ve Fırat'tan bilerek farklı (iki katmanlı, tek bölge) olması saklı varsayımları ortaya çıkarır. *Bedeli:* gerçekçilik iddiası yoktur.
- **Senaryo B salt okunur taslak:** Fırat'a bağlı, `salt_okunur = TRUE` bir taslak; `data/senaryo_b/` regresyon için kalır. *Gerekçe:* taslak özelliğinin hazır örneği olur ve yanlışlıkla onaylanıp mevcut tasarımı (A) değiştiremez. *Bedeli:* taslak tablosunda tek bir istisna alanı (`salt_okunur`).
- **Erişim katmanı transit (H2-K4 eki, 2 Aralık):** ACCESS ↔ ACCESS farklı binada (bir binanın erişim switch'i başka binanınkine bağlanırsa, o bina diğerinin üzerinden "transit" geçer) şimdilik **422** ("tanımsız bağlantı türü"; `alan/baglanti_turu.py`). Danışman onaylarsa **UYARI** "erişim katmanı transit" olur; bunun için `uplinks()` (bina hattı yalnız dağıtım/çekirdeğe giden BUILDING_UPLINK'i sayıyor) ve `capacity_ext` (transit binanın yükü ara binanın hattına da biner) uyarlanmalı. *Gerekçe:* HATA = fiziken imkânsız ya da tutarsız; UYARI = mümkün ama kötü tasarım. Transit fiziken mümkündür, ama analiz bugün onu doğru hesaplayamadığı için onaya kadar HATA'dır. *Bedeli:* bazı gerçek kampüslerde görülen zincir (daisy-chain) bina bağlantıları kurulamaz. Soru `CLAUDE.md` ve plan 11.3'te açık.
- **Silmek yerine arşiv:** Kapsam dışı dosyalar silinmedi, `arsiv/`'e taşındı. *Gerekçe:* gelecek çalışma için emek korunur, geçmiş git'te de görünür kalır. *Bedeli:* depo büyür; arşivdeki betikler eski yollar yüzünden oradan çalışmaz.

## ADR-012 · Mantıksal topoloji editörü (React Flow, Packet Tracer benzeri)

- **Bağlam:** Kullanıcının cihaz ekleyip iki cihaz arasına kablo çekebilmesi gerekiyor. Haritada bir binanın içindeki onlarca cihaz aynı noktaya düşer; küçük noktalar arasında kablo çekmek zordur.
- **Seçenekler:** (a) Yalnız haritada (2B) düzenleme. (b) Harita + ayrı bir mantıksal topoloji ekranı; asıl düzenleme mantıksal ekranda. (c) Mantıksal ekranı sıfırdan kendi tuvalimizle (Canvas/SVG) yazmak.
- **Karar:** (b), hazır kütüphane olarak **React Flow** ile. Cihaz kataloğundan sürükle-bırak ile cihaz eklenir, cihazlar arasına kablo çekilir (kablo türü seçilir, boş port kontrol edilir), cihazlar bina bina gruplanır. Harita fiziksel görünüm olarak kalır (bina ekleme, arıza durumu).
- **Gerekçe:**
  - Sürükle-bırak ve "uçtan uca kablo çekme" ağ mühendislerinin Packet Tracer'dan tanıdığı bir etkileşimdir; öğrenmesi kolaydır.
  - React Flow düğüm, kenar, sürükleme, yakınlaştırma ve gruplamayı hazır verir; kendi tuvalimizi yazmak H3'ün tamamını alırdı.
  - Üç görünüm aynı veriyi kullanır; birinde yapılan değişiklik diğerlerinde görünür.
- **Packet Tracer'dan farkı:** CLI (cihaza komut yazma) ve paket simülasyonu **yoktur**. Odağımız gerçek kampüs haritası, fiziksel mesafe, arıza etki analizi, maliyet ve taslak karşılaştırmasıdır.
- **Bedeli:** Yeni bir bağımlılık ve öğrenme eğrisi. Fırat'ta 733 cihaz tek ekranda kalabalık olur; bina grupları katlanarak açılır. Mantıksal ekrandaki düğüm konumları ayrıca saklanmalıdır (fiziksel konumdan farklıdır).

## ADR-013 · 3B'de düzenleme kapsamı

- **Bağlam:** 3B sahne projenin en görünür parçası. 24 Kasım'da "3B salt görüntüleme" kararı verilmişti; mantıksal ekran (ADR-012) eklenince 3B'de ne kadar düzenleme yapılacağı yeniden soruldu.
- **Seçenekler:** (a) Yalnız görüntüleme. (b) Binaya tıklayınca açılan yan panelden form ile basit cihaz ekleme. (c) 3B'de tam sürükle-bırak düzenleme (cihaz yerleştirme, kablo çekme).
- **Karar:** (b). 3B'de kablo çekme yoktur; kablo mantıksal ekranda çekilir.
- **Gerekçe:**
  - Form, mantıksal ekrandaki aynı "cihaz ekle" servisini çağırır; yeni bir iş kuralı yazılmaz.
  - Tam düzenleme (c) derinlik algısı, bina iç mekânının modellenmesi ve kamera kontrolüyle çakışma gibi sorunlar yüzünden haftalarca sürerdi.
  - 3B, sunumda "değişiklik her görünüme yansıyor" mesajını verir.
- **Bedeli:** 3B'deki düzenleme sınırlıdır. Takvim sıkışırsa ilk kırpılacaklardandır (`genellestirme_plani.md` bölüm 11.2); o durumda (a)'ya dönülür.

## ADR-014 · Kampüsler arası tutarlılık servis katmanında (bileşik FK şimdilik yok)

- **Bağlam:** Her tabloda `kampus_id` var ve kodlar kampüs içinde benzersiz. Ama `cihaz.bina_id → bina.id` gibi basit yabancı anahtarlar yalnız "o bina var mı?" diye bakar, "o bina **aynı kampüste** mi?" diye bakmaz. Bir hata sonucu Fırat'taki bir cihaz, B kampüsündeki bir binaya bağlanabilir; bağlantının iki ucu da farklı kampüslerde olabilir. Veritabanı bunu tek başına engellemez.
- **Seçenekler:**
  - (a) **Bileşik yabancı anahtar:** `bina`'ya `UNIQUE (id, kampus_id)` eklenir; `cihaz`'da FK `(bina_id, kampus_id) → bina(id, kampus_id)` olur. Aynısı bağlantının iki ucu için `cihaz(id, kampus_id)` ile yapılır. Kural veritabanında kesin korunur.
  - (b) **Tetikleyici (trigger):** ekleme/güncellemede kampüsleri karşılaştıran bir PL/pgSQL fonksiyonu.
  - (c) **Servis katmanında kontrol (H2):** `topoloji_servisi` cihaz/bağlantı eklerken binanın ve uçların aynı kampüste olduğunu denetler, tutarsızsa HATA döner; testle sınanır.
- **Karar:** (c), şimdilik. (a) ileride tek bir Alembic göçüyle eklenebilir.
- **Gerekçe:**
  - Bütün yazmalar tek bir yoldan geçecek: API → `servisler/` (ADR-003). Kullanıcı veritabanına doğrudan yazmıyor; tek aktör var.
  - Servis zaten bina, cihaz ve bağlantıyı kampüs koduyla (`/api/kampusler/{kod}/...`) arayacak; kayıt başka kampüsteyse "bulunamadı" der. Kontrol bu akışın doğal parçası, ek bir kural değil.
  - (a) her tabloya ek benzersizlik ve ikişer sütunlu FK getirir; SQLModel'de `__table_args__` ile elle yazılır ve şema okunması zorlaşır. Kısa sürede (H1 1 günlük iş) asıl hedef tabloların kurulmasıdır (YAGNI).
  - (b) iş kuralını veritabanına gizler, Python testleriyle izlemesi zordur.
- **Bedeli:** Kural yalnız uygulama kodunda korunur; servisi atlayan bir yazma (elle SQL, gelecekteki hatalı bir betik) tutarsız kayıt oluşturabilir. Bunu azaltmak için içe aktarma (2 Aralık) da servis/depo üzerinden yazılır ve kayıpsızlık testi her şeyi doğrular. Çok kullanıcılı gerçek bir kuruluma geçilirse (a) eklenmelidir.

## ADR-015 · Depo seçimi yapılandırmadan; veritabanına ulaşılamazsa 503

- **Bağlam:** API artık veritabanından okuyabiliyor (SqlDeposu), ama Docker Desktop kapalıyken PostgreSQL yoktur. Geliştirme sırasında bu sık olur. Ayrıca H1 sonuna kadar eski adresler (`/api/binalar` ...) ile yeni adresler (`/api/kampusler/{kod}/...`) birlikte çalışmalı (karar 9, 10).
- **Seçenekler (veritabanı yokken):** (a) Uç noktalar 503 ve çözüm mesajı döner. (b) Sessizce CSV'ye düşülür, `/api/saglik` "yedek" der. (c) Uygulama hiç açılmaz.
- **Karar:** (a). Hangi deponun kullanılacağı `.env`'deki `DEPO_TURU` (`sql` varsayılan, `csv`) ile seçilir; seçim tek yerde, `api/bagimliliklar.py: depo_fabrikasi`'nda yapılır ve uç noktalara FastAPI `Depends` ile verilir. Kampüs modeli (satırlar + `Ctx`) kod başına bir kez kurulur (`servisler/kampus_servisi.py: KampusOnbellegi`). Eski ve yeni adresler tek bir router fabrikasından (`api/kampus_okuma.py: okuma_router`) iki farklı model bağımlılığıyla üretilir.
- **Gerekçe:**
  - Sessiz düşüş, kullanıcının hangi veriyi gördüğünü gizler; H2'de yazmalar gelince CSV'ye "yazılmış gibi" görünen değişiklikler kaybolurdu. Açık hata, çözümü de söyler (Docker'ı aç ya da `DEPO_TURU=csv`).
  - (c) arayüzde yalnız "backend'e ulaşılamadı" gösterir; nedeni kaybolur. 503 + mesaj arayüzde aynen görünür.
  - Router fabrikası: eski ve yeni adresin yanıtı yapısı gereği aynıdır; 16 Aralık'ta eski adresler tek satırla kalkar.
  - Testler `app.dependency_overrides` ile aynı uç noktaları CSV'ye ve test veritabanına bağlar; golden master (CSV-API = SQL-API, eski = yeni adres) bu sayede otomatik.
- **Bedeli:** Docker'sız çalışmak için `.env`'de bir satır değiştirmek gerekir. Önbellek yüzünden API açıkken komut satırından `ice --yeniden` yapılırsa uvicorn yeniden başlatılmalıdır (H2'de yazma işlemleri önbelleği kendisi temizleyecek). CSV deposu yalnız tek kampüsü (`firat`) tanır.

## ADR-016 · Koordinatlar float kalır (kayıpsızlık sayısal değer düzeyinde)

- **Bağlam:** `bina.enlem`/`boylam` veritabanında `float` (double precision). Kayıpsızlık testi, `38.10` gibi sonu sıfırlı bir koordinatın `38.1` olarak geri döndüğünü gösterdi: sayı aynı, metin farklı. Fırat verisinde böyle değer yok; Fırat dosyaları bayt bayt aynı çıkıyor.
- **Seçenekler:** (a) Float kalsın. (b) Sütunlar `NUMERIC` olsun (Alembic göçü); metin de birebir korunur.
- **Karar:** (a).
- **Gerekçe:** `38.10` ile `38.1` aynı konumdur; mesafe (K9), harita ve 3B hesapları sayıyı kullanır, metni değil (YAGNI). Göç ve `Decimal` dönüşümü bir kazanç getirmeden iş ve risk ekler.
- **Bedeli:** Başka bir kampüsün CSV'si sonu sıfırlı koordinat içerirse, dışa aktarılan dosya metin olarak farklı (değer olarak aynı) olur. Bu davranış `tests/depo/test_sql_deposu.py: test_sinir_koordinat_metni_degil_sayisal_degeri_korunur` ile belgelenir. Metin eşitliği gerekirse tek göçle (b)'ye geçilebilir.

## ADR-017 · Yazma = değişiklik listesi; depoda tek `uygula`; CSV deposu salt okunur

- **Bağlam:** H2'de bina, cihaz ve kablo eklenip düzenlenip silinecek. H4'te aynı değişiklikler önce bir taslakta toplanacak (ADR-009). Yazma yolu şimdi öyle kurulmalı ki taslak geldiğinde ikinci bir yazma yolu yazılmasın. Ayrıca API, Docker kapalıyken CSV deposuyla da çalışabiliyor (ADR-015).
- **Seçenekler (yazma biçimi):** (a) Depoda tek metot: `uygula(değişiklik listesi)` (Command). (b) Varlık başına metotlar (`bina_ekle`, `cihaz_sil` …). (c) Servis doğrudan SQLModel oturumu kullanır.
- **Seçenekler (CSV):** (a) Salt okunur; yazma isteği açık hata (405). (b) CSV dosyalarına yaz. (c) Uygulamada bellek içi yazılabilir depo.
- **Karar:** Yazma (a): her kullanıcı işlemi `[(varlik, Degisiklik), …]` listesine çevrilir. Liste `YazilabilirDepo.uygula` ile **tek işlemde** yazılır (ya hepsi ya hiçbiri) ve `kampus.surum` 1 artar. CSV (a): `CsvDeposu` yazma arayüzünü uygulamaz; servis `SaltOkunurDepo` fırlatır, API 405 döner. `YazilabilirDepo`, `DepoArayuzu`'ndan ayrı bir `Protocol`'dür. Kampüs listeleme/ekleme ayrı bir `KampusDeposu`'dur (`SqlKampusDeposu`, `CsvKampusDeposu`).
- **Gerekçe:**
  - Liste biçimi `taslak_degisiklik` tablosuyla ve `SqlDeposu.taslak_degisiklikleri()` çıktısıyla aynıdır. H4'te değişen tek adım "listeyi asıl tabloya yaz" yerine "listeyi taslağa yaz" olur; taslak onayı da yine `uygula` çağrısıdır. Kanıt: Fırat'ın veritabanı kopyasına Senaryo B'nin 7 değişikliği `uygula` ile yazılınca `data/senaryo_b/` birebir çıkıyor (`tests/firat/test_firat_yazma.py`).
  - Birden çok kaydı etkileyen işlemler (zincirli bina silme, bina taşınınca K9 uzunlukları) tek listedir; ya tamamı yazılır ya hiçbiri.
  - Yazmadan önce aynı liste bellekteki modele uygulanır (`AgModeli.uygula`, `alan/fark.py: farki_uygula`), kurallar önce/sonra modele bakar. Veritabanına giden ve denetlenen değişiklik aynı nesnedir.
  - Ayrı arayüz, arayüz ayrımı ilkesidir (SOLID "I"): CSV deposuna "yazamam" diyen boş metotlar eklenmez.
  - CSV (b) `data/` dosyalarını, yani golden master'ı ve 22/22 kanıtını değiştirirdi. CSV (c), yeniden başlatınca kaybolan "yazılmış gibi" değişiklikler üretirdi (ADR-015'teki sessiz kayıp kaygısı).
- **Bedeli:**
  - Kodları kimliğe çevirme depodadır (`_referans_id`); başka kampüsün kaydı "yok" sayılır (ADR-014 bu yolla uygulanır).
  - Docker'sız çalışırken düzenleme yapılamaz.
  - Servis testleri için `tests/sahte_depo.py` (bellek içi, yalnız testte) gerekti. Veritabanının gerçek davranışı (tek işlem, kısıtlar) ayrıca `tests/depo/test_sql_deposu_yazma.py`'de sınanır.
  - Yazmalar bir kilitle sırayla yapılır (tek kullanıcı). Çok kullanıcıda `surum` ile iyimser kilit gerekir.

## ADR-018 · Tasarım kuralları Strategy; GECERSIZ / CAKISMA / UYARI; yanıt biçimi ve HTTP kodları

- **Bağlam:** Her yazmada kurallar denetlenmeli. Plan bölüm 5 "HATA varsa 422" diyordu. H2 planında (karar H2-K10) hatanın türüne göre farklı kod istendi. Ayrıca Fırat'ta zaten 25 SPOF var; bunların her yanıtta tekrar edilmesi gürültü olur.
- **Seçenekler:** Kural yapısı: (a) her kural ayrı sınıf, ortak sözleşme (Strategy); (b) tek büyük doğrulama fonksiyonu. Yanıttaki uyarılar: (a) yalnız bu değişikliğin getirdikleri; (b) hepsi. Silme yanıtı: (a) 200 + gövde; (b) 204 gövdesiz. Kodlar: (a) 404/409/422 ayrımı; (b) bütün HATA'lar 422.
- **Karar:** Hepsinde (a).
  - **Kurallar:** `alan/kurallar.py`'de her kural `Kural` sözleşmesine uyar (`kod`, `seviye`, `denetle(once, sonra, liste)`). Seviyeler: `GECERSIZ` (istek tek başına geçersiz → 422), `CAKISMA` (mevcut durumla çakışma → 409), `UYARI` (kaydedilir, yanıtta döner). İlk kurallar T4 (kendine bağlantı, GECERSIZ) ve T6 (izole cihaz, UYARI).
  - **Yalnız yeni bulgular:** kurallar "önce" modelde de çalıştırılır, (kural, öğe) kimliğine göre fark alınır. Önceden var olan bir sorun ilgisiz bir yazmayı engellemez.
  - **Yanıt:** `{kayit, hatalar, uyarilar, ozet}`; `ozet = {once, sonra}`, her biri `{spof, yedeksiz_bina, asiri_abonelik_20_1, cevrimdisi_bina}`.
  - **Kodlar:** 404 adresteki kayıt yok; 405 salt okunur depo; 409 çakışma (kod/IP var, dolu port, yinelenen kablo, onay gerektiren silme); 422 gövde geçersiz (başka kampüsün ucu dahil). Alan katmanı HTTP bilmez (`alan/hatalar.py`); çeviri yalnız `main.py: HATA_KODLARI`'ndadır.
  - **Veritabanı hataları (son savunma hattı):** `SqlDeposu` yalnız bilinen kısıtları çevirir: UNIQUE → 409; FK ekleme/güncellemede (referans yok) → 422; FK silmede (bağlı kayıt var) → 409; CHECK → 422. Bağlantı hatası (`OperationalError`) 503'tür (ADR-015). Bunların dışındaki her veritabanı hatası (ör. NOT NULL) bir kod hatasıdır: loglanır ve olduğu gibi yükselir (500). Her şeyi 409/422'ye çevirmek, kod hatalarını kullanıcı hatası gibi gösterip gizlerdi.
  - **Bulgu kimliği:** önce/sonra farkı (kural kodu, ilgili kayıt kodu) çiftine göre alınır, mesaja göre değil. Mesajdaki sayı değişse de (20:1'i aşan binada oran 21:1 → 22:1) aynı bulgudur; yeni uyarı dönmez (`test_kurallar.py`).
- **Gerekçe:**
  - Her kural tek başına bozuk/sağlam örnekle test edilir. Yeni kural eklemek mevcut kurallara dokunmaz (açık/kapalı ilkesi).
  - 409 ile 422 ayrımı arayüze ne yapılacağını söyler: 422'de form düzeltilir, 409'da durum değişmeli (başka port seç, önce kabloyu sil, onay ver).
  - Kablo silmenin asıl sonucu "bina artık SPOF" uyarısıdır; 204 bu bilgiyi taşıyamazdı.
- **Bedeli / bulunan iki sorun (1 Aralık):**
  - `senaryolar.spof` arızasız hâlde zaten çevrimdışı olan binayı da sayıyordu. Düzenlemede bir AP'nin kablosu silinince ağdaki her eleman SPOF görünüyordu (örnek ağda 3 → 16). Artık yalnız arızasız hâlde ayakta olan binalar sayılıyor. Fırat'ta başlangıçta çevrimdışı bina olmadığı için rapor değişmedi (golden master, 22/22, 13/13).
  - Bu düzeltme yüzünden binayı koparan bir değişiklik özette "SPOF azaldı" gibi görünebilirdi. Bunun için özete `cevrimdisi_bina` eklendi.
  - "Yedeksiz bina" sayısı, birincil ve yedekten biri eksik olan binayı sayar. Yalnız yedek hattı kalan bina da tek hatlıdır.
  - Bir yazmada iki SPOF hesabı yapılır (Fırat'ta ~0,2 sn; "önce" önbellekteki modelde bir kez). H2 sonunda ölçülecek.

## ADR-019 · Bina sütunları: saklanan / hesaplanan (tek doğruluk kaynağı)

- **Bağlam:** `topoloji.csv`'nin 23 sütunundan 12'si kullanıcının girdiği değil, başka değerlerden türetilen sütunlardır. Bunlar kullanıcı sayısından K1–K5 kurallarıyla (`eszamanli, cihaz, kablolu, port`), cihaz ve bağlantılardan sayımla (`ap, sw, birincil, birincil_m, yedek, yedek_m`) ve kuraldan metin olarak (`kural_yedek, deger_turu`) üretilir. H1'de kayıpsızlık için `bina.ek`'e metin olarak yazılmışlardı. H2'de cihaz ve kablo eklenince bunlar bayatlardı: bir AP eklenince `ap`, bir yedek hat çekilince `yedek` kendiliğinden değişmezdi.
- **Seçenekler:** (a) Hepsi yazmada hesaplanıp saklanır; bağlantı değişince bina satırı da güncellenir. (b) Saklanmaz, okumada hesaplanır. (c) Yeni binada boş bırakılır.
- **Karar:** (b), Tuğba'nın kararı (1 Aralık, H2-K3). Kullanıcı girdisi saklanır: `kod, ad, tur, kat, kullanici, enlem, boylam, kritik, yerleske, bolge, konum_kaynagi`, `elle_degerler`, `veri_merkezi_mi`. Diğer 12 sütun saklanmaz; `SqlDeposu.binalar()` ve dışa aktarma bunları `alan/bina_hesabi.py` ile hesaplar. Ek olarak API için `ap_onerilen` ve `sw_onerilen` (K2/K5 hedefi) hesaplanır.
  - `ap` / `sw` **sayılır**: binadaki AP sayısı; erişim + sunucu switch'i sayısı (doğrulayıcının T11 tanımı; BIDB'nin `sw = 2` değeri 2 sunucu switch'inden gelir).
  - `port` hedefe göre hesaplanır: ⌈(AP önerisi + kablolu) × 1,2⌉ (K4). AP önerisi `max(⌈cihaz / 25⌉, kat)`'tır (K2; her katta en az bir AP).
  - `birincil`/`yedek`: binanın PRIMARY/BACKUP `BUILDING_UPLINK`'inin hedefi `"{cihaz} ({hedef binanın bölgesi})"`; hedef aynı binadaysa "Kendi binası (dağıtım burada)"; hat yoksa "Yok"; veri merkezinde "—".
  - Elle değer (Fırat'ta yalnız BIDB: ap 6, kablolu 60, sw 2) kuralın yerine geçer. İçe aktarmada `deger_turu`'ndaki "manuel: …" listesinden `bina.elle_degerler`'e yazılır.
  - K7 eşiği ayar oldu: `KampusAyarlari.yedek_hat_esigi` (Fırat 1500).
- **Gerekçe:**
  - Bağlantılar ve cihazlar tek doğruluk kaynağı olur; çelişen iki kopya oluşamaz.
  - İçe aktarma bu sütunları saklamaz ama **denetler**: CSV'deki değer hesapla aynı değilse aktarım satır ve sütunla durur. Böylece kayıpsızlık korunur.
  - Kanıt 1 güçlendi. Fırat'ı yeniden içe aktarıp dışa aktarınca 5 CSV bayt bayt aynı çıkıyor: artık bu, "formüller Fırat verisini birebir üretiyor" demek. 20 bina × 12 sütun = 240 değer, `tests/alan/test_bina_hesabi.py`.
- **Bedeli:**
  - Bina okuması cihaz ve bağlantıları da okur (Fırat'ta ~1.500 satır; önbellekte kampüs başına bir kez).
  - Bir CSV'nin hesaplanan sütunu kurala uymuyorsa (başka bir kampüsün elle doldurduğu dosya) içe aktarılamaz. O sütunu silmek ya da `deger_turu`'nda "manuel" demek gerekir.
  - Yazma isteğinde gelen hesaplanan sütunlar yok sayılır, hata verilmez. Neden: H4'te iki CSV'nin farkından gelen bir taslakta bu sütunlar bir cihaz/bağlantı değişikliğinin sonucu olarak değişmiş görünür.
  - Veritabanında `bina.deger_turu` sütunu artık kullanılmıyor (boş). Kaldırmak bir göç ister; YAGNI, şimdilik kalır.

## ADR-020 · Bina yazma: yan etkiler aynı listede, "sonra" modeli tazelenir, sınırlar DTO'da

- **Bağlam:** H2 2b'de bina eklenip düzenlenip silinecek (UC-16). Üç soru çıktı: (1) Bina taşınınca ona bağlı binalar arası hatların uzunluğu (K9) ve cihazı olan bina silinince cihaz/bağlantılar ne olacak? (2) Kurallar ve yanıttaki özet bellekteki "sonra" modeline bakıyor; ama hesaplanan bina sütunları (ADR-019) "önce"den kalıyordu: kullanıcı sayısı değişen binanın 20:1 hesabı eski değerle yapılırdı. (3) Hatalı gövde (kat 0, enlem 95, çok büyük sayı) nerede yakalanmalı?
- **Seçenekler:**
  - (1) (a) Servis, mevcut modele bakıp ek değişiklikleri (hat uzunlukları, zincirli silme) kullanıcının değişikliğiyle tek listede birleştirir. (b) Veritabanı tetikleyicisi / `ON DELETE CASCADE`. (c) Uzunluklar okumada hesaplanır.
  - (2) (a) `AgModeli.uygula`, ayar verilmişse hesaplanan sütunları yeniler. (b) Kurallar satır yerine her seferinde kendisi hesaplar; özet bayat kalır.
  - (3) (a) DTO (pydantic) sınırları → 422, istek servise gitmez. (b) Servis/depo denetler. (c) Veritabanı CHECK kısıtları.
- **Karar:** Hepsinde (a).
  - Yan etkiler `alan/bina_degisiklikleri.py`'de saf fonksiyonlar: `k9_degisiklikleri` (bir ucu taşınan binada, öbürü başka binada, uzunluğu K9 ile tutulan hatlar; T14'ün denetlediği küme), `bina_baglilari` + `silme_degisiklikleri` (sıra: bağlantı → cihaz → bina). Liste kilit içinde, o anki modelden üretilir (`TopolojiServisi._isle`).
  - Cihazı olan binayı silmek `?zincir=true` olmadan 409'dur; `ayrinti`'da silinecek cihazlar ve bağlantılar (karar 7).
  - `AgModeli`'ye `ayar` ve `elle_degerler` eklendi; `YazilabilirDepo`'ya `ayarlar()` ve `elle_degerler()`. `uygula` yeni modelin bina satırlarını `bina_hesabi.binalari_yenile` ile tazeler (`SqlDeposu.binalar()` ile aynı hesap). Ayarsız model (küçük analiz testleri) eskisi gibi davranır.
  - Veri merkezi işareti `tur == 'Veri merkezi'`dan türer (içe aktarmayla aynı). İkinci veri merkezi `TekVeriMerkezi` kuralıyla 409 (CAKISMA); kısmi benzersiz indeks son savunma hattıdır.
  - Yeni UYARI kuralları: `K7-yedek-hat-eksik` (yedek gereken binada birincil ya da yedekten biri yok), `K2-ap-eksik`, `K5-switch-eksik` (sayılan < öneri). Fırat ve Senaryo B'de hiç bulgu üretmezler (test).
  - DTO sınırları: `kod` `^[A-Z0-9]{2,10}$`; `ad`/`tur` boş değil (boşluklar kırpılır); `kat` 1–200; `kullanici` 0–1.000.000; enlem ±90, boylam ±180; bilinmeyen alan 422; PATCH'te boş gövde, `null` ve `kod` 422.
- **Gerekçe:**
  - Tek liste = tek işlem (ADR-017): bina taşınıp hatları eski uzunlukta kalamaz; H4'te taslağa da aynı liste yazılır, taslak karşılaştırması uzunluk farkını görür. CASCADE (1b) karar 7'deki "önce onay" adımını atlardı ve taslağa yazılamazdı. (1c) T14/T20'nin denetlediği ve CSV'ye yazılan `fiber_length_m` sütununu kaldırmak demekti.
  - "Sonra" modeli kaydedildikten sonra okunacak modelle aynı olmalı; yoksa yanıttaki özet ve bina kaydı yanlış olur.
  - DTO sınırları 500'leri önler: sınırsız bir sayı INTEGER'ı taşırır (`DataError`); bu bir kısıt ihlali olmadığı için ADR-018'e göre 500 dönerdi. Kod deseninde tire yok, çünkü cihaz kodları `BINA-EK` biçimindedir (`graf.kisa_ad`).
- **Bedeli:**
  - Üst sınırlar (kat 200, kullanıcı 1.000.000) ölçüm değil, makul tasarım varsayımıdır; Türkçe harfli bina kodu girilemez.
  - Her bina yazmasında bina hesabı iki kez yapılır (önce/sonra; Fırat'ta 20 bina, ölçülemeyecek kadar kısa).
  - Zincirli silmede başka binaların hatları da gider (ör. dağıtım binası silinince Batı binalarının birincil hatları); bunu kullanıcı 409'daki listede görür, yanıtta özet ve uyarılar söyler.
  - Fırat'ta doğrulandı: MUH taşınınca 8 hat (L0002/3 ve MUH-DS01'e bağlı 6 bina hattı) T14 ile tutarlı yenilenir; geri taşınınca veri CSV ile birebir aynı (`tests/firat/test_firat_bina_yazma.py`).

## ADR-021 · Cihaz yazma: kod/IP önerisi alan katmanında, model satırda değil haritada, bağlı cihaz silme onaylı

- **Bağlam:** H2 3a'da cihaz eklenip düzenlenip silinecek (UC-17). Plan: "kod ve yönetim IP otomatik önerilir"; katalogda aynı türde birden çok model olabilir; Fırat'ın IP planı (`10.0.0.x`, `10.1.{b}.x`, `10.2.{b}.x`) `scripts/ag_modeli_uret.py`'de sabitti.
- **Seçenekler:**
  - Öneri: (a) alan/'da saf fonksiyon, servis kilit içinde çağırır; (b) veritabanı dizisi (sequence); (c) arayüz üretir.
  - Model: (a) istekte isteğe bağlı, yoksa türün varsayılanı; (b) her türün tek modeli kalsın.
  - Modelin bellekte tutulduğu yer: (a) `AgModeli.cihaz_modelleri` haritası; (b) cihaz satırına `model` sütunu.
  - Bağlantısı olan cihazı silme: (a) 409 + liste, `?zincir=true`; (b) doğrudan sil.
- **Karar:** Hepsinde (a) (Tuğba'nın kararı, 2 Aralık: model ve silme).
  - `alan/cihaz_onerisi.py`: kod `{BİNA}-{AS|AP|DS|CS|SS}{sıra}` (AP üç hane), sıra = en büyük + 1; ad Fırat kalıbıyla; IP: çekirdek/dağıtım altyapı ağında, erişim/sunucu switch'i ve AP binanın ağında (b = binadaki cihazlardan okunur, yoksa kullanılmayan en küçük numara). Şablonlar `KampusAyarlari`'nda (`yonetim_*`), kurulurken denetlenir (geçerli, özel IPv4). Ağ doluysa 409.
  - `GET .../cihazlar/oneri` yazmaz; `POST` verilmeyen kod/ad/IP/rolü aynı fonksiyonla doldurur.
  - Kurallar: `T8-ip-gecersiz` (geçersiz ya da özel olmayan IP, 422), `T8-ip-cakisma` (aynı IP, değerle karşılaştırılır, 409), `cihaz-bina-kat` (bina bu kampüste yok ya da kat 1..bina katı dışında, 422; bina katı cihazların altına indirilirse de çalışır).
  - PATCH: ad, kat, yönetim IP'si, rol, model. Kod, tür ve bina değişmez (422). Bina değişimi (taşıma) ayrı commit'te gelecek.
  - Katalog: `YazilabilirDepo.katalog()` ve `cihaz_modelleri()`. Varsayılan model = türün kimlik sırasıyla ilk kaydı.
  - **H2-K13 (2 Aralık):** Katalog adresi kampüsün altındadır: `GET /api/kampusler/{k}/katalog/cihazlar` = genel modeller + o kampüse özel modeller. İlk taslaktaki `/api/katalog/...` kaldırıldı. Parça 4'te kablo türleri `/api/kampusler/{k}/katalog/kablolar` olacak. Başka kampüsün özel modeli bu kampüste "yok" sayılır (422; ADR-014).
  - **H2-K12 değişti (2 Aralık):** IP önerisi eklendi. Gerekçe: yeni cihazlar Fırat'ın adres düzenini sürdürür (`MUH-AP065` → `10.2.3.65`); şablonlar `KampusAyarlari`'ndadır (kampüse göre değişir, kurulurken denetlenir); öneri yazma kilidi içinde o anki modelden üretilir (iki eşzamanlı istek aynı adresi alamaz, sonuç yine T8'den geçer). **IP yine de boş bırakılabilir:** gövdede `"yonetim_ip": null` → IP'siz cihaz; alan hiç gönderilmezse öneri kullanılır; PATCH'te `null` IP'yi kaldırır. Bunun için Alembic **0003** `cihaz.yonetim_ip`'yi boş bırakılabilir yaptı (`uq_cihaz_kampus_ip` aynı kalır: NULL'lar eşit sayılmaz, birden çok IP'siz cihaz olabilir). IP'siz cihazda T8 kuralları bulgu üretmez. IP verilmiş ya da boş bırakılmışsa adres aranmaz (ağ dolu olsa da 409 yok).
- **Gerekçe:**
  - Öneri kilit içinde o anki modelden üretilir: iki eşzamanlı istek aynı kodu/IP'yi alamaz, sonuç yine kurallardan (T8) geçer. Veritabanı dizisi Fırat'ın `MUH-AP065` gibi bina bazlı numarasını üretemezdi; arayüz üretseydi kural iki yerde yazılırdı.
  - Model satıra konsaydı `devices.csv` biçimi ve dışa aktarılan dosya değişirdi (Kanıt 1, golden master). Değişiklikteki `model` anahtarı `AgModeli`'de haritaya, `SqlDeposu`'nda `cihaz.katalog_id`'ye yazılır; `ek`'e düşmez (test).
  - Bağlı cihaz silme, bina silmeyle aynı onay akışını kullanır; dağıtım switch'inin kazara silinmesini önler.
- **Bedeli:**
  - Silinen cihazın kodu yeniden kullanılmaz (sıra en büyük + 1); numaralarda boşluk kalabilir.
  - Yeni binanın IP numarası, ilk cihaz eklenince belirlenir; binada hiç cihaz yokken önerilen numara, başka bir binaya cihaz eklenince değişebilir.
  - Katalog ekleme/düzenleme uç noktası yok (kırpma listesinde 4.); yalnız okuma.
  - 0003'ün geri alınması (downgrade), IP'siz cihaz varken PostgreSQL tarafından reddedilir; bilerek böyle (veri sessizce silinmesin, uydurma IP yazılmasın). Önce o cihazlara IP verilmelidir (`tests/altyapi/test_veritabani.py`).
  - Doğrulayıcının T8 testi şimdilik Fırat'a göredir (her cihazın IP'si var); IP'siz cihazı olan bir kampüs dışa aktarılıp doğrulanırsa T8 onu işaretler. İkinci kampüste (H4) T8 bu karara göre güncellenmelidir.
  - Fırat'ta doğrulandı: varsayılanlarla eklenen AP `MUH-AP065` / `10.2.3.65`; silinince veri CSV ile birebir aynı; 733 cihazın modeli tohum modeli (`tests/firat/test_firat_cihaz_yazma.py`).

### ADR-021 eki · Cihaz taşıma (2 Aralık, ayrı commit)

- **Bağlam:** Tuğba'nın kararı (2 Aralık): cihaz başka binaya taşınabilsin; hatların uzunluğu (K9), bina içi/arası durumu ve kablo türü aynı işlemde güncellensin. Kabul: Fırat'ta BIDB-CS02 → KUT = `data/senaryo_b/`.
- **Karar:**
  - `PATCH .../cihazlar/{kod}` gövdesinde `bina`. Kod değişmez (H2-K11; Senaryo B'de de `BIDB-CS02` KUT'tadır).
  - `alan/cihaz_tasima.py: tasima_degisiklikleri` tek liste üretir: cihaz (`building_id`, `region`) + bağlı her hattın değişen alanları: binalar arası → K9 uzunluk ve "K9 (bina koordinatlarından)"; bina içi → uzunluk boş ve hat türüne göre bina içi dayanak metni; SRLG adlandırmaya uyuyorsa yeniden adlandırılır (`SRLG-{kaynak}-{hedef}` / `SITE-{bina}`), uymuyorsa (elle verilmiş) dokunulmaz. Bu iki kural Fırat A ve Senaryo B'deki 763 hattın hepsinde doğrulandı.
  - Kablo türü CSV'de olmadığı için listede değil: `SqlDeposu`, cihazın binası değişince bağlı hatların `kablo_turu_id`'sini aynı işlemde yeniden seçer (eklemedeki kuralın aynısı).
  - Boş değişiklik listesi (aynı binaya "taşıma") hiçbir şey yazmaz, sürüm artmaz.
- **Sonuç (kabul testi, `tests/firat/test_firat_cihaz_tasima.py`):**
  - Cihazlar ve binalar `data/senaryo_b/` ile birebir; bağlantılarda uzunluk ve SRLG birebir.
  - **Fark 1 (bilerek):** 6 hattın uzunluk dayanağı metni. Senaryo B senaryoya özgü "K9 – senaryo B sentetik varsayımı" notunu yazar; genel taşıma "K9 (bina koordinatlarından)" yazar (uzunluk gerçekten koordinatlardan hesaplandı). Bu sayede geri taşıma A'yı birebir verir.
  - **Fark 2 (kablo türü, yalnız veritabanında):** L0001 (40G), L0009 ve L0011 (10G) çok modlu → tek modlu fiber. L0003/05/07 zaten binalar arasıydı, değişmez.
  - **Bilinen eksiklik kapandı:** Senaryo B taslağı uygulanınca kablo türü önceden değişmiyordu (plan 4.2 notu). Taslak CS02'nin bina değişikliğini içerdiği için artık depo onu da yeniler; taslak sonrası satırlar yine `data/senaryo_b/` ile aynı (Kanıt 4 bozulmadı).
  - Yanıt: yeni uyarı yok; özet önce = sonra (SPOF 25). Taşıma mantıksal grafiği değiştirmez; fiziksel risk farkı (SRLG, ortak güzergâh) doğrulama raporundaki A/B karşılaştırmasında ölçülür.
  - Geri taşıma (KUT → BIDB): cihaz, bina, bağlantı satırları ve kablo türleri başlangıçla birebir.
- **Bedeli:**
  - Senaryoya özgü dayanak notları (ör. "senaryo B sentetik varsayımı") taşımada korunmaz.
  - Kablo türü yalnız cihaz taşımada yenilenir; bir hattın uçları değişmediği sürece başka bir durumda gerekmez (H2-K11: uçlar değiştirilemez). H4'te maliyet karşılaştırması kablo türünü depodan (`baglanti_kablo_turleri`) okumalı.

### ADR-021 eki 2 · Port doluluğu (3b, 2 Aralık)

- **Karar (H2-K6 + karar 6):** Kapasite = cihazın katalog modelinin port + uplink sayısı; kullanılan = bağlı kablo sayısı; ayrı sütunda tutulmaz (`alan/port_dolulugu.py`, `AgModeli.port_durumu`). Model kaydı yoksa türün varsayılan modeli; katalog yoksa (CSV deposu) kapasite `None`, kural denetlemez.
- **Kural `port-dolu` (CAKISMA, 409):** yalnız bu değişiklik listesinde kablosu EKLENEN ya da modeli DEĞİŞEN cihazlara bakar. Neden "sonra modelin tamamı" değil? H2-K9'un kimlik farkı (kural, öğe) önceden aşılmış bir cihaza eklenen yeni kabloyu "eski bulgu" sayıp geçirirdi; karar 6 ise yeni kabloda HATA ister. İlgisiz yazmalar önceden aşılmış cihaz yüzünden engellenmez.
- **Cihaz detayı:** `GET /api/kampusler/{k}/cihazlar/{kod}` = satır + model + `port {kullanilan, kapasite, bos}`; yazma yanıtındaki cihaz kaydı da aynı.
- **Fırat:** hiçbir cihaz aşmıyor; en yoğun erişim switch'i 13/52, dağıtım 13/28, çekirdek 6/32, sunucu switch'i 5/54; 617 AP'nin hepsi 1/1 (tek portu switch'e bağlı), yani bir AP'ye ikinci kablo 409 (`tests/firat/test_firat_port.py`).
- **Bedeli:** Hıza göre port ayrımı yok (1G kablo 10G uplink portunu da "doldurur"); port numarası yok. İçe aktarılan verideki aşım UYARI'sı 4b'de yapıldı (`port-asimi` kuralı, `/uyarilar`; ADR-022).

## ADR-023 · Bağlantı yazma: tür uçlardan, rol eksik olana göre, birincil/yedek değişimi yer değiştirme

> Numara notu: ADR-022 kablo–mesafe sınırına ayrıldı (H2-K7, parça 4b); 4a'nın kararı bu yüzden ADR-023'tür.

- **Bağlam:** Parça 4a'da kablo eklenip düzenlenip silinecek (UC-18). H2-K4: tür ve yön uçlardan çıkarılır, kullanıcı seçmez. 2 Aralık'ta üç soru Tuğba'ya soruldu.
- **Karar:**
  - **Tür tablosu** `alan/baglanti_turu.py`: AP → ACCESS/SERVER_SWITCH = AP_ACCESS 1G (yalnız bina içi); ACCESS ↔ ACCESS = ACCESS_RING 10G (yalnız bina içi); ACCESS → DISTRIBUTION **ve ACCESS → CORE** = BUILDING_UPLINK (`bina_hatti_gbps`); DISTRIBUTION → CORE = DIST_CORE (`dagitim_cekirdek_gbps`); SERVER_SWITCH → CORE = SERVER_UPLINK 10G; CORE ↔ CORE = CORE_INTERCONNECT 40G. Kaynak alt katmandır. Fırat A ve Senaryo B'nin 763 hattının hepsi, uçlar hangi sırayla verilirse verilsin, bu tablodan birebir çıkar (test). Tanımsız eşleşme 422; farklı binalardaki iki erişim switch'inin mesajı "erişim katmanı transit, danışman kararı bekleniyor" der (H2-K4).
  - **ACCESS → CORE izinli (Tuğba, 2 Aralık):** iki katmanlı (collapsed core) ikinci örnek kampüs (plan bölüm 9) API'den kurulabilsin. `uplinks()` ve kapasite hesabı hedefin türüne bakmadığı için değişiklik gerekmedi (test: boş kampüste VM/FAK).
  - **Birincil/yedek rolü eksik olana göre (Tuğba, 2 Aralık):** üst hat grubunda (BUILDING_UPLINK → kaynağın binası, `uplinks()` ile aynı; DIST_CORE/SERVER_UPLINK → kaynak cihaz) PRIMARY yoksa PRIMARY (birincili silinmiş binada da), yalnız PRIMARY varsa BACKUP, ikisi de varsa 409. İstekte `yedek` verilebilir; çakışırsa `ust-hat-siniri` kuralı 409.
  - **PATCH yalnız `yedek` ve `srlg` (Tuğba, 2 Aralık):** birincil ↔ yedek değişimi **yer değiştirmedir**: grubun diğer hattı aynı listede ters role geçer; tek işlem, bina bir an bile tek hatlı kalmaz. Uçlar ve tür değişmez (H2-K11); uzunluk elle girilmez (K9 tek kaynak, T14).
  - Uzunluk, uzunluk dayanağı ve SRLG cihaz taşımadaki fonksiyonlarla (`alan/cihaz_tasima.py`); kod verilmezse sıradaki `L####`; kablo türü depoda (eklemedeki kural).
  - Yeni kurallar: `T5-ayni-kablo` (aynı iki cihaz, aynı tür, yön önemsiz → 409; H2-K5), `ust-hat-siniri` (grupta en fazla bir PRIMARY ve bir BACKUP → 409). Fırat'ta ikisi de bulgu üretmez.
  - `GET /api/kampusler/{k}/katalog/kablolar` (H2-K13).
- **Gerekçe:** Tür ve rol türetilince mantıksal ekranda kablo çekmek iki uç seçmekten ibarettir; tutarsız tür (çekirdekten AP'ye DIST_CORE) oluşamaz. Rolün sıraya değil eksiğe göre atanması, birincili silinmiş binaya eklenen hattın yedek kalıp binayı "yalnız yedekli" bırakmasını önler. Yer değiştirme tek işlem olduğu için arada SPOF/yedeksiz uyarısı oluşmaz.
- **Bedeli / sınırlılık:**
  - **En fazla iki üst hat:** bir bina (ya da dağıtım/sunucu switch'i) en fazla bir birincil ve bir yedek üst hatla modellenir. Üç yollu (ör. iki dağıtıma + doğrudan çekirdeğe) ya da aktif-aktif çoklu bağlantı (link aggregation) tasarımlar bu araçla kurulamaz. Neden kabul edildi? Analiz (`uplinks`, `capacity_ext`, K7) binayı iki hatla modelliyor; üçüncü hat hesapta sessizce kaybolurdu. Genişletmek analiz katmanını da değiştirmeyi gerektirir (gelecek çalışma).
  - Fırat'ta doğrulandı: L0047 silinip MUH'a yeni üst hat eklenince PRIMARY (L0764); L0048 birincil yapılınca L0047 yedek olur, uyarı yok, geri alınca birebir; yeni MUH → TEK hattı K9 uzunluğunda ve tek modlu fiberde; dolu AP'ye kablo 409 (`tests/firat/test_firat_baglanti_yazma.py`).

## ADR-022 · Kablo–mesafe sınırı veride; `/uyarilar` ve durum kuralları (parça 4b)

- **Bağlam:** H2-K7: kablo türünün azami uzunluğu olmalı ve aşılırsa kullanıcı uyarılmalı. H2-K14: `/uyarilar` parça 4'te. Kablo türü seçimi (bakır / çok modlu / tek modlu) üç yerde gerekiyordu: içe aktarma, yazma ve bu kural.
- **Seçenekler:** Sınır: (a) `kablo_turu.azami_uzunluk_m` sütunu; (b) kodda sabit. Aşım: (a) UYARI; (b) HATA. Kablo türü: (a) tek fonksiyon `alan/kablo_turu.py`; (b) depo ve kural ayrı ayrı.
- **Karar:** Hepsinde (a).
  - Alembic **0004**: `kablo_turu.azami_uzunluk_m` (boş = sınır bilinmiyor, denetlenmez); genel tohum kayıtlarına **tasarım varsayımı** değerler: Cat6 100 m, OM4 10G 400 m, OM4 40G 150 m, OS2 10G ve 40G 10.000 m (H2-K7'deki "OS2 10.000 m" iki hıza da uygulandı). Kaynak uydurulmadı; `docs/kaynaklar.md` bölüm 5'te.
  - Kural `kablo-mesafe` (UYARI): `fiber_length_m` > azami. Uzunluk ölçüm değil K9 tahmini, sınır da varsayım; kesin olmayan iki değerin karşılaştırması kaydı engellemez.
  - `alan/kablo_turu.py: kablo_turu_sec` tek kaynak: içe aktarma (`kablo_turu_adi` artık onu çağırır), `SqlDeposu._kablo_turu_id` (veritabanındaki genel + kampüse özel liste) ve `AgModeli.kablo_turu`. Kanıt: Fırat'ın 763 hattında modelin seçtiği tür = veritabanına yazılan tür.
  - Durum kuralları (UYARI): `SPOF` (öğe: cihaz ya da bağlantı kodu), `20:1-asimi`, `port-asimi` (karar 6: içe aktarılan veride port aşımı UYARI). SPOF ve 20:1 listesi `AgModeli`'de bir kez hesaplanır, özet ve kurallar paylaşır.
  - `GET /api/kampusler/{k}/uyarilar`: bütün kurallar değişikliksiz çalıştırılır; `{uyarilar, sayilar, ozet}`, sıra GECERSIZ → CAKISMA → UYARI. Fırat: 25 SPOF + 9 bina 20:1 (doğrulama raporuyla aynı); CSV-API = SQL-API. CSV deposunda elle değerler satırdan okunur (yoksa BIDB için yanlış K5 uyarısı çıkıyordu).
- **Gerekçe:** Sınır veride olunca kaynak bulunduğunda yalnız değer değişir. SPOF'un kural olması H2-K8'i tamamlar: kablo silme yanıtı artık "L0048 artık SPOF" der (yalnız özetteki sayı değil). `/uyarilar` ile yazma yanıtı aynı kuralları kullanır: arayüzün uyarı paneli ve yanıt aynı dili konuşur.
- **Bedeli / sınırlılık:**
  - Bina içi hatların uzunluğu tanımsızdır; bakır AP kablosunun 100 m sınırı bu yüzden denetlenemez (yalnız binalar arası fiber).
  - Her yazmada SPOF hesabı iki kez yapılır ("önce" önbellekte). Ölçüm (2 Aralık, Fırat, test veritabanı): yazma 0,2–0,5 sn, `/uyarilar` ilk çağrı 0,28 sn, önbellekli 0,004 sn; < 1 sn hedefi tutuyor.
  - ~~**20:1 görünmezliği:** `capacity_ext` birincil hattı olmayan binayı atlar (parça 1a). Birincil hattı silinen bina ara durumda 20:1 listesinden düşer, hat geri gelince "yeni" uyarı olarak döner (L0047 → MUH).~~ **Düzeltildi (2 Aralık, 4c):** `alan/kapasite.py: etkin_hatlar`: yalnız yedek hattı kalan binada kalan hat birincil sayılır, bina tek hatlı kabul edilir (trafik gerçekte o hatta biner); hiç hattı olmayan bina atlanmaya devam eder (çevrimdışı bina özette ayrıca sayılır). L0047 silinince MUH 20:1 listesinde kalır, özet "iyileşme" göstermez, hat geri gelince yapay "yeni" uyarı dönmez (`tests/firat/test_firat_baglanti_yazma.py`, `tests/alan/test_kapasite.py`). M12'nin hedef satırına (`s1 = ...`) dokunulmadı; Fırat'ta her binanın birincili olduğu için golden master, 22/22 ve 13/13 aynı.

## ADR-024 · Bina türü sabit listeden; bağlantı yanıtında kablo türü (/docs denemesi, 3 Aralık)

- **Bağlam:** Elle `/docs` denemesinde bina türü "Veri Merkezi" yazıldı; veri merkezi `tur == "Veri merkezi"` ile tanındığı için bina sıradan bina sayıldı (`veri_merkezi: false`) ve K7 yanlış "yedek hat gerekli" uyarısı verdi. Ayrıca bağlantı yanıtında kablo türü yoktu (H3 ekranı ve H4 maliyeti için gerekli).
- **Seçenekler (tür):** (a) serbest metin, eşleşmede büyük/küçük harf yok sayılır; (b) yalın Enum (yalnız tam yazım kabul); (c) sabit liste + yazım farkını tolere eden eşleştirme, tanınmayan tür 422; (d) türler veritabanında bir tablo (kampüse göre).
- **Karar:** (c). Liste `alan/bina_turu.py` (`BinaTuru`): Fırat'ın dört değeri (Fakülte, İdari, Destek binası, Veri merkezi) + yaygın türler (Rektörlük, Kütüphane, Yurt, Hastane, Laboratuvar, Spor tesisi, Yemekhane, Diğer; Tuğba, 3 Aralık). Fırat'ın binaları yeni türlere taşınmadı (KUT "Destek binası", REK "İdari" kalır; golden master). **Kritiklik türden türetilmez:** `kritik` ayrı alandır ("Hastane" kritik işaretlenmezse K7 uygulanmaz); türün davranışa tek etkisi "Veri merkezi"dir. Eşleştirme aksan/nokta işaretlerini atar, küçük harfe çevirir, `ı` → `i`, boşlukları teke indirir: "Veri Merkezi", "VERİ MERKEZİ", "fakulte" kabul edilir, **listedeki yazımla** kaydedilir. DTO'da tür `BinaTuru` (OpenAPI değerleri listeler); tanınmayan tür 422 ve geçerli türler mesajda. `GET /api/bina-turleri` (kampüsten bağımsız, veritabanısız çalışır; H3 açılır listesi). CSV içe aktarma aynı kuralı uygular (tanınmayan tür aktarımı durdurur).
- **Seçenekler (kablo türü):** (a) satıra (links.csv biçimi) yeni sütun; (b) yanıtta eklenen alan, `AgModeli.kablo_turu` ile (veritabanına yazılanla aynı kural).
- **Karar:** (b). `kampus_servisi.baglanti_gorunumu` okuma (`GET .../baglantilar`) ve yazma yanıtında (POST/PATCH) `kablo_turu` (ad) ekler; fiyat ve sınır `.../katalog/kablolar`'dan ada göre. `kablolar()` okuma arayüzüne (`DepoArayuzu`) taşındı; `CsvDeposu` tohum listeyi verir (CSV = SQL).
- **Gerekçe:** (a)/(b) tür için ya yanlış eşleşmeyi ya da gereksiz 422'yi bırakırdı; (d) bugün ihtiyaç yok (YAGNI), yeni tür = `BinaTuru`'na bir satır. Kablo türü satıra yazılsa dışa aktarılan CSV ve golden master değişirdi; yanıtta türetmek veriyi değiştirmez (Fırat'ın 763 hattında okunan = veritabanındaki, test).
- **Bedeli / sınırlılık:** Hoşgörülü eşleştirme kullanıcının yazımını sessizce düzeltir (yanıttaki `tur` düzeltilmiş hâli gösterir). Veritabanında `tur` için CHECK kısıtı yok: liste API ve içe aktarmada denetlenir. Fırat'ta "Veri Merkezi" türlü yeni bina artık 409'dur (BIDB zaten veri merkezi). Mesaj düzeltmeleri (K7 "hiç bina hattı yok", K2/K5 "K2 kuralı 12 AP öneriyor", SPOF çoğul "binalarını") davranışı değiştirmez; bulgu kimlikleri ve sayıları aynı.

## ADR-025 · Cihaz ve bağlantı yanıtı Türkçe adlı ve tipli (yalnız yanıt katmanında, 7 Aralık)

- **Bağlam:** Bina kaydı Türkçe ve tipliydi (`kod`, `kat`: sayı, `yedek_hat`: bool), cihaz ve bağlantı kaydı ise CSV sütun adlarıyla ve hep metindi (`"device_id"`, `"bandwidth_gbps": "40"`, `"primary_or_backup": "BACKUP"`). İstekte cihaz alanları zaten Türkçeydi (`CIHAZ_SUTUNU`), bu yüzden kullanıcı okuduğu kaydı aynen geri gönderemiyordu. H3 arayüzü iki dil ve iki tip görecekti.
- **Seçenekler:** (a) yanıt katmanında tek çeviri tablosu; (b) iç satırları, CSV'leri ve veritabanı eşlemesini Türkçeleştirmek; (c) her uçta ayrı ayrı pydantic yanıt modeli.
- **Karar:** (a). `api/semalar.py`: `CIHAZ_YANIT_ADI`, `BAGLANTI_YANIT_ADI`. Her satır şu üçlüdür: CSV sütunu → (yanıt adı, metin → değer, değer → metin). Cihaz adları istekteki `CIHAZ_SUTUNU`'nun tersidir, ek olarak `bolge`, `katman`, `durum`, `sentetik` gelir. Bağlantı adları: `kod`, `kaynak`, `hedef`, `tur`, `hiz_gbps`, `uzunluk_m`, `yedek`, `uzunluk_dayanagi`, `srlg`, `durum`, `sentetik`. Değerler tiplidir:
  - `hiz_gbps` ve `uzunluk_m` sayıdır; `uzunluk_m` bina içi hatta null olur.
  - `yedek` bool'dur, PATCH gövdesindeki `yedek` ile aynıdır.
  - `sentetik` bool'dur.
  - `kat` sayı ya da null'dır.
  - `yonetim_ip` IP'siz cihazda null olur (istekteki null ile aynı, H2-K12).
  - `tur` değerleri teknik kod olarak kalır (BUILDING_UPLINK, AP...).

  Çeviri yalnız `api/` katmanında uygulanır: liste, detay, öneri ve POST/PATCH yanıtındaki `kayit`. Eski `/api` adresleri aynı router fabrikasından kurulduğu için çeviriyi kendiliğinden alır. Tabloda olmayan alanlar olduğu gibi geçer: `model`, `port`, `kablo_turu` ve içe aktarılan CSV'nin ek sütunları.
- **Gerekçe:** Kurallar, doğrulayıcı, depo ve dışa aktarma CSV adlarıyla çalışır. (b) bunların hepsine dokunurdu ve golden master'ı bozardı. (c) aynı eşlemeyi birden fazla yere dağıtırdı. Tek tablo ters yönü de verdiği için kayıpsızlık test edilebilir: 733 cihaz ve 763 bağlantının her biri yanıt kaydından geri çevrilince deponun satırını birebir verir. Bu, CSV ve veritabanı depolarında, eski ve yeni adreste denendi (`tests/firat/test_firat_yanit_cevirisi.py`).
- **Bedeli / sınırlılık:** Bu API'de bir sözleşme değişikliğidir: frontend'in 4 dosyası (App, Harita2B, Sahne3B, 3b/Hat) uyarlandı. CSV'de "True"/"False" ve "PRIMARY"/"BACKUP" dışındaki bir değer kayıpsız çevrilemez, bu durumda çeviri hata verir (sessizce yanlış bool üretmez). Bu değerleri bugün yalnız içe aktarma ve servis yazıyor. OpenAPI'de kayıt alanları docstring'de anlatılıyor, ayrı bir şema modeli yok.

## ADR-026 · Frontend mimarisi: katmanlar, sunucu verisi, yönlendirme, stil, test (H3, 7 Aralık)

- **Bağlam:** H3'te arayüz tek `App.jsx` + iki görünümden 7 ekranlı, yazma yapan bir uygulamaya büyüyor (`docs/arayuz_tasarimi.md`). Bugün sunucu verisi elle `fetch` ile alınıyor, stil tek global CSS'te, test yok. Fırat'a özgü sabitler kodda duruyor (`OMURGA_BINA`, `HAZIR`, `merkez = 'BIDB'`). Danışman profesyonel bir görünüm bekliyor; Tuğba her katmanı jüriye anlatabilmeli.
- **Seçenekler:**
  - Sunucu verisi (K4): (a) elle `fetch` + kendi kancalar; (b) TanStack Query.
  - Ortak durum (K5): (a) Context + useReducer; (b) Zustand.
  - Sekmeler (K6): (a) react-router; (b) yalnız durum.
  - Stil (K3): (a) global CSS; (b) CSS değişkenleri + CSS Modules; (c) Tailwind.
  - Test (K13): (a) Vitest + Testing Library; (b) + Playwright.
  - Fontlar (K11): (a) CDN; (b) yerel paket.
  - Grafik (K12): (a) elle SVG; (b) Recharts.
  - Karo (K14): (a) CARTO koyu; (b) karosuz; (c) OSM karosu CSS filtresiyle koyulaştırılmış.
  - Elle deneme verisi (K10): (a) `firat`; (b) ayrı `firat-deneme` kampüsü; (c) ayrı veritabanı.
- **Karar (Tuğba, 7 Aralık):** K4 (b), K5 (a), K6 (a), K3 (b), K13 (a) ve Playwright duman testi H5'te, K11 (b), K12 (a), K14 (a), K10 (b). **K14 güncellendi (7 Aralık):** CARTO karoları artık API anahtarı istiyor (anahtarsız istekte "API KEY REQUIRED" filigranı; P1 elle kontrolünde görüldü). Yeni karar: **varsayılan karosuz koyu zemin** (bina noktaları ve hatlar; internet gerekmez, demoda en güvenli), **OSM karosu CSS filtresiyle koyulaştırılmış isteğe bağlı katman** (atıf görünür; OSM karo kullanım kurallarına uyulur: atıf, yalnız etkileşimli kullanım, toplu indirme yok). P5'te uygulanır. Klasörler backend katmanlarının karşılığıdır:

  | Frontend klasörü | Backend karşılığı | Görevi |
  | --- | --- | --- |
  | `api/` | `depo/` | Dışarıyla konuşan tek yer |
  | `alan/` | `alan/` | Saf JS; React ve `api` importu yok |
  | `durum/` | `servisler/` | Ortak arayüz durumu |
  | `ekranlar/`, `bilesenler/` | `api/` | Sunum |
  | `tasarim/` | — | Renk, yazı ve boşluk değişkenleri |

  Bağımlılık kuralını bir Vitest testi denetler. Fırat sabitleri veriden türetilir: veri merkezi = türü "Veri merkezi" olan bina; dağıtım binası = `DISTRIBUTION` cihazı olan bina. Hata gösterimi tek bir `ApiHatasi` ve `alan/hata_esleme.js` üzerinden yapılır (409 + `ayrinti` → zincir onay penceresi; 405/503 → kalıcı şerit).
- **Gerekçe:**
  - TanStack Query'nin "yazmadan sonra geçersiz kıl" mekanizması, backend'deki "yazınca önbelleği temizle" ilkesinin aynısıdır. Sağlık sayaçları her yazmadan sonra kendiliğinden tazelenir.
  - Context + useReducer yeterli (YAGNI).
  - Adreste sekme ve seçili öğe olunca sayfa yenilenince yer kaybolmaz; demoda bağlantı paylaşılabilir.
  - CSS Modules'ün ek bağımlılığı yok (Vite yerleşik).
  - Yerel fontlar ve karosuz yedek sayesinde internet olmadan demo yapılabilir.
  - Ayrı deneme kampüsü sayesinde asıl `firat` verisi golden master ile aynı kalır.
- **Bedeli:** Üç yeni bağımlılık (Query, router, fontlar) ve öğrenme yükü. 3B (WebGL) jsdom'da test edilemez, elle kontrol edilir. İsteğe bağlı OSM katmanı internet ister ve OSM'nin karo kullanım kurallarına bağlıdır; varsayılan zemin karosuz olduğu için demo internetsiz de çalışır.
- **Uygulama:**
  - **P1 (7 Aralık):** "önce taşı" (`git mv`: `3b/` → `ekranlar/Sahne3B/`, `Harita2B` → `ekranlar/Harita/`, `geo.js` → `alan/`, `api.js` → `api/istemci.js`, `styles.css` → `ekranlar/gorunum.css`; derleme aynı), sonra değiştir.
  - Fırat sabitleri `alan/kampus_turetme.js`'te veriden türetildi. Fırat'ta eski sabitlerle aynı sonucu verdiği testle kanıtlandı.
    - Değişen tek görünür şey: 3B bölge düğmelerinin etiketleri artık veriden ("Doğu / Orta / Batı"; eskiden elle "Rektörlük yerleşkesi / Merkez / Mühendislik yerleşkesi").
    - Hazır senaryolara üçüncü dağıtım switch'i de eklendi.
  - Sürümler: `@tanstack/react-query` 5, `react-router` 7 (K6 kararı; 8 çıkmış, bilerek 7), `@fontsource` 5, Vitest 5 + Testing Library 16.
  - `React.StrictMode` kullanılmadı: geliştirmede efektleri iki kez çalıştırır, 3B kamera uçuşu buna duyarlı.
  - `/` son açılan kampüse gider (tarayıcı deposu; yalnız kolaylık). Neden: geliştirme veritabanında listede `firat`'tan önce gelen bir `deneme` kampüsü var.
  - Elle kontrol bulgusu (7 Aralık): üst çubuğun doğal genişliği 1581 px'ti, 1920 dışındaki her ekranda sayfa yatay kayıyordu. Esnek düzene geçildi (grid + `minmax(0, …)`, kısa etiketler, sarma, kapatılabilir yan panel; `arayuz_tasarimi.md` 9 "Ekran genişlikleri").
  - Playwright bu yüzden H5 yerine P1'de, **tek bir genişlik kontrolüyle** başladı (`e2e/genislik.spec.js`, `npm run test:e2e`). Kendi sunucularını 8001 (backend, `DEPO_TURU=csv`, veritabanına dokunmaz) ve 5174 portunda açar; Vite'ın proxy hedefi `API_HEDEF` ortam değişkeniyle değişir. K13'teki uçtan uca duman testi H5'te bu dosyanın yanına eklenir.

## ADR-027 · Mantıksal topoloji ekranı: React Flow, elle katmanlı yerleşim, gruplar (H3, 7 Aralık)

- **Bağlam:** Packet Tracer benzeri düzenleme ekranı (kapsam). Fırat'ta 733 cihaz (617'si AP) ve 763 bağlantı var; hepsini aynı anda çizmek hem okunaksız hem yavaş olur.
- **Seçenekler:**
  - Kütüphane (K1): (a) `@xyflow/react` 12; (b) eski `reactflow` 11; (c) Cytoscape.js.
  - Yerleşim (K2): (a) elle; (b) dagre; (c) elkjs.
  - Performans (K7): (a) gruplar kapalı + AP sayaç düğümü; (b) hepsi açık + sanallaştırma; (c) AP'ler gizli.
- **Karar:** K1 (a), K2 (a), K7 (a).
  - Yerleşim: çekirdek üstte, dağıtım ortada, bina grupları altta ızgarada; grup içinde cihazlar kat ve tür sırasıyla.
  - Gruplar varsayılan kapalıdır. Açık grupta AP'ler bağlı olduğu switch'in altında "n AP" düğümünde toplanır, tıklanınca açılır.
  - Hedef: grup açma/kapama < 200 ms (P2'de ölçülür).
- **Gerekçe:** Ağ zaten katmanlı (çekirdek–dağıtım–erişim). Elle yerleşim bu yapıyı doğrudan gösterir, her açılışta aynı resmi verir, saf fonksiyon olduğu için birim test edilir ve jüriye anlatılması kolaydır. dagre iç içe grupları iyi desteklemez; elkjs büyük ve asenkrondur.
- **Bedeli:** Elle yerleşim kablo çakışmalarını en aza indirmez. Grup içi görüntü kötü olursa yalnız grup içi için elkjs denenir.
- **Uygulama (P2, 7 Aralık):**
  - `@xyflow/react` 12. Yerleşim saf fonksiyon: `alan/yerlesim.js: mantiksalGorunum(binalar, cihazlar, baglantilar, {acikGruplar, acikAp, spof, asim})` → `{nodes, edges, ozet, temsil}`; ekran (`ekranlar/Mantiksal/`) yalnız çizer.
  - Satırlar: çekirdek (ortada), dağıtım (kendi bölgesinin sütununun üstünde), bina grupları. Her bölge bir sütun; sütunlar ortalama boylama göre batıdan doğuya (haritayla aynı yön). Çekirdek ve dağıtım switch'leri bina grubuna girmez, kendi satırında durur; sunucu switch'leri veri merkezi grubundadır.
  - Kapalı grup tek düğüm: bina içi hatlar gizli, dışarı giden hatlar aynı tür, yön ve hızdakilerle birleşir ("×2"). Cihazı olmayan bina boş grup olarak görünür (P5'te haritadan eklenen bina için).
  - Açık grupta switch'ler **kod sırasıyla** (kat sırası denendi: Fırat'ta katlar halkada sıralı değil, halkanın hemen her hattı dolanıyordu). Halkayı kapatan hat soldan basamaklı çizilir.
  - AP'ler switch'in yanında "n AP" sayacında, tıklayınca tek tek.
  - Kablo dili `kabloStili()`: anlamı alan katmanı verir (cins, kalınlık, kesikli, SPOF), rengi tasarım katmanı (`tasarim/renkler.js: KABLO_RENK`). Çok modlu için `#C084FC`: tasarımdaki taslak morundan (`#A78BFA`) ayrılsın diye.
  - Seçim adreste ve üç görünümde ortak: Mantıksal'da cihaz ya da kablo seçiliyse Harita ve 3B onun binasını gösterir (`alan/secim.js`). Adresteki cihaz kapalı bir gruptaysa grup (ve AP sayacı) kendiliğinden açılır ve kamera oraya gider; P6'daki "Göster" bunu kullanır.
  - **Ölçüm** (Playwright, Chromium, 1440 × 900, `e2e/mantiksal.spec.js`; tıklamadan düğümün DOM'a girmesine kadar):

    | İşlem | Süre |
    |---|---|
    | Açılış (sayfa → ilk düğüm) | 309–565 ms |
    | Bina açma (MUH: 10 switch, 64 AP) | 22 ms |
    | AP sayacı açma | 22 ms |
    | Hepsini aç (733 cihaz, 763 bağlantı) | 116–126 ms |
    | Hepsini kapat | 162–174 ms |
    | Yerleşim hesabı, hepsi açık (Vitest) | < 200 ms (test sınırı) |

    K7 hedefi (aç/kapa < 200 ms) tutuyor. Hepsi açıkken ekrana sığdırılınca 753 düğüm birden çiziliyor; `onlyRenderVisibleElements` yakınlaştırınca devreye girer.
  - Bulunan hata (test sırasında): seçili cihazın grubu kapatılınca "seçili cihazın grubunu aç" etkisi grubu hemen yeniden açıyordu (adres güncellemesi bir adım geç geliyor). Etki artık yalnız seçim değişince çalışır.

## ADR-028 · Bağlanabilir aday ucu (H3, 7 Aralık)

- **Bağlam:** Kablo çekerken bağlanamayacak cihazlar soluk görünmeli (`arayuz_tasarimi.md` 3). İzin verilen bağlantı türleri `alan/baglanti_turu.py`'de (H2-K4), boş port bilgisi `alan/port_dolulugu.py`'de.
- **Seçenekler (K8):** (a) kural frontend'e kopyalanır; (b) backend ucu `GET .../baglantilar/adaylar?kaynak=X`; (c) soluklaştırma yok, yalnız 422.
- **Karar:** (b). Yanıt, kaynağa bağlanabilecek (tür izinli ve boş portu olan) cihazların listesidir. Hiçbir şey yazmaz.
- **Gerekçe:** Kural tek yerde kalır; frontend ile backend farklı karar veremez. (c) kullanıcıyı hata yaparak öğrenmeye zorlar.
- **Bedeli:** Sürükleme başına bir istek (önbellekli). Uygulama P3'te.
- **Uygulama (P3a, 8 Aralık; backend):**
  - Saf fonksiyon `alan/baglanti_adaylari.py: baglanti_adaylari(ag, kaynak)` → `AdayListesi(kaynak, kaynak_dolu, adaylar, elenen)`; servis `TopolojiServisi.baglanti_adaylari` (cihaz yoksa 404); uç `GET /api/kampusler/{kod}/baglantilar/adaylar?kaynak=X` (yazmaz; CSV deposunda da çalışır).
  - POST `/baglantilar`'ın **aynı** kurallarını sırayla uygular; kararda yazan iki ölçüte (tür, boş port) iki ölçüt daha eklendi, çünkü POST bunları da reddediyor:

    | Elenme nedeni | Kural | POST'ta |
    |---|---|---|
    | `tanimsiz-tur` | tür tablosu; bakır/halka bina dışına çıkamaz (H2-K4) | 422 |
    | `ayni-kablo` | iki cihaz arasında aynı türde kablo var (T5, H2-K5) | 409 |
    | `port-dolu` | hedefin boş portu yok (H2-K6) | 409 |
    | `ust-hat-siniri` | üst hat grubunda birincil ve yedek zaten var (ADR-023) | 409 |

    Kaynağın kendi portu doluysa `kaynak_dolu: true` ve aday yok (ör. Fırat'ta her AP: tek portu dolu).
    **Ek (8 Aralık, elle deneme adım 3):** yanıtta `kaynak_port: {kullanilan, kapasite, bos}` da var (modeli bilinmeyen cihazda null). Neden? Dolu AP soluk görünüp kablo çekilemiyordu ama kullanıcı nedenini görmüyordu (bildirim, sürükleme cevaptan önce bitince atılıyordu). Ekran artık uca gelince ve sürüklerken üstte "MUH-AP001: Boş port yok (1/1 dolu)" şeridini, soluk hedefin üzerinde `elenen` nedenini gösterir; metni `alan/yazma.js: kaynakDoluMetni, elenmeMetni` yalnız bu yanıttan üretir, port kuralını yeniden hesaplamaz.
  - Her adayda eklenirse alacağı tür, hız ve (üst hatta) rol: `yedek` = grupta eksik olan rol (POST'taki `eksik_rol` ile aynı).
  - Elenenler nedene göre kod listesi olarak döner: arayüz soluk cihazın üzerinde "neden bağlanamaz" gösterebilir.
  - Modeli bilinmeyen cihazda (CSV deposu) port denetlenmez; POST'ta da denetlenmez, tutarlı.
  - **Kanıt** (`tests/firat/test_firat_adaylar.py`, Fırat'ın test veritabanı kopyası): 5 kaynakta (MUH-DS01, MUH-AS01, TIP-AS02, BIDB-SS01, BIDB-CS01) adaylardan örnekler gerçekten eklenir (tür, hız, rol adaydakiyle aynı) ve geri silinir; her elenme nedeninden bir cihaz eklenmeye çalışılır ve beklenen hatayla (422/409) reddedilir. Her neden ayrıca küçük örnek ağda (`tests/alan/test_baglanti_adaylari.py`).
  - Bedeli: her istekte bütün cihazlar taranır (Fırat'ta 733; tek geçiş, önbellekteki modelden). Arayüz kısmı P3b'de.
- **Uygulama (P3b, 8 Aralık; arayüz):**
  - Kablo çekme başlayınca (`onConnectStart`) adaylar ucu bir kez çağrılır; adayı olmayan düğümler soluk (`soluk`), doğrudan bırakılabilecek cihazlar yeşil çerçeveli (`aday`); `isValidConnection` yalnız adaylara izin verir; bırakınca `POST /baglantilar` (yalnız iki uç). Kaynağın portu doluysa bildirim.
  - Ekran kural hesaplamaz: "bağlanır mı" adaylar ucunun, "ne oldu" yazma yanıtının cevabıdır. Kablo rolü düğmesi (birincil ↔ yedek) her kabloda görünür; üst hat değilse backend'in 422 mesajı bildirimde çıkar (kural kopyası yerine).
  - Bütün yazmalar tek yoldan (`durum/yazma.js: useYazma`): başarıda kampüsün bütün sorguları geçersiz kılınır (backend'deki önbellek temizliğinin karşılığı; sayaçlar da yenilenir) + bildirim (`ozet` farkı "SPOF 25 → 26", yeni uyarılar); 409 + liste → onay penceresi → `?zincir=true`; 422 alan hataları formda; 503/405 → sağlık yeniden sorulur.
  - Kanıt: `e2e/yazma.spec.js` (Playwright, yalnız `firat-deneme`, K10): paletten sürükle-bırak → form backend önerisiyle dolu → kaydet; kablo çekerken soluk/aday; MUH-AS10'a kablo; silmede onay penceresi "1 bağlantı" → hepsini sil; sonunda `firat-deneme` başlangıç sayılarına döner, `firat`'ın sürümü değişmez. Docker kapalıysa test atlanır.

## ADR-029 · Bina taşımada şekil kaydırma; şekilsiz bina kutusu (H3, 7 Aralık)

- **Bağlam (kod okundu, 7 Aralık):**
  - `bina.sekil` (mutlak boylam/enlem poligonları) yalnız içe aktarmada yazılıyor; bina PATCH konumu değiştirince şekil yerinde kalıyor. 3B'de OSM binası şeklin kendi ağırlık merkezine oturduğu için taşınan OSM binası eski yerinde görünürdü.
  - Şekli olmayan (API'den eklenen) bina 3B'de hiç çizilmiyor.
  - Fırat'ta 3 bina OpenStreetMap, 17 bina temsilî şekilli.
- **Seçenekler:** (a) şekil aynı işlemde Δenlem/Δboylam kadar kaydırılır; (b) taşınan binanın şekli silinir, kutuya düşer; (c) dokunulmaz.
- **Karar:** (a). Kaydırma saf bir alan fonksiyonudur ve depo aynı işlemde uygular; taşımada kablo türünün yenilenmesiyle aynı yol izlenir (ADR-022/023). Şekli olmayan bina 3B'de kat × 3,5 m yükseklikte basit kutu olarak çizilir. 3,5 m, mevcut veriyle aynı orandır (BIDB 3 kat = 10,5 m). Taşınan OSM binasında `kaynak` korunur, atıf ("© OpenStreetMap katkıcıları") görünür kalır.
- **Gerekçe:** Harita, Mantıksal ve 3B aynı veriyi gösterir; taşıma üçünde de görünmeli. (b) gerçek şekli kaybettirirdi.
- **Bedeli:** Kaydırma döndürmez, yalnız öteler (bina yönü aynı kalır). Uygulama P5'te; şekilsiz kutu 3B eklemeleri kırpılsa da yapılır.
- **Uygulama (P5a, 8 Aralık):** `alan/bina_sekli.py: sekli_kaydir` (saf; `geometry.coordinates` ile 3B `parcalar[*].d_poligon` ve `delik` halkalarını öteler, girdiyi değiştirmez, şekilsiz binada `None`). `SqlDeposu._uygula_bir` bina güncellemesinde konum değiştiyse aynı işlemde uygular. Taşıma sonrası K9 uzunluğu kablo türünün azami uzunluğunu aşarsa yeni kural gerekmez: mevcut `KabloMesafeSiniri` **UYARI** verir, kayıt yapılır (ADR-022). Testler: `tests/alan/test_bina_sekli.py` (köşe sayısı ve alan aynı, Fırat'ın 20 şekli), `tests/firat/test_firat_bina_yazma.py` (OSM binası TEK kayar ve geri döner; şekilsiz bina; ~11 km taşımada `kablo-mesafe`), `tests/firat/test_firat_korunan.py` (taşıma 403, şekil yerinde).
- **Uygulama (P5b, 8 Aralık):** şekilsiz bina 3B'de `frontend/src/alan/bina_kutusu.js: kutuSekli` ile 24 m kare tabanlı (tasarım varsayımı), kat × 3,5 m kutu; düz çatı, kaynak "şekilsiz (kutu)". Harita'da mor kesikli halka + lejant. Harita'da taşırken yalnız nokta sürüklenir (Tuğba, 8 Aralık); Kaydet'e kadar veri değişmez.

## ADR-030 · Cihaz durumu (canlı durum) ve analize etkisi (H3, 7 Aralık)

- **Bağlam:** Tasarımda seçili cihaz panelinde "Çalışıyor / Çalışmıyor" düğmesi var (`arayuz_tasarimi.md` 4.1). Bugün `status` (yanıtta `durum`) yalnız saklanıyor: analiz onu hiç okumuyor, cihaz PATCH'i de onu kabul etmiyor.
- **Seçenekler (K9):** (a) yalnız saklanır ve gösterilir; (b) `down` cihaz analizde arızalı sayılır.
- **Karar:** (b).
  - Temel durum `Ctx.impact(drop_nodes = durumu down olanlar)` ile hesaplanır. `cevrimdisi_bina`, SPOF ve sağlık sayaçları gerçek durumu yansıtır.
  - Arıza simülasyonu bunun üstüne eklenir ve veriyi değiştirmez.
  - PATCH gövdesine `durum` (`up` / `down`) eklenir.
  - Olay günlüğüne yazılması H4'tedir (`arayuz_tasarimi.md` 4.7).
- **Gerekçe:** Çalışmayan bir cihazın sayaçları değiştirmemesi dijital ikizin amacına aykırı olurdu. Fırat'ta bütün cihazlar `up` olduğu için golden master değişmez.
- **Bedeli:** Analiz bir girdi daha alır; testlere "down cihazlı" senaryolar eklenir. Otomatik telemetri gelecek çalışmadır. Uygulama P9'da.

## ADR-031 · Korunan kampüs: örnek kampüse yazma 403 (H3 P3c, 8 Aralık)

- **Bağlam:** 8 Aralık'taki elle denemede `/firat/` adresinde yanlışlıkla L0577 silindi (`firat` sürüm 2 oldu; `ice --yeniden` ile geri alındı). Arayüz SQL deposundaki her kampüse yazabiliyordu; "asıl firat'a yazma, firat-deneme'yi kullan" kuralı yalnız alışkanlıkla korunuyordu. Fırat örnek kampüsü doğrulayıcının (22/22), mutasyon testinin (13/13) ve golden master'ın dayandığı veridir.
- **Seçenekler:**
  - (a) Yalnız ekranda düğmeleri kapatmak.
  - (b) API katmanında (router'larda ya da bir ara katmanda) kampüs koduna bakıp reddetmek.
  - (c) Depo katmanında (`SqlDeposu.uygula`) reddetmek.
  - (d) Servis katmanında: yazma boru hattının başında alan kuralı (`alan/kampus_korumasi.py: KampusKorumasi.denetle`).
- **Karar:** (d) ve ekranda (a) yalnız kolaylık olarak.
  - Ayar: `KORUNAN_KAMPUSLER` (virgüllü, varsayılan `firat`) ve `DENEME_KAMPUSU` (varsayılan `firat-deneme`), `altyapi/yapilandirma.py`, ortam değişkeniyle değişir.
  - `TopolojiServisi._isle` her bina/cihaz/bağlantı yazmasından ve `degisiklikleri_isle`'den (H4 taslak onayı da buradan geçecek) önce denetler; korunan kampüste `KorunanKampus` (alan hatası) fırlatılır, `main.py: HATA_KODLARI` onu **403**'e çevirir: "Bu örnek kampüs salt okunur; denemeler için firat-deneme kullanın." Önbellekten okumadan önce denetlendiği için istek veritabanına gitmez.
  - Okuma uçları (aday, öneri, senaryo dahil), katalog ve yeni kampüs ekleme etkilenmez.
  - `GET /api/kampusler` her kampüste `salt_okunur` ve korunanda `deneme_kampusu` (o kampüs varsa) döner. Ekran yazma düğmelerini (palet, kablo uçları, Düzenle/Sil) buna göre kapatır ve "Salt okunur örnek kampüs · denemeler için firat-deneme" şeridini geçiş bağlantısıyla gösterir; arayüz kodunda kampüs adı yazılı değildir.
- **Gerekçe:**
  - Neden servis? Bütün yazmalar zaten tek boru hattından geçer (ADR-017); denetim tek yerde ve API'den, komut satırından ya da H4 taslak onayından gelen her yazmayı kapsar. API'ye konsaydı iş kuralı router'a girerdi (ADR-003'e aykırı) ve yeni bir uç unutulabilirdi.
  - Neden depo değil? İçe aktarma (`ice --yeniden`) depoya doğrudan yazar; örnek kampüsü bilerek yenilemenin yolu odur ve çalışmaya devam etmelidir. Depo ayrıca "kimin yazdığını" değil "nasıl saklanacağını" bilir.
  - Neden 403? İstek geçerli ve anlaşıldı, ama bu kampüse yazma izni yok. 405 (salt okunur depo: CSV) depo türünü, 403 kampüse özel yasağı anlatır; ikisi ayrı çözümlere işaret eder (`.env` değiştir / deneme kampüsünü kullan). Kullanıcı girişi olmadığı için 401 uygun değildir.
  - Neden ekran da kapatıyor? Kullanıcı düğmeye basıp 403 almasın, baştan salt okunur olduğunu görsün; son söz yine backend'dedir.
- **Bedeli:** Bir ayar ve bir alan hatası daha. Testlerin kendi Fırat kopyası (test veritabanı) bundan etkilenmesin diye `conftest.api_istemcisi` korumayı varsayılan olarak boş verir; korumanın kendisini sınayan test (`tests/firat/test_firat_korunan.py`) açıkça verir. Playwright'ın SQL sunucusu `KORUNAN_KAMPUSLER=firat` ile açılır. Korunan kampüste arayüzden deneme yapılamaz; denemeler `firat-deneme`'dedir.

## ADR-032 · Arıza simülasyonunda cihaz ve yedek hat ayrıntısı backend'den (H3 P4, 8 Aralık)

- **Bağlam:** P4'te Mantıksal ekran arızada kopan cihazları kırmızı, yedeğe geçen binaları ve devreye giren yedek hatları vurgulu gösterecek. `POST /senaryo` yalnız bina düzeyinde sonuç veriyordu (`bina_durumu`: ayakta / kısmi / çevrimdışı ve sayılar). Ekranda etki hesabı yapılmaması kuralı var (ADR-028'deki gerekçe: kural iki yerde olmasın).
- **Seçenekler:** (a) yalnız bina düzeyi (cihaz ve yedek hat vurgusu yok); (b) ekranda grafik üzerinde ulaşılabilirlik hesabı; (c) `/senaryo` yanıtına ek alanlar, hesap backend'de.
- **Karar:** (c). Yanıta üç alan eklenir; eski alanlar ve değerleri aynen kalır:
  - `kopan_cihazlar`: arızalı sayılmayan ama hiçbir çekirdeğe ulaşamayan cihazlar (`Ctx.impact`'in "kayıp" ölçütü).
  - `yedege_gecen_binalar`: yedek bina hattı ayakta ve o hat çıkarılınca binanın en az bir uç cihazı çekirdeğe ulaşamıyor (trafiği şu an yedek hat taşıyor).
  - `devreye_giren_yedekler`: bu binaların yedek hatları.
  - Hesap yeni saf modülde: `alan/yedek_gecisi.py`. `alan/graf.py` (doğrulayıcıdan aynen taşınan kod) ve `Ctx.impact` değişmez; aynı `graph()` ve aynı ulaşılabilirlik tanımı kullanılır.
  - Ekran (`frontend/src/alan/simulasyon.js`) yalnız eşleme yapar: `binaDurumu` ayakta + `yedege_gecen_binalar` → "yedekte"; `simulasyonGorunumu` düğüm/kenar sınıfları; `simKenarStili` durum renkleri.
- **Gerekçe:** Hesap tek yerde kalır ve test edilir (örnek ağda D1 arızası → X yedekte, Y'nin cihazları kopuk). Golden master, 22/22 ve 13/13 değişmez. Fırat örneği: MUH-DS01 arızası → 5 bina çevrimdışı (AKM, ECZ, ILH, MIM, MUZ), MUH yedekte (L0048), 116 cihaz erişilemez.
- **Bedeli:** Yedek hattı olan her bina için bir ulaşılabilirlik hesabı daha (Fırat'ta 8 bina; istek başına milisaniyeler). "Yedekte" tanımı bina hattına (BUILDING_UPLINK, BACKUP) dayanır; dağıtım–çekirdek arasındaki çift hatlar "yedeğe geçti" olarak gösterilmez (ikisi de birincil sayılır).

## ADR-033 · Katalogda yalnız ekleme; yeni model kampüse özel (H3 P7a, 8 Aralık)

- **Bağlam:** Danışmanın ilk isteği "parçaları kendimiz ekleyebilelim" (cihaz kataloğu koda dokunmadan genişlesin). Katalog tabloları ikili yapıdadır (H2-K13): `kampus_id` boş kayıt **genel** (bütün kampüsler; bugünkü 5 model tohumdur), dolu kayıt **o kampüse özel**. Cihazlar modele `katalog_id` ile bağlıdır; Fırat'ın 733 cihazının hepsi genel modellerdedir.
- **Seçenekler:**
  - (a) Ekleme + düzenleme + silme, yeni model genel.
  - (b) Yalnız ekleme, yeni model genel.
  - (c) Yalnız ekleme, yeni model adresteki kampüse özel.
- **Karar:** (c).
  - `POST /api/kampusler/{kod}/katalog/cihazlar` bu kampüse özel model ekler; genel tohum ve başka kampüsler değişmez. Kampüs sürümü artmaz (katalog topoloji değildir; SPOF/20:1 özeti değişmez).
  - Kurallar alan katmanında, topoloji kurallarıyla aynı sözleşmede (Strategy; `alan/katalog.py: KATALOG_KURALLARI`): model adı boş (422), tür listede değil (422), port sayısı (switch ≥ 1, AP ≥ 0, toplam ≥ 1; 422), hız pozitif ve uplink varsa uplink hızı (422), fiyat verilmeli ve ≥ 0 (422), aynı ad genel ya da kampüse özel katalogda varsa (büyük/küçük harf, boşluk ve Türkçe i farkı sayılmaz; 409). Her bulguda Türkçe kural adı, ipucu ve form alanı (`Bulgu.alan`) var.
  - Fiyat kaynağı istemciden alınmaz: her zaman "Kasım 2026 tasarım varsayımı".
  - Korunan kampüse ekleme 403 (ADR-031; koruma aynı servis yolunda). CSV deposunda 405.
  - `GET .../katalog/cihazlar` her modelde `genel` ve `kullanim` (bu kampüsteki cihaz sayısı; model kaydı olmayan cihaz türünün varsayılanından sayılır, CSV = SQL) döner.
- **Gerekçe:**
  - Neden düzenleme/silme yok? Genel bir modeli değiştirmek ya da silmek onu kullanan bütün kampüsleri, korunan örnek kampüs dahil, dolaylı olarak değiştirirdi (Fırat'ta 733 cihaz genel modellerde; port kapasitesi değişirse port uyarıları da değişir). Ekleme hiçbir mevcut cihazı etkilemez.
  - Neden kampüse özel? Adres zaten kampüsün altında (H2-K13). Genel ekleme silinemeyeceği için `firat-deneme`'deki her deneme ve her uçtan uca test korunan `firat`'ın kataloğuna geri alınamaz kayıt bırakırdı. Kampüse özel ekleme korumayı da sade tutar: korunan kampüse yazma 403, istisna yok.
  - Neden ayrı kural listesi? Katalog kuralları yalnız katalog yazmasında çalışmalı; topoloji yazmalarını ve `/uyarilar`'ı etkilememeli (Fırat'ın 16 kuralı ve uyarıları aynı kalır).
- **Bedeli:** Bir kampüste eklenen model başka kampüste görünmez; ortak bir modele ihtiyaç olursa her kampüste ayrı eklenir. Yanlış eklenen model API'den geri alınamaz (deneme kampüsünde birikir). Bulgu bir alan daha taşır (`alan`; topoloji kurallarında boş).
- **Gelecek çalışma:** Model düzenleme ve silme (kullanılmayan, kampüse özel modelle sınırlı olabilir), genel modele terfi, modelin kampüse kopyalanması.

## ADR-034 · Kampüsü OpenStreetMap'ten içe aktarma (Yol B, 13 Aralık)

- **Bağlam:** Danışman, Fırat haritasında bina konumlarının ve şekillerinin yanlış, bağlantıların mantıksız olduğunu söyledi. 20 binanın yalnız 3'ü (EGT, TEK, KUT) OSM şekliydi; 17'si tür şablonundan üretilmiş temsilî şekildi ve noktaların 16'sı Google Haritalar'dan elle alınmıştı (Google verisi kullanılmamalı). 12 Aralık incelemesinde eski OSM önbelleği kampüsün tamamını kapsamıyordu (dikdörtgen kutu; sınır way 438269427 kuzeyde ve batıda dışarı taşıyor). Overpass'tan çekilen güncel veride sınır içinde 55 bina çizimi var, 2'sinin adı dolu, hiçbirinde kat etiketi yok. Ayrıca 2B Harita binaları yalnız nokta olarak gösteriyordu.
- **Seçenekler:**
  - (a) Fırat'ın 20 binasını OSM çizimleriyle elle eşleştirip `data/`'yı düzeltmek (Yol A; 12 Aralık eşleştirme haritası). Eşleşmeyen binalar yine temsilî kalır.
  - (b) OSM'den çizimleri CSV'ye yazıp mevcut `ice` komutuyla aktarmak. `ice` tam bir veri merkezi binası ve cihazlarla tutarlılık ister; ağı olmayan kampüste çalışmaz.
  - (c) API'den tek tek bina eklemek: 55 ayrı yazma ve 55 sürüm; yarıda kalırsa yarım kampüs; şekil API'den yazılamıyor.
  - (d) Ayrı, tekrar kullanılabilir bir OSM içe aktarma servisi; tek işlem; yeni kampüs (`firat-osm`); asıl `firat` değişmez.
- **Karar:** (d).
  - Katmanlar: `alan/osm_kampus.py` (saf: Overpass sorgu metni, yanıt → sınır + bina kayıtları + şekiller; tür eşleme, kat varsayımı, alan merkezi, kod sırası), `altyapi/overpass_istemcisi.py` (HTTP, üstel bekleme, yedek sunucu), `servisler/osm_aktarim_servisi.py` (al → dönüştür → doğrula → tek işlemde yaz; komut satırı). Başka bir üniversite yalnız `--osm-sinir way/…` ya da `relation/…` değiştirerek kullanır; `--dosya` kayıtlı yanıtla ağa çıkmadan, tekrarlanabilir çalışır.
  - Her `building=*` çizimi bir bina: şekil OSM'den; konum şeklin alan merkezi; kod B01…; ad OSM adı ya da "Bina <numara>"; tür yalnız binanın kendi etiketinden (yoksa yeni tür **Belirsiz**); kat `building:levels` ya da 2 (tasarım varsayımı); kullanıcı 0; kritik değil; veri merkezi yok. Cihaz ve kablo eklenmez. Kaynağa dair değişmeyen bilgiler (`osm` kimliği, içe aktarmadaki etiketler, kat etiketi vardı mı) bina kaydının `ek` alanında.
  - Kampüs sınırı `kampus.sinir` (GeoJSON) ve `kampus.sinir_kaynagi` sütunlarında (göç **0005**); `GET /api/kampusler/{kod}/sinir` (yoksa 404). Harita'da yeşil çizgi.
  - 2B Harita bina şekillerini çizer (Fırat dahil): şekli olan bina tek çokgen (tıklanınca seçilir; seçim ve simülasyon renkleri aynı kuralla), şekilsiz bina eskisi gibi nokta + mor kesikli halka. Şekillerden biri OSM'den geliyorsa (ya da sınır varsa) OSM zemini kapalıyken de "© OpenStreetMap katkıcıları" atfı görünür.
  - Kat düzenlenince şeklin 3B yüksekliği aynı işlemde aynı oranda değişir (`alan/bina_sekli.py: sekli_yukselt`); önceden yükseklik eski katta kalıyordu.
  - Araç `firat` kodunu reddeder: OSM kampüsünün Fırat'ın yerine geçmesi ayrı, onaylı bir adımdır.
- **Gerekçe:**
  - Danışmanın itirazı şekil ve konumdu; (a) 17 binayı yine temsilî bırakırdı. OSM, kamuya açık ve lisansı (ODbL) atıfla kullanıma izin veren tek kaynak; Google verisi kullanılamaz.
  - Tek işlem: hata olursa hiçbir şey yazılmaz (aktarim_servisi ile aynı ilke). Yeni kampüs: asıl örnek kampüs, testleri ve golden master bozulmadan yan yana karşılaştırılabilir.
  - Tür ve kat için uydurma yerine açık işaret: "Belirsiz", varsayılan kat ve kullanıcı 0 belgede "tasarım varsayımı" olarak yazılı (`docs/kaynaklar.md` bölüm 5).
  - Kod sırası (kuzeyden güneye 100 m şerit, şerit içinde batıdan doğuya) aynı OSM verisinden her zaman aynı kodları verir; yeniden içe aktarmada kodlar kaymaz.
- **Bedeli:**
  - OSM'deki eksik bina eksik kalır (Fırat batı yerleşkesinde bazı fakültelerin çizimi yok gibi görünüyor); OSM'deki yanlış çizim aynen gelir. Adsız binaların adını, türünü, katını ve kullanıcı sayısını ağ yöneticisi Harita'da Düzenle ile girer.
  - Ağ kurulmamış her bina K2 ve K5 uyarısı alır (her katta en az bir AP ve switch; Fırat OSM'de 55 × 2 = 110 uyarı). Bu bir hata değil, "ağ eksik" bilgisidir.
  - U/L biçimli binada alan merkezi binanın dışına düşebilir (hat uçları ve 3B etiketi orada).
  - Birden çok way'den oluşan çok parçalı (relation) halkalar birleştirilmez, atlanır ve sayısı raporlanır (Fırat'ta bina ilişkisi yok).
  - Dışa aktarma (`disa`) sınırı dosyaya yazmaz (CSV deposu `kampus_siniri.geojson`'u okuyabilir; yazan yok). `firat-osm` Fırat'ın yerine geçerken eklenecek.
  - Kampüs uzaktan görünürken küçük binalar küçük çokgenlerdir; tıklamak için yakınlaşmak gerekebilir.
- **Sonraki adım (onay sonrası, şimdi değil):** `firat-osm`'ye ağ kurulup doğrulandıktan ve danışman onayından sonra, asıl `firat` örnek kampüsünün yerine geçer; `data/`, doğrulayıcının Fırat'a özgü beklenen değerleri, golden master ve testler o zaman güncellenir.

## ADR-035 · Sınır içindeki bütün binalar Overture'dan; ağ yalnız kapsamdaki binalarda (13 Aralık)

- **Bağlam:** ADR-034'le OSM'den gelen `firat-osm` kampüsünde 55 bina vardı; kampüsün büyük kısmı OSM'de çizilmemiş. Tuğba Overture Maps'teki Fırat binalarını kendisi kontrol etti ve doğru buldu. Overture 2026-11-18.0, Fırat sınırı (OSM way 438269427) içinde **327 bina** veriyor: OSM'nin 55 çiziminin hepsi + onlarla çakışmayan 272 Microsoft ML Buildings çizimi (hepsi ODbL-1.0). Hiçbirinde kat bilgisi yok; 124'ü 100 m² altında; kendi adı yalnız 2 binada var. Adlar Overture yerlerinden (places) gelebilir: 12 binanın içine güvenilir, binaya özgü bir yer düşüyor. Sorun: ağ yalnız bazı binalara kurulacak; 327 binanın her biri K2/K5 uyarısı alırsa gerçek sorunlar uyarıların arasında kaybolur.
- **Seçenekler:**
  - **A. Tam entegrasyon:** sınır içindeki bütün Overture binaları gerçek bina olarak sisteme girer; bina konumunu bundan sonra Overture belirler. Her binada açık bir `ag_kapsaminda` alanı; ağ yalnız kapsamdaki binalarda kurulur, kapsam dışı binalar analiz uyarılarına girmez.
  - **B. Hafif yol:** Overture veritabanına alınmaz; yalnız eşleşen 20 binanın koordinatı/şekli güncellenir; diğer binalar statik bir "bağlam" katmanı olarak çizilir (göç yok, bağımlılık yok). Bağlam binaları seçilemez, düzenlenemez, sonradan ağa alınamaz.
  - **C. Eşikli alma:** yalnız adı ve türü belli (ya da 100 m² üstü) binalar alınır; geri kalanı haritada yok. Az bina, az uyarı; ama kampüs yine eksik görünür ve eşik keyfî kalır.
- **Karar:** A (13 Aralık, Tuğba). Önce `firat-osm` Overture'dan yeniden kurulur (ağı yok, bütün binalar `ag_kapsaminda=false`); asıl `firat` şimdilik değişmez. Sonraki adım: eşleşme tablosu (`eslesme_onay.csv`, depo dışında) onaylanınca asıl `firat` da sınırdaki bütün Overture binalarıyla kurulur, mevcut ağ (20 bina) eşleşen binalara taşınır ve yalnız onlar kapsamda olur.
  - Katmanlar (ADR-034 ile aynı ayrım): `alan/overture_kampus.py` (saf: bina/yer GeoJSON + sınır → kayıtlar; ad önceliği, tür, kat, eşik), `alan/harita_kaynakli_kampus.py` (OSM ile ORTAK: alan merkezi, kod sırası, şekil kaydı, `ag_kapsaminda=false`; "önce taşı, sonra değiştir" ile OSM'den çıkarıldı, 55 OSM kaydı taşımadan sonra bayt bayt aynı), `altyapi/overture_istemcisi.py` (isteğe bağlı `overturemaps` paketiyle indirme; `backend/requirements-overture.txt`), `servisler/osm_aktarim_servisi.py --kaynak overture` (tek işlem; `--dosya` kayıtlı klasörden ağa çıkmadan; `--en-kucuk-alan`, varsayılan 0 = hepsi).
  - Ad önceliği: binanın kendi adı → içine düşen, binaya özgü kategorili ve güveni ≥ 0,7 olan yerin adı → "Bina N". Adın nereden geldiği `bina.ad_kaynagi` sütununda ("OpenStreetMap", "Meta (Overture yerleri)", "varsayılan", elle değişince "elle"); panelde şekil kaynağıyla birlikte görünür.
  - Ağ kapsamı: `bina.ag_kapsaminda` sütunu (göç **0006**, varsayılan true: bugünkü kampüsler aynen davranır; satırda alan yoksa kapsamda). Kapsam dışı bina SPOF, yedeksiz bina, K2, K5, K7, 20:1, özet sayaçları ve kapasite tablosuna girmez (`alan/ag_kapsami.py`; `Ctx.impact` ve doğrulayıcı değişmedi: süzgeç AgModeli'nde ve kurallarda). Yeni kural **KapsamDisiBinadaCihaz** (GECERSIZ, 422): kapsam dışı binaya cihaz eklenemez, cihazlı bina kapsam dışına alınamaz (kural sayısı 16 → 17).
  - Arayüz: kapsam dışı bina 2B'de ve 3B'de gri ve sade (3B'de durum halkası ve giriş saçağı yok, düz çatı; 2B'de kod etiketi yalnız üzerine gelince); Mantıksal'da grup olarak çizilmez. Overture şekilleri (Microsoft dahil) gerçek ölçekte (`properties.gercek`). Atıf 2B'de ve 3B lejantında sürüm ve veri setleriyle. Bina formunda "Ağ kapsamında" kutusu.
- **Gerekçe:**
  - Danışmanın itirazı konum ve şekildi; B ve C kampüsü yine eksik ya da "yarı gerçek" bırakırdı. A'da her bina seçilebilir, düzenlenebilir ve ağ büyüdükçe kapsama alınabilir.
  - Kapsamı açık bir alanla tutmak (cihazı olup olmamasından türetmek yerine): yeni ağ kurulacak boş bir bina da bilerek kapsama alınabilir ve o zaman "ağ eksik" uyarısı (K2/K5) almalıdır. Türetilse bu ayrım kaybolurdu.
  - `ad_kaynagi` için sütun (bina.ek değil): `ek` yalnız CSV'den gelip tabloda karşılığı olmayan sütunlar içindir (0005 ilkesi); ad kaynağı `konum_kaynagi` ve `sekil_kaynagi` gibi kalıcı ve gösterilen bir alandır.
  - Testlerde yalnız uydurma örnek (`tests/alan/overture_ornek.py`): gerçek Fırat verisi test klasörüne girmez (ODbL; veri sürümle değişir, test sabit kalmalı).
- **Bedeli:**
  - Süre: H3 takviminden yaklaşık bir gün; eşleşme, asıl `firat`'ın yeniden kurulması ve kabloların yeniden oturtulması ayrı adımlardır.
  - Adsız ve katsız binalar: Fırat'ta 313 bina "Bina N", 307'si "Belirsiz" türde; hepsinde kat 2 (tasarım varsayımı). Ağ yöneticisi kapsama aldığı binayı Düzenle ile tamamlar.
  - Kod kayması: kodlar (B001…) konuma göre sıralanır; Overture sürümü değişince (bina eklenir/silinir) yeniden içe aktarmada kodlar kayabilir. Overture kimliği her binanın `ek.overture.id` alanında saklanır; sürüm geçişi gerekirse kimlikle eşlenir (şimdi yapılmadı, YAGNI).
  - "Mühendislik Fakültesi Havuzu" gibi bir ad, ad kuralı yüzünden "Fakülte" türü alabilir; tür Düzenle ile düzeltilir.
  - 3B'de ~330 bina: kapsam dışı binalar sadeleştirildi; performans `firat-osm` yeniden kurulduktan sonra ölçülür.
  - Uyarı sayıları kampüsten kampüse farklı anlam taşır: kapsam dışı bir binanın sorunu hiç görünmez (bilerek).

## ADR-036 · 3B zemini OpenStreetMap'ten, kampus.ek içinde (3B Seviye 2, 14 Aralık)

- **Bağlam:** 3B sahnede zemin tek renkti; danışman görselliğe önem veriyor. Gerçek yollar, yeşil alanlar, orman, spor sahaları, otoparklar ve su kampüsü tanınır kılar. Kural: 3B yalnız görüntüdür; zemin hiçbir ağ hesabına girmez; yalnız açık veri (OSM, ODbL, atıflı).
- **Seçenekler:** (a) `kampus.ek["zemin"]` (JSONB; göç yok); (b) ayrı tablo ya da sütun (yeni göç); (c) arayüzün Overpass'a her açılışta doğrudan sorması (sunucu yükü, çevrimdışı çalışmaz, sürüm sabit değil).
- **Karar:** (a) (Tuğba, 14 Aralık; koşul: boyut 1 MB'ı geçmeyecek). Ölçüm: Fırat sınırı + 200 m kutusu için Overpass yanıtı 416 KB, dönüştürülmüş zemin **207 KB** (688 öğe: 643 yol, 20 yeşil alan, 16 saha, 4 orman, 4 otopark, 1 su; OSM veri tarihi 2026-12-13T21:42:36Z).
  - `alan/osm_zemin.py` (saf): kutu sorgusu, sınıflandırma (etiket → sınıf; yol genişliği yol sınıfından), kutuya kırpma (çizgi: parça bölme; alan: Sutherland–Hodgman), çoklu alan halkalarını birleştirme, 6 ondalığa yuvarlama.
  - `servisler/zemin_aktarim_servisi.py`: VAR OLAN kampüse yazar (binalara, ağa, sürüme dokunmaz), `--dosya` ile ağa çıkmadan, `--kaldir` ile geri alınır; `firat` reddedilir (asıl örnek kampüsün verisi değişmez).
  - `GET /api/kampusler/{kod}/zemin` (yoksa 404); arayüz yalnız 3B açıkken indirir.
  - 3B: her sınıf tek birleşik geometri (yol şeridi miter eklemli), katmanlar derinlik yazmaz ve sırayla çizilir (uzaktan titreşme yok), sınır dışı yarı saydam soluk örtüyle bastırılır, ağaçlar orman ve yeşil alanlara dikilir (en çok 600), lejantta sınıflar ve atıf.
- **Gerekçe:** Zemin bütünüyle okunur ve bütünüyle 3B'ye gider; sorgulanmaz, parça parça güncellenmez. Tablo ya da sütun bir göç ve depo kodu getirirdi, karşılığında bir şey kazandırmazdı (YAGNI). Kayıtlı yanıttan aktarma tekrar üretilebilir; testler uydurma örnekle (`tests/alan/osm_zemin_ornek.py`).
- **Bedeli:**
  - Kampüs satırı ~200 KB büyür; kampüs listesi `ek`'i okumaz ama satır okunduğunda taşınır.
  - Yol genişlikleri ve ağaç yoğunluğu görsel varsayımdır (`docs/kaynaklar.md`); çok dar dönüşte şerit miteri sınırlanır.
  - Kutu kırpması dikdörtgendir; sınır dışındaki öğeler örtüyle soluklaştırılır, silinmez.
  - Çoklu dış halkalı alanlarda delikler atlanır.
  - Elazığ'da OSM'de yeşil alan çizimi az: zemin çoğunlukla yollardan oluşur. OSM güncellendikçe yeniden aktarılabilir.
  - Fırat (asıl) kampüsünde zemin yok: sınırı ve zemini Fırat `firat-osm`'nin yerine geçtiğinde gelir.

## ADR-037 · 3B'de harita standardı gezinme (14 Aralık)

- **Bağlam:** 3B'de sol sürükleme kamerayı döndürüyordu (OrbitControls); tekerlek ekranın ortasına yakınlaşıyordu ve trackpad'in küçük, sık olaylarıyla zıplıyordu; tek tık seçince kamera uçuyordu. Kullanıcı 2B Harita'da (Leaflet) sürükleyince kaydırmaya alışkın: iki ekran farklı davranıyordu.
- **Seçenekler:** (a) OrbitControls'u ayarlamak (sol = döndür kalır); (b) drei `MapControls` + kendi tekerlek işleyicimiz; (c) harita kütüphanesine geçmek (Mapbox/MapLibre + three katmanı): büyük değişiklik, H3 dışında.
- **Karar:** (b).
  - Fare: sol sürükle kaydır (yer düzleminde); sağ ya da Ctrl + sol sürükle döndür/eğ.
  - Tekerlek: imlecin altındaki yer noktasına doğru yakınlaşma. Olay piksele çevrilir (satır/sayfa modu), olay başına sınırlanır, oranlar Mapbox'tan: tekerlek 1/450, pinch (ctrlKey) 1/100. Birikir ve ~150 ms'de karelere yayılır. Kapsayıcıda yakalama evresinde durdurulur ki MapControls'un kendi yakınlaşması üst üste binmesin; dokunmatik pinch MapControls'ta kalır.
  - Sınırlar: eğim dikeyden 0–75°; mesafe 18 m – genel bakışın 1,8 katı; bakış noktası binaların kutusu + 300 m içinde.
  - Tıklama: tek tık seçer (kamera oynamaz); 5 px üstü sürükleme seçim sayılmaz; çift tık seçer ve uçar. Dışarıdan gelen seçim (panel, adres, Harita) yine uçar. Kullanıcı sürüklemeye başlayınca uçuş durur.
  - Hat (Tuğba'nın onayı, 14 Aralık): tek tık hattı **seçer** (adreste `?secili=HAT`, yan panelde bilgisi), koparmaz. Koparma paneldeki "Arıza simüle et" / "Arızaya ekle" / "Kabloyu onar" düğmesiyledir: Mantıksal'daki (P4) davranışla aynı. Çift tık hatta yalnız seçer, uçmaz (olay hatta durur, arkadaki binaya geçmez). Hat seçiliyken bina vurgulanmaz (`alan/secim.js: seciliHat`). Hazır senaryo düğmeleri değişmedi. 2B Harita'da hat tıklaması şimdilik eskisi gibi koparır.
  - Pusula (tıkla: kuzey yukarı), "Görünümü sıfırla", kapatılabilir ilk açılış ipucu (localStorage, try/catch).
  - Saf kurallar `alan/harita_kontrol.js`, çizim tarafı `Sahne3B/HaritaKontrolleri.jsx`.
- **Gerekçe:** Google Haritalar/Earth, Mapbox ve uygulamanın 2B Harita'sı aynı dili konuşuyor; kullanıcı öğrenmeden gezinir. MapControls üç satırla doğru fare düzenini veriyor; eksik olan (imlece yakınlaşma, normalizasyon, sınır) küçük ve sınanabilir saf fonksiyonlar. Kaydırma hızı three'nin hesabıyla zaten bakış mesafesine orantılı (uzakken hızlı, yakınken yavaş).
- **Bedeli:**
  - Döndürme artık sağ tıkta: eski alışkanlık değişir (ilk açılış ipucu bunun için).
  - Tekerlek oranları görsel tercihtir (Mapbox'ın değerlerine yakın).
  - Kapsayıcıda wheel olayını durdurmak, sahne içinde ileride kaydırılabilir bir öğe olursa ona da tekerlek gitmemesi demektir.
  - Hatta tıklayıp koparmak artık iki adım (seç → panel düğmesi); karşılığında yanlışlıkla simülasyon başlamaz. 2B Harita ile 3B arasında hat tıklaması bir süre farklı davranır.
  - Bina boş zemine çift tıklamada yakınlaşma yok (istenmedi).

## ADR-038 · Bina adları: "Adsız yapı" ve onaylı eşleşme (24 Aralık)

- **Bağlam:** Overture'dan kurulan `firat-osm`'de 327 binanın 310'u "Bina N" adını taşıyordu; numara gerçek ad sanılıyordu. Örnek kampüsün 20 ağ binasının (kod, ad, tür, kat, kullanıcı, kritik, veri merkezi) hangi harita binası olduğu bilinmiyordu. Eski noktalar yaklaşık olduğu için yalnız konuma güvenilemez.
- **Seçenekler:** (a) otomatik eşleştirip doğrudan yazmak; (b) depo dışındaki `eslesme_onay.csv`'yi elle doldurmak; (c) program aday önerir, kişi haritada tek tek onaylar.
- **Karar:** (c).
  - **Ad:** açık veride adı olmayan bina "Adsız yapı"dır; haritada ve 3B'de etiketi yoktur, sistem kodu (B012) yalnız panelde küçük yazılır. Etiket kuralı ek 2'de. Var olan kayıtlar göç **0007** ile düzelir (yalnız veri; elle verilen adlar kalır).
  - **Aday** (`alan/bina_eslesme.py`, saf): önce ad uyumu (sözcük kökleri, kısaltma = kod, ad veren tür), sonra eski noktaya şekil mesafesi: en çok 120 m, en az 300 m² (tasarım varsayımı, `docs/kaynaklar.md`). Konumdan öneri adsız binaya yapılır; adlı binaya yalnız eski nokta içindeyse. Bir bina iki kez önerilmez.
  - **Onay ekranı** (firat-osm Harita): Evet (Enter), Hayır (Backspace) → haritada doğru binaya tıkla, "Haritada yok", "Emin değilim", geri alma. Elle ad yazılmaz.
  - **Kayıt:** `GET/POST /api/kampusler/{kod}/eslesme`. Evet: kod, ad, tür, kat, kullanıcı, kritik, veri merkezi, şeklin içindeki ad ve `ad_kaynagi = "onaylı eşleşme"` tek işlemde yazılır. "Eşleşti" ayrıca saklanmaz (o koda sahip bina varsa eşleşmiştir); diğer iki karar `kampus.ek["eslesme"]`'de, eski değerler `bina.ek["eslesme_oncesi"]`'nde.
  - **Kalıcılık** (`data/firat_bina_adlari.csv`): elle verilen ve onaylanan adlar depoda dosyadır; `bina_adlari_servisi disa | uygula`. Bina sistem koduyla değil (kayabilir) Overture kimliğiyle, yoksa OSM kimliğiyle, o da yoksa dosyadaki nokta tek bir şeklin içindeyse tanınır; bulunamayan bildirilir, tahmin edilmez. Uygulama aynı yazma yolundan geçer, tekrar çalıştırmak zararsızdır.
  - Korunan, salt okunur, sınırsız kampüste ve ağ binalarının yarısından azı sınırının içindeyse ekran görünmez; korunana yazma 403.
- **Gerekçe:** Yanlış ad, adsız binadan daha kötüdür: karar insanda kalır, program yalnız aramayı kısaltır. `--yeniden` yerine göç, çünkü yeniden içe aktarma elle verilmiş üç adı ve 3B zeminini silerdi.
- **Bedeli:**
  - Bina kodu yalnız bu akışta ve cihazı olmayan binada değişir; başka yerde kod değişikliği reddedilir.
  - Eşleşme ağ kapsamını, bölgeyi ve konumu değiştirmez: ağın taşınması sonraki iştir.
  - "Haritada yok" ve "emin değilim" notları dosyaya yazılmaz (ad değildirler); kampüs yeniden kurulursa yeniden sorulur.
  - Öneriler kesin değildir; Fırat'ta 20 öneriden 10'u ada, 10'u yalnız konuma dayanır ve eşikler bu veriyle seçildi.
- **Ek 2 (24 Aralık): kodlar ada bakarak atandı, etiket her zaman ad.**
  - **Bağlam:** ağ yöneticisi onay ekranını kullanmadı (0 karar), binalara doğrudan ad verdi.
  - **Karar:** `alan/ad_eslesmesi.py` (saf) ağ binasını yalnız ADLA eşler; konum karara girmez. Sözcük kökleri aynıysa ya da adda kısaltması varsa güven "yüksek"; bir fazla sözcük ya da eş anlamlı varsa "orta"; birden çok aday ya da kısmi benzerlikte atama yapılmaz, sorulur. Düzeyler tasarım varsayımıdır. `servisler/ad_eslesmesi_servisi.py` önce tabloyu gösterir, `--yaz` ile kodları ve ad düzeltmelerini tek işlemde yazar.
  - **Sonuç:** 15 bina kodunu, türünü, katını, kullanıcı sayısını, kritikliğini aldı ve **ağ kapsamına girdi**; ad haritadaki addır (`ad_kaynagi` "elle + ad eşleşmesi"). `firat-osm` 37 yeni uyarı verir (15 K2, 15 K5, 7 K7), çünkü bu binalarda henüz ağ yok.
  - **Açık veride bulunamayan bina:** ECZ, MUZ, SUR (benzer ad yok), SPB (yalnız "Çok Amaçlı Spor Salonu") ve YEM (yalnız "Mühendislik Kampüsü Yemekhanesi"). Bunlara kod atanmadı; `firat-osm`'de yer almaz ve ağ kapsamına girmezler. Yanlış binaya ağ kurmaktansa eksik bırakmak yeğlendi.
  - **Etiket:** 2B ve 3B'de her zaman binanın adı; kod yalnız panelde. Baştaki "… Üniversitesi" öneki yalnız gösterimde atılır. 3B etiketi Inter'in birleştirilmiş dosyasını kullanır (`docs/araclar/yazi_tipi_birlestir.py`): Türkçe harfler tam çıkar, internet gerekmez.
  - **Bedeli:** ad koddan uzun olduğu için uzak görünümde 2B etiketleri üst üste biner, 3B'de çakışanların bir kısmı gizlenir.

## ADR-039 · Haritadan kurulan kampüse ağ kurma (25 Aralık)

- **Bağlam:** `firat-osm`'de 15 bina ağ kapsamında ama cihazsızdı. Üretici (`scripts/ag_modeli_uret.py`) yalnız `data/topoloji.csv`'yi okuyordu.
- **Seçenekler:** (a) ikinci bir üretici yazmak; (b) Fırat'ın cihazlarını kopyalayıp uzunlukları düzeltmek; (c) üreticiyi `alan/`'a taşıyıp önüne uyarlayıcı koymak.
- **Karar:** (c).
  - `alan/ag_uretici.py`: üretim kodu aynen taşındı; betik onu çağırır (devices.csv ve links.csv bayt bayt aynı).
  - `alan/ag_kurulumu.py` (Adapter, saf): kapsamdaki binaları üreticinin satırlarına çevirir. Bölge = **en yakın** dağıtım switch'i; K7 gerektiriyorsa yedek hat **en yakın ikinci** dağıtıma. Fırat örneğindeki boylam sınırları değişmedi.
  - `servisler/ag_kurulum_servisi.py`: varsayılan yalnız özet; `--yaz` tek işlemde yazar. Cihazı olan kampüse kurmaz.
  - Veri merkezinin elle değerleri (6 AP, 60 kablolu uç, 2 sunucu switch'i) örnek kampüsten alınır; `elle_degerler` bina değişikliğiyle yazılabilir.
  - **Kablo:** AP → Cat6A PoE (kampüse özel tür; seçimde genel türden önce gelir). Bina içi 10G OM4, 400 m'yi aşarsa OS2. Binalar arası 10G OS2. Dağıtım–çekirdek K8 gereği 40G OS2 kalır.
  - `topoloji_dogrula.py --genel <klasör>`: Fırat'a özgü T13, T19, T23 ve sabit sayılar olmadan 20 test.
- **Gerekçe:** Üretim kuralı tek yerde kalır; "en yakın dağıtım" her kampüste çalışır.
- **Bedeli:** Dağıtım binaları (MUH, TEK, REK) hâlâ sabit bir varsayılandır. Bina içi uzunluk bilinmediği için 100 m ve 400 m sınırları bugün hiçbir hatta tetiklenmez. Kampüs `--yeniden` kurulursa ağ silinir ve yeniden kurulmalıdır.
- **Yan etkisi (3B):** binaların bölgesi olduğu için bölge kamera düğmeleri çıkar (Doğu, Orta, Batı); kapsam dışı bölgesiz yapılar "Diğer" düğmesi oluşturmaz (`kampus_turetme.js: kameraKumeleri`).

## ADR-040 · Kablo güzergâhı yol ağından (25 Aralık)

- **Bağlam:** Binalar arası uzunluk K9 ile kuş uçuşu × 1,3'tü; kablonun nereden geçtiği bilinmiyordu. Birincil ve yedek hattın aynı kanaldan geçip geçmediği görülemiyordu.
- **Seçenekler:** (a) K9'da kalmak; (b) güzergâhı elle çizdirmek; (c) zemindeki yol çizgilerinden (ADR-036) en kısa yolu bulmak.
- **Karar:** (c).
  - `alan/guzergah.py` (saf): yollar graf olur, bina en yakın yola dik bağlanır, Dijkstra (networkx) en uygun yolu bulur.
  - **Kampüs içi yeğlenir:** kampüs sınırı dışındaki her metre maliyette 10 ile çarpılır (tasarım varsayımı); dış yol yalnız zorunluysa kullanılır. Ceza uzunluğa girmez. Dışarıda kalan metre servis tablosunda ve hattın dayanak metninde yazar ("474 m kampüs dışında"). Katsayı 2 ile 20 arasında aynı 3 hattı dışarıda bırakır: sonuç seçilen sayıya duyarlı değildir.
  - **Uzunluk:** güzergâh + bina içi pay (her uçta 20 m). Güzergâh yoksa K9 ve düz çizgi; dayanak metni "güzergâh yok" der. Yöntem her hattın `length_basis` sütununda, geometri `route` sütunundadır (API: `guzergah`).
  - **Kural 18** `ortak-guzergah` (UYARI): birincil ve yedek hat aynı yol parçasını paylaşıyorsa ortak uzunluğu yazar. Bina hatlarına ve dağıtım switch'inin çekirdek hatlarına bakar.
  - `servisler/guzergah_servisi.py`: varsayılan yalnız tablo; `--yaz` tek işlemde yazar.
  - Bina ya da cihaz taşınınca hattın güzergâhı silinir ve uzunluğu K9'a döner; servis yeniden çalıştırılır.
- **Gerekçe:** Açık veriyle her kampüste çalışır. Geometri hatta durduğu için hat silinince artık kalmaz.
- **Bedeli:** Yolun altında kanal olduğu varsayılır. Bina girişi bilinmediğinden en yakın yola inilir; bu yol binanın ters tarafındaysa güzergâh gereğinden uzun çıkar (EGT–TEK, KUT–TEK). Haritada çizilmemiş yaya yolları kullanılamaz. Kampüs içini yeğlemek yolları birleştirebilir: TIP'in iki hattının ortak yolu 72 m'den 586 m'ye çıktı. `srlg` sütunu ve SRLG arıza senaryoları değişmedi; ortak yol yalnız uyarıdır. Yeni eklenen kablo, servis yeniden çalıştırılana kadar K9 uzunluğundadır.
- **Sonuç (`firat-osm`):** 24 hat, 17.266 → 22.193 m. Cezasız 5 hat 2.805 m dışarıdaydı; cezalı 3 hat 1.422 m (MUH–BIDB çifti ve MUH–TEK, her biri 474 m): yol verisinde MUH ile ana kampüs arasında kampüs içi geçiş yok.
- **Bulgu: çekirdekler aynı binada.** İki çekirdek switch de BIDB'de olduğu için her dağıtım switch'inin birincil ve yedek çekirdek hattı aynı kanalı baştan sona paylaşır (MUH 1.405 m, TEK 1.011 m, REK 120 m). Tek bir kazı dağıtımın iki çekirdek hattını birden koparabilir; iki kablo burada gerçek yedeklilik değildir. **Senaryo B** (ikinci çekirdek Kütüphane'de) bu riski azaltır: aynı yöntemle hesaplanan ortak yol MUH'ta 850 m, TEK'te 143 m, REK'te 0 m olur. MUH'ta sıfırlanmaz, çünkü iki hat da aynı dış yoldan geçmek zorundadır.

## ADR-041 · Kablo görünümü: renk = kablo türü, yol = güzergâh (25 Aralık)

> 3B çizimi, varsayılan renk ve 3B'deki bina içi kablolar ADR-042 ile değişti. 2B'nin yol çizimi, kablo türü renkleri ve sade paneller geçerlidir.

- **Bağlam:** 2B'de hatlar düz çizgi, 3B'de çatıdan çatıya kavisti; ADR-040'ın güzergâhı görünmüyordu. Danışman geri bildirimi: görünüm kalabalık, etiketler üst üste.
- **Seçenekler:** (a) rengi role göre vermek (birincil mavi, yedek yeşil); (b) rengi kablo türüne göre vermek, rolü çizgi stiliyle göstermek.
- **Karar:** (b).
  - **Renk:** OS2 sarı, OM4 turkuaz (TIA-598), bakır gri (tasarım varsayımı). Birincil düz, yedek kesikli. Simülasyonda kopan hat kırmızı, trafiğin geçtiği yedek yol parlak. Tek kaynak `frontend/src/alan/kablo_renkleri.js`; 2B, 3B ve açıklama kutusu oradan okur.
  - **Yol:** `alan/kablo_yolu.js` (saf) yolu, hattın durumunu, ortak parçaları ve rögarları bir kez hesaplar; 2B ve 3B aynı sonucu çizer. Güzergâhı olmayan hat (Fırat örnek kampüsü) düz çizgidir. Aynı yolu paylaşan aynı roldeki hatlar bir kez çizilir; yedek 6 m yana kaydırılır (okunurluk, gerçek konum değil).
  - **Sadelik:** bina içi kablolar yalnız bina seçilince ve şematik görünür. Kapsam dışı binaların etiketi yalnız yakınlaşınca, küçük ve soluk. Açıklama kutusu kapalı başlar. 3B'de bölge düğmeleri sahnenin üstünde ayrı şerittedir; atıf (ODbL) da orada her zaman görünür.
  - **Hareket:** parlama yalnız opaklık, ışık akışı yalnız konum değiştirir. `prefers-reduced-motion` açıksa ikisi de durur, 3B kamera uçmadan yerine geçer.
- **Gerekçe:** Renk tek bir anlam taşır. Görünüm kararı saf fonksiyonda olduğu için tarayıcısız test edilir ve iki görünüm ayrışmaz.
- **Bedeli:** TIA-598 kılıf renkleri bina içi kablolar içindir; dış ortam kabloları genelde siyahtır. Binalar arası OS2'nin sarısı bu yüzden kablonun gerçek dış rengini değil **türünü** anlatır. Ortak yolda kaç kablo olduğu çizgiden okunmaz (üzerine gelince hat bilgisi görünür). Rögarlar yol kavşağından türetilir, bina içi yerleşim şematiktir; ikisi de gerçek konum değildir. Mantıksal ekran kendi renklerini korur (tek modlu mavi, çok modlu mor).

## ADR-042 · 3B'de ışık kemerleri; fiziksel güzergâh istenince (25 Aralık)

- **Bağlam:** 3B'de yolu izleyen çizgiler hangi binanın hangisine bağlı olduğunu göstermiyordu: hatlar aynı yolda üst üste biniyordu. Yol bilgisi 2B'de zaten var.
- **Seçenekler:** (a) 3B'de yol çizgisinde kalmak; (b) mantıksal bağlantıyı kemerle, yolu yalnız istenince göstermek.
- **Karar:** (b).
  - **Kemer:** yalnız binalar arası hatlar, çatıdan çatıya ikinci dereceden Bezier; tepe yüksekliği mesafenin 0,24'ü. Aynı iki bina arasındaki ikinci hat yana açılır. Kalınlık = kapasite (40G kalın, 10G ince). Birincil düz, yedek kesikli ve soluk.
  - **Renk:** varsayılan nötr açık mavi. Bina seçilince onun hatları kablo türü rengini (TIA-598) alır, diğerleri solar. Simülasyonda kopan kırmızı, trafiği taşıyan yedek parlak. 2B aynı kuralı kullanır.
  - **Fiziksel güzergâh:** seçili binada paneldeki düğmeyle zemine iner; birincil ve yedeğin ortak yolu kırmızı gölge ve "ortak N m". Güzergâhı hesaplanmamış kampüste düğme kapalıdır.
  - **Gece** 3B'nin varsayılanıdır; kapsam dışı binalar zemine yakın tondadır (etiketleri: ADR-043).
  - Bütün sabitler `alan/kablo_renkleri.js`'te; kemer geometrisi `alan/kemer.js`, ortak kanal `alan/kablo_yolu.js: ortakKanallar`, çizim `Sahne3B/Kemerler3B.jsx`.
- **Gerekçe:** Mantıksal bağlantı ile fiziksel yol iki ayrı sorudur; ayrı gösterilince ikisi de okunur. Ortak kanal, iki kemer ayrı göründüğü hâlde tek kazının ikisini birden koparabileceğini gösterir.
- **Bedeli:** Kemer çizimi küçük bir özel gölgelendirici (shader) gerektirir; hazır çizgide parlama ve saydam ek yerleri düzgün çıkmıyordu. Ortak metre arayüzde de hesaplanır (gölge için geometri gerekir): kural 18 ile aynı sonucu verdiğini `e2e/kablo_gorunumu.spec.js` altı uyarının hepsinde denetler. Gündüz görünümünde ışık açık zeminde seçilmediği için kemerler koyu mavidir. Kemer yüksekliği ve parlama görsel tercihtir, ölçü değildir.

## ADR-043 · Bina etiketleri: ağ adları her zaman, diğer adlar yakınlaşınca (25 Aralık)

> **Yerine geçen: ADR-045.** Kaydırma ve "her zaman görünür" kuralı kaldırıldı.

- **Bağlam:** ADR-042'de 3B'de ağ binası olmayanların adı tümüyle kaldırılmıştı; elle verilen 33 ad kaybolmuş sanıldı (veritabanında tamdı). 3B çakışan ağ adlarını gizliyor, 2B üst üste çiziyordu.
- **Karar:** 2B ve 3B aynı saf kuralı kullanır (`alan/etiket_yerlesimi.js`).
  - Ağ binasının adı her zaman görünür; çakışırsa yukarı kayar (3B'de ince çizgiyle binasına bağlı kalır).
  - Diğer adlı bina yakınlaşınca, küçük ve soluk görünür (2B: yakınlık düzeyi 17; 3B: kameraya 1.700 m); yer yoksa gizlenir. Seçilince her zaman görünür.
  - "Adsız yapı"nın etiketi ve üzerine gelince çıkan ipucu yoktur. Seçilen binanın adı panelde yazar.
- **Seçenekler:** çakışanı gizlemek (ad kaybolur) ya da üst üste bırakmak (okunmaz).
- **Bedeli:** Kayan etiket binasından uzaklaşır; 2B'de bağlantı çizgisi yoktur. Eşikler görsel tercihtir.

## ADR-044 · Ağ kapsamı bina türüne göre: ağ profili tablosu (25 Aralık)

- **Bağlam:** `firat-osm`'de adı bilinen 35 bina ağ dışındaydı. K1–K9 her binayı fakülte gibi boyutlandırır: kafeye kat başına 48 portlu switch, santrala Wi-Fi verirdi.
- **Seçenekler:** (a) her binaya elle değer girmek; (b) `if`'leri kuruluma dağıtmak; (c) tek tablo, her satırı bir strateji.
- **Karar:** (c), `alan/ag_profili.py: PROFILLER` (Strategy). Bina adındaki kelimeden profil bulunur, ilk eşleşen satır kazanır.
  - **Akademik / idari / sağlık:** K1–K9 aynen.
  - **Sosyal / hizmet:** AP K2'den; switch kat başına değil port ihtiyacı kadar; kablolu uç %5 (en az 2).
  - **Teknik:** 1 yönetim switch'i, 4 kablolu uç, AP yok.
  - **Kapsam dışı:** lojman, konut (ek 1 ile değişti: artık bağlı), park; ilkokul ve KYK yurdu (ayrı kurum, ağını kendisi işletir).
  - Tanınmayan ad "?" kalır, kendiliğinden bağlanmaz.
- **Kullanıcı:** ⌈taban alanı × kat ÷ m²/kullanıcı⌉; katsayılar tasarım varsayımı (`docs/topoloji.md` bölüm 1a).
- **MUH:** 2.200 kullanıcı bütün fakülteyi sayıyordu; bölümler ayrı bağlanınca aynı kişiler iki kez sayılırdı. Artık yalnız dekanlık binası alanından: 159. Bölgenin dağıtım switch'ini barındırdığı için **kritik** işaretlendi, K7 yedeği korunur (tasarım varsayımı). Acil Servis de kritik.
- **Adlar:** B122 ve B155 ("Sivrice MYO") adları doğrulanamadı; dosyadan çıkarıldı, "Adsız yapı" ve kapsam dışı.
- **Kararların yeri:** `data/firat_bina_adlari.csv`. `servisler/ag_profili_servisi.py` dosyayı doldurur, veritabanına yazmaz. Açık veriden adı gelen ama ağ kapsamına alınan bina (B106) da dosyaya girer.
- **Küçük switch:** 24×1G + 4×10G, kampüse özel katalog kaydı (fiyatı tasarım varsayımı). Port ihtiyacına yeten en küçük model seçilir.
- **AP'siz bina:** etki analizi binanın durumunu AP'lerinden anlıyordu; santralın hattı kopsa görünmezdi. AP'si olmayan binada switch'lere bakılır (`Ctx.apsiz`). Fırat'ın her binasında AP olduğu için sonuçları değişmedi (golden master, 22/22).
- **Ekleme yolu yok:** ağ, CLAUDE.md'deki sıfırdan kurma sırasıyla baştan kurulur.
- **Bedeli:** 1.500 kullanıcının altındaki yeni binalar tek hatlıdır; SPOF artar. Bütün yeni binalarda kat 2 varsayımdır, kullanıcı sayısı buna bağlıdır. Bina adı değişirse profil de değişebilir.
- **Etiketler (ADR-043'e ek; ADR-045 yerine geçti, `hizmet_binasi` alanı kaldırıldı):** 40 ağ binasının adı genel bakışta kalabalık yapıyordu. Sosyal ve teknik, kritik olmayan, tek hatlı binanın adı ("hizmet binası"; kararı backend verir: `hizmet_binasi_mi`, API alanı `hizmet_binasi`) ağ dışı adlar gibi yalnız yakınlaşınca görünür. Fırat örneğinde böyle bina yok, görünümü değişmedi. Kenardan taşan etiket içeri çekilir; ortası ekran dışında kalan gizlenir.
- **Sonuç (`firat-osm`, 25 Aralık'ta sıfırdan kuruldu):** 802 cihaz, 833 bağlantı, 41.901 m fiber, 65 SPOF, 31 yedeksiz bina, 20:1'i aşan 7 bina, 7 ortak yol uyarısı (Acil Servis'in iki hattı 603 m aynı yolda). Kullanılan 10G portlar: MUH 14, TEK 16, REK 17 / 24.

### ADR-044 ek 1 · Lojmanlar konut ağında (25 Aralık)

- **Bağlam:** lojmanlar ve Rektörlük Konutu kapsam dışıydı. Üniversitenin kendi binaları oldukları için bağlanmaları istendi.
- **Karar 1, profil:** `konut` satırı (Lojman, Rektörlük Lojmanları, Üniversite Mahallesi Lojmanları, Rektörlük Konutu). Cihaz kuralı sosyal binalarla aynı: AP K2'den, switch port ihtiyacı kadar. Kullanıcı ⌈taban alanı × kat ÷ 25⌉ (konaklama katsayısı, tasarım varsayımı). Kritik değildir; yedek hat yalnız K7 eşiğinde. Kültür Park "açık alan", ilkokul ve KYK yurtları "ayrı kurum" olarak kapsam dışı kalır.
- **Karar 2, ayrı ağ bölümü:** konut cihazları VLAN 300'de ve kendi yönetim bloklarında (`10.3.<b>.0/24` switch, `10.4.<b>.0/24` AP). Bölüm profil tablosunun bir alanıdır (`AgProfili.bolum`, `KONUT_AGI`); üretici, yeni cihaz IP önerisi ve panel ("Konut ağı (ayrı VLAN)", API alanı `ag_bolumu`) aynı kayda bakar.
- **Gerekçe (güvenlik):** evdeki bilgisayar, telefon ve akıllı cihazları kurum yönetmez, güncelliklerini bilemez. Aynı ağda olsalar ele geçirilen bir ev cihazı öğrenci işleri ya da sunuculara doğrudan ulaşmayı deneyebilirdi. Ayrı VLAN ve adres bloğu, konut trafiğinin kurumsal ağa yalnız güvenlik kurallarının uygulandığı bir noktadan geçmesini sağlayacak sınırı çizer; yayın (broadcast) trafiği de ayrılır.
- **Seçenekler:** (a) ayrı fiziksel ağ: en güçlü ayrım, ama dört küçük bina için ayrı fiber ve dağıtım gerekir; (b) aynı ağ: ucuz, ayrım yok; (c) aynı kablolar üzerinde ayrı VLAN ve adres bloğu. **(c) seçildi.**
- **Bedeli:** ayrım mantıksaldır; konut binaları aynı fiberi ve dağıtım switch'ini paylaşır, oradaki arıza ikisini de etkiler. Araç cihaz yapılandırması (VLAN, ACL, güvenlik duvarı kuralı) üretmez; bölüm bir tasarım bilgisidir. Bölüm bina adından bulunur: binanın adı değişirse ya da cihaz başka binaya taşınırsa cihazın IP'si kendiliğinden değişmez.
- **Sonuç (`firat-osm`, önce → sonra):** cihaz 802 → 815, bağlantı 833 → 846, binalar arası fiber 41.901 → 44.423 m, SPOF 65 → 73, yedeksiz bina 31 → 35, 20:1'i aşan 7 → 7. Kullanılan 10G portlar: MUH 14 → 16, TEK 16 → 18, REK 17 → 17 / 24. Fırat örneğinde konut binası yok; çıktısı değişmedi.

## ADR-045 · Bina etiketleri: üç seviye, dört konum, kutusuz yazı (25 Aralık)

- **Bağlam:** ADR-043'te bütün ağ adları aynı anda görünüyor, çakışan ad yukarı kayıyordu. 44 ağ binasıyla Mühendislik bölgesinde adlar üst üste yığıldı ve binalarından uzaklaştı.
- **Seçenekler:** (a) kaydırmayı iyileştirmek: yığılma sürer; (b) yalnız seçilen binanın adı: genel görünümde yön bulunamaz; (c) harita uygulamalarındaki gibi öncelik seviyesi ve çakışanı gizleme.
- **Karar:** (c).
  - **Seviye** backend'de, ağ profili tablosunun bir alanıdır (`etiket_seviyesi`, API alanı aynı adla). 1: fakülte, hastane, Rektörlük, Kütüphane, Bilgi İşlem, dağıtım switch'i olan bina. 2: bölüm, yüksekokul, enstitü, birim, tanınmayan ağ binası. 3: sosyal, teknik, konut, ağ dışı.
  - **Görünme:** 2B'de yakınlık düzeyi 16 (seviye 2) ve 17 (seviye 3). 3B'de binanın kameraya uzaklığı ÷ genel bakış uzaklığı 0,8 ve 0,4'ün altındayken. Metre yerine oran: kampüslerin büyüklüğü farklıdır.
  - **Sıra:** önce seçili bina, sonra küçük seviye. Aynı seviyede çekirdek binası, dağıtım binaları, sonra taban alanı büyük olan (`etiket_onceligi` 0, 1, 2; backend). Omurga adları genel görünümde hep okunsun diye.
  - **Konum:** etiket binasının üstünde durur; orası doluysa altı, sağı, solu denenir. Dördü de doluysa gizlenir, başka yere kaymaz. Seçilinin adı her zaman görünür.
  - **Yazı:** kutu yok; beyaz yazı ve koyu kenar, 3B gündüzde tersi. Seviye 1 daha büyük ve yarı kalın.
  - **Kısa ad:** "Dekanlığı", "Bölümü" ve parantez içi ek haritada düşer; tam ad panelde ve üzerine gelince çıkan ipucundadır. Kayıtlı ad değişmez.
- **Kuralın yeri:** `frontend/src/alan/etiket_yerlesimi.js` (saf; 2B ve 3B ortak). Çizim: `Harita/Etiketler2B.jsx`, `Sahne3B/Etiketler.jsx`.
- **Bedeli:** sık yerleşimde küçük bir seviye 1 bina genel görünümde adsız kalabilir; yaklaşınca görünür. 3B'de kamera dönerken etiket bir konumdan ötekine geçebilir. Eşikler ve boylar görsel tercihtir.
