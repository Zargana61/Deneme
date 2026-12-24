# Cari Hareketler ve Döviz Modülü Uygulama Notları

## Kapsam

Cari Hareketler modülü `/cari/hareketler/` adresinde açılır. Ana ekranda kullanıcı önce **Tekli Giriş** veya **Toplu Giriş** akışını seçer. Tekli giriş, belge alt türüne göre ayrıntılı form açar; toplu giriş ise aynı belge alt türündeki kayıtları satır bazında hazırlar ve tek transaction içinde kaydeder.

İlk aşamada **Toptan Satış Faturası, Alım Faturası, Satılan Hizmet Faturası, Alınan Hizmet Faturası, Nakit Tahsilat, POS Tahsilat, Banka Havale/EFT Tahsilat, Nakit Tediye, Banka Havale/EFT Tediye, Müşteri Çek Giriş, Müşteri Senet Giriş ve Kredi/Finansman** aktif edilmiştir. Diğer belge türleri `Tbl_302_CariBelgeTipi` içinde tanımlı olmakla birlikte kontrollü biçimde pasif tutulmuştur.

## Kurulum sırası

Mevcut temel veritabanı tabloları çalışır durumda olmalıdır. MariaDB istemcilerinde `PREPARE`/dinamik DDL blokları bazı SQL editörleri tarafından tek script olarak doğru yürütülmediği için bu sürümde `migrations/012_mariadb_cari_hareketler_doviz_kurulum.sql` dosyası oluşturulmuştur. Bu dosya `PREPARE` ve delimiter kullanmaz; cari snapshot, cari hareket başlığı/satırları, döviz tanımları, belge tipleri, TCMB kur tablosu ve gerekli kolonları tek kurulumda oluşturur veya tamamlar.

Önerilen kurulum:

```bash
mysql -u KULLANICI -p parazit_erp < migrations/012_mariadb_cari_hareketler_doviz_kurulum.sql
python3 tools/sync_tcmb_rates.py
python3 tools/diagnose_doviz.py
mysql -u KULLANICI -p parazit_erp < migrations/013_cari_hareket_crud.sql
```

İsterseniz ayrı migration sırası da kullanılabilir:

| Sıra | Dosya | Amaç |
| --- | --- | --- |
| 1 | `migrations/009_cari_hareketler.sql` | Cari hareket başlığı, fatura satırları ve cari hareket menüsünü oluşturur. |
| 2 | `migrations/010_doviz_ve_belge_tipleri.sql` | Aktif/pasif belge alt türlerini, döviz tanımlarını, TCMB kur geçmişini ve hareket kur snapshot alanlarını oluşturur. |
| 3 | `tools/sync_tcmb_rates.py` | Günlük TCMB kurlarını manuel veya işletim sistemi zamanlayıcısıyla senkronize eder. |

Önceki 011 migration’ı MariaDB’de `SET ... PREPARE` bloğunda 1064 hatası verebildiği için kullanılmamalıdır. MariaDB için hazırlanmış 012 dosyası doğrudan `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` ve `CREATE TABLE IF NOT EXISTS` kullanır; mevcut tabloları veya verileri silmez.

Migration’dan sonra önce `python3 tools/sync_tcmb_rates.py` çalıştırılmalıdır. Ardından `python3 tools/diagnose_doviz.py` ile veritabanı sürümü, gerekli tablolar, cari hareket kolonları, TRY/USD/EUR/GBP seed kayıtları ve son USD kur satırı kontrol edilir. `latestUsdRate` boşsa formun USD kuru alamaması beklenen bir sonuçtur.

`010_doviz_ve_belge_tipleri.sql` aşağıdaki tabloları oluşturur veya genişletir:

| Tablo | Amaç |
| --- | --- |
| `Tbl_302_CariBelgeTipi` | Belge alt türü, belge ailesi, form kodu, bakiye etkisi, varsayılan yön ve aktiflik bilgisi |
| `Tbl_126_DovizKur` | TCMB’nin tarihli kur, birim, alış/satış, efektif ve parite değerleri |
| `Tbl_300_CariHareket` | `belgeAltTipi`, `kurTarihi`, `kurTuru`, `kurBirim`, `tutarTL`, `kurID` ve `bakiyeEtkisi` alanları |

## Evrak düzenleme, satır işlemleri ve iptal

Cari hareketlerde **fiziksel silme yerine soft-delete/iptal** uygulanır. Kullanıcı detay penceresinden `Düzenle` veya `Evrakı İptal Et` işlemini başlatabilir. İptal sırasında evrak `aktifMi=0` yapılır, `durum=IPTAL` olarak işaretlenir ve cari bakiye özetlerinden çıkarılır; başlık ve fatura satırları veritabanından silinmez.

Düzenleme ekranında cari kart, belge ailesi, belge alt türü ve döviz cinsi korunur. Tutar, açıklama, durum, belgeye özel alanlar ve fatura satırları değiştirilebilir. Satır silme, satır ekleme ve satır düzenleme işlemleri aynı transaction içinde yapılır; sunucu satır toplamlarını yeniden hesaplar ve `Tbl_303_CariHareketAudit` tablosuna önceki/sonraki snapshot’ları kaydeder.

Cari evrak düzenleme, satır işlemleri ve iptal için 012 migration’ından sonra şu dosya çalıştırılmalıdır:

```bash
mysql -u KULLANICI -p parazit_erp < migrations/013_cari_hareket_crud.sql
```

Bağlı cari kartın veya belge ailesinin değiştirilmesi desteklenmez. Geçmiş tarihli yeni evrak girişi desteklenir; sistem işlem tarihine göre TCMB arşiv kurunu ve son geçerli iş gününü kullanarak kur snapshot’ını kaydeder. Kayıtlı bir evrakın tarihi değiştirilirse ve tarih farklı bir güne taşınırsa döviz kuru, kur tarihi, kur ID’si ve TL karşılığı yeni işlem tarihine göre yeniden hesaplanır; tarih değişmezse mevcut kayıt anındaki kur snapshot’ı korunur. Bu nedenle geçmiş dönem düzeltmeleri audit kaydıyla izlenebilir.

Bağlı cari kartın veya belge ailesinin değiştirilmesi desteklenmez. Böyle bir ihtiyaç varsa eski evrak kontrollü biçimde iptal edilir ve doğru cari/evrak bilgisiyle yeni hareket oluşturulur. Bu yaklaşım, üretim kontrol tabanlı ERP’de geriye dönük bakiye ve belge izinin bozulmasını önler.

## Cari kart döviz davranışı

Cari kartta `dovizCinsi=USD` ise yeni cari hareket formu cari kartın varsayılan dövizini otomatik olarak USD seçer. Kullanıcı belge tutarını USD olarak girer. Sistem hareket tarihine göre TCMB kurunu alır, işlemin kur tarihini ve kur türünü kaydeder, ardından TL karşılığını aşağıdaki mantıkla hesaplar:

> **TL karşılığı = Döviz tutarı × Birim başına normalize edilmiş TCMB kuru**

TCMB bazı para birimlerini 100 birim üzerinden yayımlar. Uygulama `Unit` değerini dikkate alır; örneğin 100 JPY için yayımlanan değeri 1 JPY karşılığına normalize eder. USD için birim 1 olduğundan örneğin 10 USD hareket, seçilen TCMB satış kuruyla TL karşılığına çevrilir.

Cari karttan döviz alınması API tarafında da korunur. İstek içinde döviz gönderilmezse, servis cari kartın `dovizCinsi` değerini kullanır. Bu sayede eski veya farklı istemcilerden gelen kayıtlarda da USD cari için yanlışlıkla TRY’ye düşülmesi engellenir.

## TCMB kur senkronizasyonu

Kur servisi resmi TCMB günlük XML adresini kullanır: `https://www.tcmb.gov.tr/kurlar/today.xml`. İşlem tarihine ait kayıt önbellekte yoksa TCMB’den çekilir ve `Tbl_126_DovizKur` tablosuna yazılır. Hafta sonu veya resmi tatil gibi günlerde XML’in temsil ettiği son geçerli iş günü kaydı kullanılır.

Uygulama içinde kur sorgulama uçları şunlardır:

| Uç | İşlev |
| --- | --- |
| `/cari/doviz/api/kur` | Tek para birimi ve tarih için kullanılacak kuru döndürür. |
| `/cari/doviz/api/kurlar` | Tarihli kur listesini döndürür. |
| `/cari/doviz/api/senkronize` | Yetkili kullanıcıyla günlük TCMB senkronizasyonu başlatır. |

İşletim sistemi zamanlayıcısı kullanılacaksa proje kökünde `python3 tools/sync_tcmb_rates.py` komutu çalıştırılabilir. Bu komut hata durumunda sıfır olmayan çıkış kodu döndürür; böylece sunucu izleme sistemi başarısız senkronizasyonu tespit edebilir.

## İş kuralları

Yeni hareket yalnızca aktif cari kart için oluşturulur. Tutar sıfırdan büyük olmalıdır. Belge alt türü aktif değilse kayıt reddedilir. Faturada en az bir ürün/hizmet satırı bulunur ve satır toplamı; miktar, birim fiyat, iskonto ve KDV oranından sunucu tarafında yeniden hesaplanır. Tahsilat ve tediye için ödeme kanalı zorunludur.

Fatura hareketi kaydedilirken cari kartın belge anındaki vergi, ticari ve fatura adresi bilgileri `Tbl_900_CariBelgeSnapshot` içine alınır. Böylece cari kart daha sonra değişse bile hareket listesi ve fatura detayı geçmişteki cari bilgisini kaybetmez.

Tediye/tahsilat kaydında ödeme kanalı belge alt türüne göre otomatik olarak Kasa, POS veya Havale/EFT varsayımıyla doldurulur; kullanıcı kaydetmeden önce değiştirebilir. Kasa/banka/POS üzerinden gerçekleşen `NAKIT_TEDIYE`, `BANKA_TEDIYE`, `NAKIT_TAHSILAT`, `POS_TAHSILAT` ve `BANKA_TAHSILAT` hareketleri için yeni kaydın varsayılan durumu **TAMAMLANDI**’dır. Çek, senet ve kredi/finansman hareketleri portföy veya geri ödeme süreci devam edebileceği için varsayılan olarak **BEKLEMEDE** kalır. Kullanıcı durum alanını açıkça değiştirirse bu seçim korunur. Fatura satırı alanları yalnızca Fatura ailesinde zorunludur. Böylece gizli fatura satırındaki boş ürün/hizmet alanı tediye kaydını tarayıcı seviyesinde durdurmaz.

Daha önce Beklemede kaydedilmiş bir tediye fişi için liste ekranında ilgili satırın detayını açıp **Düzenle** seçilmelidir. Genel bilgiler bölümünde artık tüm belge aileleri için görünen **Durum** alanından `Tamamlandı` seçilir ve değişiklikler kaydedilir. Güncelleme başlık kaydındaki `durum` alanını değiştirir; önceki ve sonraki evrak görüntüsü `Tbl_303_CariHareketAudit` tablosuna `UPDATE` işlemi olarak yazılır. İptal edilmiş veya silinmiş evraklar düzenlenemez.

Bakiye hesabı TL karşılığı üzerinden yapılır. `bakiyeEtkisi=YOK` olan Proforma, Virman, Açılış/Devir ve benzeri belgeler tanımlı olsa bile bakiye toplamına dahil edilmez. İade, kur farkı, çek/senet ciro ve mahsup belgeleri; bağlı belge ve ters kayıt kuralları tamamlandıktan sonra ayrı aşamalarda aktif edilmelidir.

Toplu girişte herhangi bir satır geçersizse bütün işlem geri alınır. Bu yaklaşım, üretim kontrol tabanlı yapıda kısmi finansal hareket oluşmasını engeller. Stok modülü henüz geçici olduğu için fatura satırlarında stok kodu ve stok ID alanları isteğe bağlı bırakılmış, zorunlu bir stok foreign key kurulmamıştır.

## Aktif belge türünü açma yöntemi

Belge türleri doğrudan kod içine gömülmemiştir. İleride bir belge türünü açmak için `Tbl_302_CariBelgeTipi` tablosunda ilgili kaydın `aktifMi` alanı 1 yapılır. Ancak bu işlem yalnızca formun görünmesini sağlar; belgeye özel bakiye, bağlı belge, portföy ve ters kayıt kuralları tamamlanmadan üretim ortamında açılması önerilmez.

## Tediye kaydetme kontrolü

Tediye kaydının çalışmamasına neden olan kök sorun, fatura satırı oluşturucusundaki ürün/hizmet alanının HTML `required` olmasıydı. Fatura dışı hareketlerde bu satır gizlense bile tarayıcı form submit işlemini tamamlamıyordu. Zorunluluk artık yalnızca Fatura ailesinde JavaScript ve sunucu tarafında uygulanıyor. Kaydetme onayı işaretlenmemişse kullanıcı Not ve Kontrol adımına taşınarak açık uyarı alır; sessiz başarısızlık engellenmiştir. Asset sürümü de yenilendiği için eski tarayıcı önbelleği kullanılmaz.

## Doğrulama

Teslim öncesi JavaScript sözdizimi, Python derleme, cari hareket route/template smoke testi, döviz route smoke testi, belge alt türü ve 100 birim bazlı kur normalizasyonu doğrulaması çalıştırılmıştır. Mevcut proje regresyon sonucu **95 başarılı test** şeklindedir. Gerçek kayıt ve TCMB senkronizasyon testi için ZIP’in çalıştırıldığı ortamda MySQL bağlantısı ve 009/010 migration’larının uygulanmış olması gerekir.

## Kaynak

TCMB günlük kur XML’i: <https://www.tcmb.gov.tr/kurlar/today.xml>

TCMB günlük kur ve tatil günü açıklaması: <https://www.tcmb.gov.tr/wps/wcm/connect/en/tcmb+en/main+page+site+area/today>
