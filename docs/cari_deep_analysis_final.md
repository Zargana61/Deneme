# Parazit ERP v8 Cari Kart Modülü — Son Derin Analiz

**Tarih:** 20 Ağustos 2026  
**Kapsam:** Cari ana kart, tanım yönetimi, adres/iletişim, vergi statüsü, audit log, belge snapshot, fatura entegrasyonu ve cari hareket mimarisi.

## Yönetici özeti

Cari kart modülü, başlangıçtaki basit kart ekranından **ana veri yönetimi açısından güçlü bir seviyeye** taşınmıştır. Nokta butonlu tanımlar, ilişki korumalı silme, adres ve iletişim CRUD işlemleri, tür bazlı iletişim varsayılanı, pasif cari kontrolü, vergi statüsü alanları, versiyon/audit kayıtları ve fatura anı snapshot yaklaşımı doğru yöndedir. Bu bölüm artık yalnızca bir form olmaktan çıkmış, kurumsal ana veri mantığına yaklaşmıştır.

Bununla birlikte modülün **tam profesyonel ERP seviyesine ulaşmasını engelleyen eksik cari ekranı değil, cari kartın bağlandığı belge ve hareket omurgasıdır**. Fatura modülü hâlâ `INVOICE_SEED` isimli bellek içi listeyi kullanmaktadır; kalıcı fatura başlığı ve satır tabloları yoktur. Gerçek cari bakiye, vade, tahsilat, ödeme, mutabakat ve yaşlandırma hesapları için de bir cari hareket defteri bulunmamaktadır. Bu nedenle cari kart bugün iyi bir **master data modülü**, fakat henüz tam bir **finansal cari hesap modülü** değildir.

> **Son tavsiyem:** Cari kart ekranında yeni alan eklemeye devam etmek yerine bir sonraki ana fazı kalıcı fatura, cari hareket ve bakiye mimarisine ayırın. Cari detay ekranı bu fazın ilk görünür çıktısı olmalı; fakat öncelik sırası belge ve hareket verisinin kalıcı, izlenebilir ve değişmez hale getirilmesidir.

## Mevcut olgunluk değerlendirmesi

Aşağıdaki puanlar dış bir sertifikasyon değil, mevcut kod ve veri modelinin ERP operasyonuna hazır olma düzeyini gösteren göreli bir değerlendirmedir.

| Alan | Mevcut seviye | Değerlendirme |
|---|---:|---|
| Cari ana veri ve temel CRUD | 4/5 | Firma/şahıs ayrımı, kod kontrolü, vergi ve ticari alanlar mevcut. |
| Tanım yönetimi | 4/5 | Beyaz liste, doğrulama ve ilişki koruması iyi; aktif/pasif ve kod standardı geliştirilebilir. |
| Adres yönetimi | 3/5 | Çoklu ve tip bazlı yapı var; varsayılanlık kapsamı ve checkbox kaldırma akışı iyileştirilmeli. |
| İletişim yönetimi | 3,5/5 | Cari + iletişim tipi bazlı varsayılan doğru; tip bazlı format ve denetim eksik. |
| Vergi ve e-Fatura ana verisi | 3/5 | Statü, istisna ve tevkifat tutuluyor; statü sözlüğü ve belgeye uygulanma katmanı eksik. |
| Audit ve versiyonlama | 3/5 | Cari ana kaydı için before/after mevcut; çocuk kayıtlar ve append-only koruma eksik. |
| Fatura entegrasyonu | 1,5/5 | Pasif kontrolü ve snapshot sözleşmesi var; fatura kalıcı değil. |
| Cari hareket ve finans | 0,5/5 | Gerçek hareket, bakiye, tahsilat ve mutabakat defteri yok. |
| Liste/detay UX | 3/5 | Ana kart güçlü; detay ekranı profesyonel veri modelini henüz göstermiyor. |
| Ölçeklenebilirlik | 2/5 | Listeleme ve yardımcı veriler sayfalamasız ve yoğun `SELECT *` kullanıyor. |

## Tespit edilen güçlü taraflar

Cari kartın firma ve şahıs olarak tek kimlik modelinde tutulması ve diğer tipe ait alanların temizlenmesi doğru bir tasarımdır. `cariKod` için hem servis seviyesinde kontrol hem de veritabanı hatasının kullanıcı dostu karşılığı bulunmaktadır. Vergi mükellefiyeti, vergi statüsü, KDV istisnası ve tevkifatın **cari varsayılanı** olarak tutulması; oranların cari kartta sabitlenmemesi de doğru karardır. Vergi uygulaması ileride belge veya satır seviyesinde hesaplanmalıdır.

Tanım yönetiminde dinamik SQL’in `LOOKUP_DEFINITIONS` beyaz listesi üzerinden üretilmesi önemli bir güvenlik kazanımıdır. Kullanıcıdan gelen tablo adı doğrudan SQL’e taşınmamaktadır. İlişkili tanımların silinmesinin sunucu tarafında engellenmesi de yalnızca arayüz uyarısına güvenilmediğini gösterir.

Adres ve iletişim endpoint’lerinde cari sahipliği kontrol edilmektedir. Örneğin iletişim güncellemesi yalnızca verilen iletişim ID’si ile verilen cari ID’si birlikte eşleştiğinde yapılmaktadır. Bu, başka bir carinin iletişim kaydının ID tahminiyle güncellenmesi riskini azaltır. Cari mutation endpoint’lerinde global session tabanlı CSRF kontrolü bulunması da temel güvenlik beklentisini karşılamaktadır; OWASP, cookie tabanlı oturum kullanan ve durum değiştiren uygulamalarda token doğrulamasını gerekli bir savunma olarak tanımlar.[3]

## Kritik bulgular ve riskler

### 1. Fatura modülü kalıcı değil — kritik mimari engel

`fatura/routes.py` içinde fatura kayıtları `INVOICE_SEED` listesine eklenmektedir. Yeni bir fatura uygulama yeniden başladığında kaybolabilir; fatura ID’si de `len(INVOICE_SEED) + 1` ile üretildiği için iki eşzamanlı işlemde veya yeniden başlatma sonrasında güvenilir bir belge kimliği değildir. Buna rağmen cari belge snapshot’ı veritabanına yazılmaktadır. Bu, snapshot tablosunda karşılığı olmayan veya yanlış belgeye bağlanan kayıtlar oluşturabilir.

Bu konu cari kartın görsel bir eksiği değil, **mali veri sürekliliği riski**dir. Gerçek fatura başlığı ve satırları oluşturulmadan cari kartın “faturaya bağlandı” kabul edilmesi doğru değildir.

### 2. Snapshot şu an tam anlamıyla immutable değil

`save_cari_belge_snapshot()` içinde `(belgeTipi, belgeID)` çakışırsa `ON DUPLICATE KEY UPDATE` ile `belgeNo`, `belgeTarihi` ve `snapshotJSON` güncellenmektedir. Bu davranış teknik olarak idempotent görünse de kullanıcının istediği **“fatura anındaki cari bilgileri değişmez saklama”** kuralına aykırıdır. Snapshot mevcutsa ikinci yazma işlemi reddedilmeli veya yalnızca aynı içeriğin tekrar gönderildiği doğrulanmalıdır.

Doğru davranış şudur: belge taslak aşamasında tekrar hesaplanabilir; belge kesinleştiğinde snapshot bir kez yazılır; kesinleşmiş snapshot üzerinde güncelleme yapılamaz. Düzeltme gerekiyorsa yeni bir belge düzeltme/iptal ilişkisi oluşturulmalıdır.

### 3. Cari hareket defteri yok

Risk limiti ve vade günü cari kartta tutuluyor, fakat gerçek bakiye hesaplanmıyor. Profesyonel cari hesap için en azından fatura, iade, tahsilat, ödeme, virman ve kur farkı hareketlerinin borç/alacak olarak kaydedildiği bir defter gerekir. Bakiye, cari karttaki bir alanın elle değiştirilmesiyle değil, kayıtlı hareketlerin toplamından türetilmelidir.

Önerilen minimum hareket alanları `cariID`, `belgeTipi`, `belgeID`, `hareketTarihi`, `vadeTarihi`, `borc`, `alacak`, `paraBirimi`, `kur`, `yerelTutar`, `aciklama`, `durum`, `kullaniciID` ve `olusturmaTarihi`dir. Bir hareket “taslak”tan “kesinleşmiş”e geçmeden bakiyeye dahil edilmemelidir.

### 4. Varsayılan adres kuralı cari genelinde çalışıyor

`_set_default_address()` mevcut kodda aynı carinin diğer tüm adreslerinde `varsayilanMi=0` yapmaktadır. Bu, fatura adresi varsayılanını seçerken sevkiyat adresi varsayılanını silebilir. Adres tipi bazlı çoklu adres tasarımında daha doğru kapsam `cariID + adresTipID` olmalıdır. Fatura, sevkiyat, depo/fabrika ve şube adreslerinin her biri kendi içinde bir varsayılana sahip olabilmelidir.

Adres silindikten sonra varsayılanın yine aynı adres tipi içinden seçilmesi de gerekir. Mevcut replacement sorgusu cari genelinde ilk adresi seçtiği için yanlış adres tipi varsayılan hale gelebilir.

### 5. “Genel adresi fatura adresi olarak kullan” checkbox’ı kaldırma senaryosunu tamamlamıyor

Checkbox işaretlendiğinde `Genel Adres` adlı fatura adresi oluşturuluyor veya güncelleniyor. Ancak checkbox kaldırıldığında mevcut senkron satırını silen ya da pasifleştiren bir işlem görünmüyor. Bu durumda kullanıcı işareti kaldırsa bile eski fatura adresi veritabanında kalabilir ve fatura seçim ekranında kullanılmaya devam edebilir.

Bu iş kuralı iki seçenekten biriyle netleştirilmelidir: checkbox kaldırıldığında yalnızca `Genel Adres` satırı silinir; veya satır korunur ancak `kaynakTipi=GENEL_ADRES` ve `aktifMi=0` ile pasiflenir. Denetim ihtiyacı yüksekse ikinci seçenek daha güvenlidir.

### 6. Adres tipi kullanıcı görünen adına göre seçiliyor

Fatura route’ları ve snapshot servisi `
"Fatura Adresi" metniyle filtrelemektedir. Bu kırılgan bir bağdır; tanım yönetiminde ad değişirse fatura entegrasyonu sessizce çalışmayabilir. Tanım tablolarında kullanıcı görünen adından ayrı, değişmez bir `adresTipKodu` veya `sistemKodu` tutulmalıdır. Örneğin `BILLING`, `SHIPPING`, `WAREHOUSE`, `BRANCH` kodları kullanıcı adından bağımsız kullanılmalıdır.

### 7. Cari ana kart audit’i çocuk kayıtları kapsamıyor

Cari ana kart için before/after JSON ve versiyon tablosu vardır. Ancak adres, iletişim ve tanım değişiklikleri aynı cari değişiklik geçmişinde görünmemektedir. Bir denetçi “fatura adresi ne zaman, kim tarafından değişti?” sorusunu mevcut cari history ekranından cevaplayamayacaktır. Adres ve iletişim işlemlerinde de `cariID`, kullanıcı, işlem, önceki değerler, yeni değerler ve neden alanlarını tutan audit olayları oluşturulmalıdır.

Ayrıca audit ve versiyon tabloları uygulama rolüyle yazılabilir durumdadır. Yüksek denetim gerektiren kurulumlarda append-only yaklaşımı, silme/güncelleme yetkisini kısıtlayan ayrı DB kullanıcısı veya hash zinciri ile güçlendirilmelidir. OWASP, yüksek değerli işlemler için bütünlük kontrolleri olan, değiştirilmeye karşı korunan audit trail önerir.[4]

### 8. Audit olayları gereksiz güncellemelerde de oluşabilir

`update_cari_kart()` değişiklik olup olmadığını karşılaştırmadan versiyon ve audit kaydı oluşturmaktadır. Kullanıcı hiçbir alanı değiştirmeden Kaydet’e bastığında yeni versiyon oluşabilir. Bu durum geçmişi gürültülü hale getirir ve gerçek değişiklikleri ayırt etmeyi zorlaştırır.

Öneri, yazmadan önce karşılaştırılabilir alanların normalize edilmesi ve değer değişmemişse `NOOP` sonucuyla dönülmesidir. Değişiklik nedeni yalnızca gerçek değişiklik varsa zorunlu tutulmalıdır. Büyük JSON snapshot yerine ayrıca `alanAdi`, `eskiDeger`, `yeniDeger` özet satırları üretmek raporlama ve arama açısından daha kullanışlıdır.

### 9. Listeleme ve yardımcı veriler ölçeklenebilir değil

`get_all_cari_kartlari()` tüm cari satırlarını `SELECT c.*` ile tek seferde alır. Liste büyüdüğünde bellek tüketimi, HTML boyutu ve tarayıcıdaki DOM maliyeti artar. `get_helper_data()` her liste render’ında çok sayıda tanım sorgusu çalıştırır; tanımlar da HTML içine fallback veri olarak gömülür. Küçük kurulum için kabul edilebilir olan bu yaklaşım binlerce cari ve yüzlerce tanımda yavaşlayacaktır.

Sonraki aşamada server-side arama, sayfalama, `LIMIT/OFFSET` veya cursor pagination, gerekli kolonların açıkça seçilmesi, tanım cache’i ve `cariKod`, `firmaAdi`, `vergiNo`, `durum` için uygun indeksler eklenmelidir.

### 10. Fatura entegrasyonunda belge numarası, para ve vergi doğrulaması eksik

Yeni fatura route’unda toplam değer `float` olarak alınmaktadır. Mali değerlerde `float` yerine `DECIMAL` ve Python tarafında `Decimal` kullanılmalıdır. Fatura numarası için benzersiz kontrol yoktur. Tarih, tip, durum ve toplam değerleri serbest metin/gevşek parse ile alınmaktadır. Belge oluşturma sırasında cari snapshot’ına cari vergi bilgileri kopyalanıyor olsa da KDV istisnasının gerçekten fatura satırlarına uygulanıp uygulanmadığına dair hesaplama katmanı yoktur.

Cari karttaki `kdvIstisnaMi` ve `tevkifatMi` alanları yalnızca varsayılan değer olmalıdır. Faturada kullanıcı bunları belge seviyesinde değiştirebilmeli, satırlarda farklı vergi uygulamaları desteklenebilmeli ve kesinleşme anında uygulanan vergi kodları ile hesaplanan tutarlar ayrıca saklanmalıdır.

### 11. Fatura module mutation endpoint’i için CSRF standardı ayrı ele alınmalı

Uygulamadaki global CSRF middleware yalnızca endpoint adı `cari.` ile başlayan ve durum değiştiren istekleri koruyor. Fatura oluşturma route’u `/fatura/yeni` olduğundan aynı middleware kapsamına girmiyor. Fatura modülü POST işlemi de kullanıcı oturumuna dayandığı için ayrı bir CSRF koruması veya tüm state-changing route’ları kapsayan merkezi bir middleware gerektirir. Cari kartta doğru uygulanan güvenlik standardı fatura modülünde de aynı biçimde uygulanmalıdır.[3]

### 12. Eşzamanlılık ve belge numarası kilitlemesi yok

Cari kod kontrolü önce `SELECT`, sonra `INSERT` şeklindedir. Veritabanında unique index bulunması son güvenlik katmanı olarak zorunlu olmalıdır; yalnızca uygulama kontrolüne güvenilmemelidir. Fatura numarası veya hareket sıra numarası üretilecekse eşzamanlı işlemlerde çakışmayı önlemek için transaction ve satır kilitleme kullanılmalıdır. MariaDB dokümantasyonuna göre `FOR UPDATE`, transaction içinde seçilen satırları yazma işlemlerine karşı kilitler; bu mekanizma belge numarası ve bakiye güncelleme gibi kritik akışlarda kullanılabilir.[5]

## Eksik ama gerekli ERP alanları

### Cari detay ekranı

Mevcut `cari/detay.html` yalnızca temel kimlik, adres, vergi numarası, risk limiti ve açıklamayı göstermektedir. Profesyonel formda tutulan vergi statüsü, KDV istisnası, tevkifat, e-Fatura bilgisi, iletişim listesi, adres tipleri ve değişiklik geçmişi detay ekranında görünmemektedir. Ayrıca `#bakiye` ve `#ekstre` bağlantıları gerçek bakiye ve ekstre modülüne değil, mevcut alanlara anchor olarak bağlanmaktadır. Bu nedenle detay ekranı sonraki görünür fazın ilk adımı olmalıdır.

### Ana veri kalite katmanı

Cari kartta şu veri kalite kuralları önerilir: VKN/TCKN için doğrulama algoritması ve benzersizlik, telefon ve e-posta için tip bazlı format, IBAN için ülke ve checksum kontrolü, vergi statüsü ile vergi numarası tutarlılığı, aktif/pasif tanım kullanımı, mükerrer cari adayı tespiti ve cari birleştirme süreci. Oracle’ın müşteri veri yönetimi yaklaşımı da müşteri profilini temizleme, birleştirme ve zenginleştirme yoluyla güvenilir ana profil oluşturmayı hedefler.[1]

### Ticari ve finansal sınırlar

Risk limiti, vade ve para birimi cari kartta varsayılan olabilir; ancak belge ve müşteri grubu seviyesinde override edilebilir olmalıdır. Kredi limiti aşıldığında fatura kesinleşmesini engelleyen veya onay gerektiren bir workflow, pasif cari kontrolünden sonraki doğal adımdır. Cari kart “müşteri”, “tedarikçi”, “personel” gibi birden fazla rolü taşıyabilecekse tek bir `cariTipID` yerine rol ilişkisi düşünülmelidir. SAP’nin Business Partner/MDG yaklaşımındaki ana fikir, ortak partner profilini farklı iş rolleriyle yönetmektir.[2]

## Önerilen hedef mimari

```mermaid
flowchart LR
    C[Tbl_100_Cari<br/>Ana cari kart] --> A[Tbl_101_CariAdres]
    C --> I[Tbl_103_Iletisim]
    C --> V[Tbl_100_CariVersiyon]
    C --> L[Tbl_100_CariDegisiklikLog]
    C --> F[Tbl_200_Fatura]
    F --> S[Tbl_201_FaturaSatir]
    F --> B[Tbl_900_CariBelgeSnapshot]
    F --> H[Tbl_202_CariHareket]
    P[Tbl_203_TahsilatOdeme] --> H
    H --> R[Cari bakiye / yaşlandırma / ekstre]
```

`Tbl_200_Fatura` başlık tablosu belge numarası, cari, belge tarihi, durum, toplamlar ve kesinleşme bilgilerini taşımalıdır. `Tbl_201_FaturaSatir` ürün/hizmet, miktar, birim fiyat, KDV, istisna, tevkifat ve satır toplamlarını taşımalıdır. Fatura kesinleştiğinde cari snapshot ve satır vergi uygulaması birlikte kilitlenmelidir.

`Tbl_202_CariHareket` yalnızca kesinleşmiş ve mali etki doğuran belgeleri içermelidir. Taslak fatura hareket üretmemeli; iptal veya iade ters hareket oluşturarak geçmişi korumalıdır. `Tbl_203_TahsilatOdeme` tahsilat ve ödeme belgelerini, hangi fatura/hareketlerle kapatıldığını ve kısmi mahsup ilişkisini taşımalıdır.

## Önceliklendirilmiş yol haritası

| Öncelik | Geliştirme | Neden |
|---:|---|---|
| P0 | Kalıcı fatura başlık/satır tabloları ve `INVOICE_SEED` kaldırılması | Veri kaybı ve mali süreklilik riskini bitirir. |
| P0 | Snapshot’ı gerçekten immutable yapmak | Denetim ve belge bütünlüğünün temelidir. |
| P0 | Fatura POST için CSRF, belge no unique ve `Decimal`/`DECIMAL` | Güvenlik ve mali hesap güvenilirliği. |
| P0 | Adres varsayılanını `cariID + adresTipID` kapsamına almak | Fatura/sevkiyat varsayılanlarının birbirini bozmasını önler. |
| P1 | `Tbl_202_CariHareket` ve bakiye/ekstre ekranı | Cari kartı finansal ERP modülüne dönüştürür. |
| P1 | Cari detay ekranında vergi, adres, iletişim, geçmiş ve özet kartları | Kullanıcıya kayıtlı profesyonel veriyi gerçekten gösterir. |
| P1 | Adres/iletişim/tanım audit olayları | Denetim izini çocuk kayıtlara genişletir. |
| P1 | Cari kod, VKN/TCKN, IBAN, telefon ve e-posta kalite kuralları | Mükerrer ve hatalı ana veriyi azaltır. |
| P2 | Cari birleştirme/duplicate adayları ve müşteri rol modeli | Ana veri yönetişimini kurumsallaştırır. |
| P2 | Kredi limiti, onay akışı, bloke ve vade politikaları | Operasyonel risk kontrolünü sağlar. |
| P2 | Server-side pagination, cache ve indeks optimizasyonu | Veri hacmi büyüdüğünde performansı korur. |
| P3 | e-Fatura/e-Arşiv, e-İrsaliye, banka ve dış servis entegrasyonları | Çekirdek belge-hareket omurgası stabil olduktan sonra yapılmalı. |

## Son karar

Cari kart için artık yeni bir alan eklemek yerine **çekirdek veri omurgasını dondurmak** en doğru karardır. Mevcut alan seti; kimlik, adres, iletişim, vergi statüsü, ödeme ve plasiyer bilgileri bakımından başlangıç profesyonel seviyesini karşılıyor. Bundan sonra her yeni alan, “ana veri mi, belge snapshot’ı mı, hareket alanı mı?” sorusuyla doğru katmana yerleştirilmelidir.

Benim önerdiğim kesin uygulama sırası şöyledir: önce kalıcı fatura tabloları ve gerçek belge durum makinesi; hemen ardından immutable snapshot ve cari hareket defteri; sonra cari detay, ekstre ve yaşlandırma; en son duplicate yönetimi, kredi onayı ve e-belge entegrasyonları. Bu sıra izlenirse cari kartın görsel olarak zenginleşmesinden daha önemli olan **mali olarak güvenilir ve denetlenebilir ERP davranışı** sağlanır.

> **Nihai değerlendirme:** Cari kart modülü mevcut haliyle iyi seviyede bir ana veri modülüdür. Fatura ve cari hareket omurgası tamamlandığında profesyonel ERP seviyesine yaklaşır; bu omurga tamamlanmadan yeni tanım alanları eklemek, temel eksikleri büyütür ama çözmez.

## Kaynaklar

[1]: https://docs.oracle.com/en/cloud/saas/customer-data-management-and-enrichment/ "Oracle Customer Data Management — Get Started"

[2]: https://pages.community.sap.com/topics/master-data-governance/how-to "SAP Master Data Governance — How-to Information"

[3]: https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html "OWASP Cross-Site Request Forgery Prevention Cheat Sheet"

[4]: https://owasp.org/Top10/2021/A09_2021-Security_Logging_and_Monitoring_Failures/ "OWASP A09:2021 — Security Logging and Monitoring Failures"

[5]: https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/selecting-data/for-update "MariaDB — FOR UPDATE"
