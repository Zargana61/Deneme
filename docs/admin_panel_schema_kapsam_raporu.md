# Admin Paneli ve SQL Şeması Kapsam Raporu

## Sonuç

`Untitled.sql` içindeki tabloların uygulama kodu ve admin paneliyle karşılaştırılması sonucunda kullanıcı yönetimi, roller, kullanıcı izinleri, sistem logları, kritik olaylar, kilitli hesaplar, genel sistem ayarları ve SMTP yapılandırmasının mevcut olduğu görüldü. Bununla birlikte Sistem Ayarları ekranındaki yedekleme ve sistem tablo durumu bölümleri statik örnek veri kullanıyor; `Tbl_900_AuditLog` kayıtları mevcut Denetim Masası ekranında gösterilmiyor; referans tanım tabloları cari ekranındaki API’lerde kullanılmasına rağmen admin panelinde toplu yönetim ekranı bulunmuyor.

## Tablo-kapsam matrisi

| Tablo | Uygulama kullanımı | Admin görünürlüğü | Değerlendirme |
|---|---|---|---|
| `Tbl_900_Kullanicilar` | Kullanıcı oturumu ve yönetimi | Var | Tamam |
| `Tbl_900_Departman` | Kullanıcı/cari seçimleri | Kısmi | Admin’de departman CRUD eksik |
| `Tbl_900_KullaniciYetki` | Kullanıcı-modül-işlem yetkisi | Var | Tamam |
| `Tbl_900_Menu` | Sidebar menüleri | Kısmi | Menü kayıtları ayrı SQL ile yönetiliyor |
| `Tbl_900_Log` | Sistem olayları | Var | Denetim Masası’nda gösteriliyor |
| `Tbl_901_AdminLog` | Admin işlemleri | Var | Denetim Masası servisinde gösteriliyor |
| `Tbl_900_AuditLog` | Veri değişikliği audit kayıtları | Yok | Ayrı görünüm/sekme eksik |
| `Tbl_900_CriticalEvent` | Kritik olaylar | Var | Kritik Olaylar ekranı mevcut |
| `Tbl_900_Notification` | Kritik olay bildirim kayıtları | Yok | Üretim akışı yok; yönetim görünümü eksik |
| `Tbl_900_SystemConfig` | Genel sistem ayarları | Var | Genel ayarlar gerçek; bazı diğer sekmeler statik |
| `Tbl_900_ApiToken` | API token doğrulaması | Backend-only | Token yönetim ekranı eksik; token endpoint kapsamı sınırlı |
| `Tbl_900_PermissionMatrix` | Departman bazlı eski yetki | Var/legacy | Eski uyumluluk ekranı; yeni kullanıcı yetkisi yerine geçmez |
| `Tbl_900_YetkiMatrix` | Rol bazlı eski yetki | Var/legacy | Eski uyumluluk ekranı; kullanıcı bazlı CRUD yerine geçmez |
| `Tbl_900_User_Preferences` | Kullanıcı tercihleri | Backend-only | AI/tercih servisi kullanıyor; admin ekranı gerektirmiyor |
| `Tbl_102_Personel` | Cari plasiyer seçimi | Cari tanım API’si | Admin toplu tanım görünümü eksik |
| `Tbl_120_Ulkeler` | Cari ülke seçimi | Cari tanım API’si | Admin toplu tanım görünümü eksik |
| `Tbl_121_IletisimTipi` | Cari iletişim tipi | Cari tanım API’si | Admin toplu tanım görünümü eksik |
| `Tbl_122_AdresTipi` | Cari adres tipi | Cari tanım API’si | Admin toplu tanım görünümü eksik |
| `Tbl_123_OdemeTipi` | Cari ödeme tipi | Cari tanım API’si | Admin toplu tanım görünümü eksik |
| `Tbl_124_OdemeSekli` | Cari ödeme şekli | Cari tanım API’si | Admin toplu tanım görünümü eksik |
| `Tbl_125_DovizTipi` | Cari ve hareket para birimi | Cari tanım API’si | Admin toplu tanım görünümü eksik |
| `Tbl_126_DovizKur` | TCMB kur önbelleği | Cari servisleri | Kur geçmişi/sağlık görünümü eksik |
| `Tbl_302_CariBelgeTipi` | Cari hareket belge tipleri | Hareket servisleri | Belge tipi yönetim ekranı eksik |
| `Tbl_100/101/103/104...` | Cari iş akışları | Cari ekranları | İş ekranlarında kullanılıyor; admin CRUD olması gerekmiyor |

## Önceliklendirme

Birinci öncelik, kullanıcı işlemleri tablosundaki aksiyon düğmelerinin tek satırda tutulması ve Sistem Ayarları’ndaki statik yedekleme/sistem tablo verilerinin gerçek backend verisine bağlanmasıdır. İkinci öncelik, referans tanımlarının admin panelde merkezi yönetim ekranına alınmasıdır. Üçüncü öncelik, `Tbl_900_AuditLog` görünümü ile `Tbl_900_Notification` operasyon görünümünün eklenmesidir. `Tbl_900_ApiToken` için yönetim ekranı ancak token ile korunan gerçek dış API endpoint’leri tanımlandıktan sonra eklenmelidir; mevcut haliyle token saklama ve yaşam döngüsü modeli genişletilmeden bir ekran eklemek güvenlik açısından eksik bir çözüm olur.

## Dikkat edilmesi gereken statik alanlar

Sistem Ayarları sayfasındaki yedek listesi, sistem tablo satır sayısı/boyutu, 2FA anahtarı, oturum süresi ve dış ERP bağlantısı bölümlerinin bir kısmı gerçek servis verisiyle bağlı değildir. Bu alanlar çalışıyor gibi gösterilmemeli; ya gerçek endpoint’lere bağlanmalı ya da açıkça `Henüz yapılandırılmadı` durumunda sunulmalıdır.

## Uygulanan kapsam

Bu sürümde aksiyon toolbar’ı `white-space: nowrap` ve yatay kaydırma desteğiyle tek satıra alındı. Sistem Ayarları’ndaki yedekleme bölümü gerçek `mysqldump` listeleme, oluşturma, indirme ve silme endpoint’lerine bağlandı; geri yükleme veri kaybı riski nedeniyle web isteği olarak eklenmedi. Sistem tablo durumu `information_schema` üzerinden canlı okunur. Merkezi Tanımlar ekranı departmanlar, personeller, cari tipleri, ülke, iletişim/adres tipleri, ödeme tipleri/şekilleri, döviz tanımları ve cari hareket belge tipleri için güvenli beyaz liste CRUD sağlar. `Tbl_900_AuditLog` için salt okunur, filtreli ve sayfalı Veri Denetimi ekranı eklendi.

`Tbl_900_Notification` için henüz bildirim üreticisi veya teslimat worker’ı bulunmadığından sahte kayıt/başarı ekranı eklenmedi. `Tbl_900_ApiToken` yalnızca backend doğrulama servisi tarafından kullanılıyor; token yaşam döngüsü, hash/rotation ve gerçek dış API kapsamı belirlenmeden yönetim ekranı eklenmedi. Dış ERP bağlantıları için şemada ve uygulamada çalışan bir entegrasyon sözleşmesi bulunmadığından statik sahte host/kullanıcı/parola alanları kaldırıldı.
