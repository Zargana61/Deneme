# Admin Paneli Kurulum ve Kapsam Rehberi

## Kurulum

Güncel ZIP açıldıktan sonra mevcut veritabanı bağlantı ayarları korunur. `Tbl_900_KullaniciYetki` ve menü kayıtları daha önce oluşturulduysa ek bir şema değişikliği gerekmez. Eksikse sırasıyla `014_kullanici_islem_yetkileri.sql` ve `015_modul_menuleri.sql` dosyaları `parazit_erp` şemasında çalıştırılmalıdır.

Flask uygulamasını yeniden başlattıktan sonra yönetici hesabıyla Admin Panel açılır. Yeni navigasyon bölümleri **Merkezi Tanımlar** ve **Veri Denetimi** olarak görünür.

## İşlemler sütunu

Kullanıcı Yönetimi ve Sistem Ayarları tablolarındaki işlem düğmeleri `action-toolbar` sınıfıyla tek satırda tutulur. Dar ekranlarda düğmelerin alt satıra düşmesi yerine tablo yatay kaydırılır; böylece düğmelerin sırası ve tıklanabilirliği korunur.

## Merkezi Tanımlar

Merkezi Tanımlar ekranı mevcut beyaz liste CRUD servislerini kullanır. Yönetilebilen alanlar şunlardır:

| Grup | Kaynak tablo |
|---|---|
| Cari Tipleri | `Tbl_101_CariTip` |
| Ülkeler | `Tbl_120_Ulkeler` |
| İletişim Tipleri | `Tbl_121_IletisimTipi` |
| Adres Tipleri | `Tbl_122_AdresTipi` |
| Ödeme Tipleri | `Tbl_123_OdemeTipi` |
| Ödeme Şekilleri | `Tbl_124_OdemeSekli` |
| Döviz Tanımları | `Tbl_125_DovizTipi` |
| Plasiyer / Personeller | `Tbl_102_Personel` |
| Departmanlar | `Tbl_900_Departman` |
| Cari Hareket Belge Tipleri | `Tbl_302_CariBelgeTipi` |

İlişkili bir cari, kullanıcı, yetki veya hareket kaydı bulunan tanımlar silinemez. Belge kodu gibi ilişkili anahtarlar kullanımdaysa değiştirilemez.

## Veri Denetimi

`Veri Denetimi` ekranı `Tbl_900_AuditLog` tablosunu salt okunur, filtreli ve sayfalı olarak gösterir. Kullanıcı, tablo, işlem ve tarih filtreleri desteklenir. Kayıtlar web arayüzünden silinemez.

## Yedekleme

Sistem Ayarları içindeki yedekleme bölümü artık örnek veri göstermez. `Şimdi Yedek Al` düğmesi `mysqldump` ile gerçek SQL yedeği üretir; indirme ve silme işlemleri admin oturumu ve CSRF kontrolüyle korunur.

`mysqldump` işletim sisteminde kurulu olmalı ve uygulamanın DB bağlantı değişkenleri tanımlı olmalıdır:

```text
DB_HOST=127.0.0.1
DB_USER=root
DB_PASSWORD=...
DB_NAME=parazit_erp
```

Varsayılan yedek dizini `instance/backups` olur. Üretimde bunun yerine yazma izinleri sınırlandırılmış bir dizin için `PARAZIT_BACKUP_DIR` kullanılmalıdır. Web üzerinden geri yükleme eklenmemiştir; SQL geri yükleme veri kaybı riski nedeniyle kontrollü bakım penceresinde ve ayrıca doğrulanmış yedekle yapılmalıdır.

## Kapsam dışında bırakılan tablolar

`Tbl_900_Notification` için mevcut kaynakta bildirim üreticisi veya teslimat worker’ı bulunmadığından boş bir yönetim ekranı eklenmemiştir. `Tbl_900_ApiToken` backend doğrulama servisi tarafından kullanılmaktadır; token hash, rotation, iptal ve kapsamlandırma modeli tamamlanmadan admin ekranından token üretimi eklenmemiştir. `Tbl_900_User_Preferences` kullanıcı/AI tercihlerinin uygulama içi servisidir ve admin CRUD gerektirmez. Dış ERP bağlantıları için gerçek şema ve entegrasyon servisi bulunmadığından statik sahte bağlantı alanları kaldırılmıştır.

## Doğrulama

Güncel sürümde Python sözdizimi kontrolü ve proje regresyon testleri çalıştırılmıştır: **126 test başarılı**.
