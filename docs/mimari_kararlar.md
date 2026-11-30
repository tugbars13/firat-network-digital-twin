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
