# Kullanıcı ve İşlem Bazlı Yetki Modeli

**Belge amacı:** Parazit ERP’de kullanıcıları yalnızca `USER` ve `ADMIN` olarak ayırmak yerine, her kullanıcıya modül ve işlem bazında yetki atanmasını tanımlamak.

## 1. Tasarım kararı

ERP operasyonunda gerçek ihtiyaç, bir kullanıcının ekranı okuyabilmesi ancak kayıt ekleyememesi; başka bir kullanıcının kayıt ekleyebilmesi fakat silememesi; finans sorumlusunun cari hareket girebilmesi; yönetici kullanıcının ise belirli modüllerde güncelleme ve iptal işlemi yapabilmesidir. Bu nedenle **admin paneline erişim** ile **ERP operasyonu yapma yetkisi** birbirinden ayrılmıştır.

`admin` ve `sa` kullanıcı adları sistem yönetimi için ayrılmıştır. Bunlar admin paneline ve tüm operasyon modüllerine erişebilir. Diğer kullanıcıların `YetkiKodu` alanında `ADMIN` veya `SA` yazması admin paneli erişimi vermez. Normal kullanıcıların erişimi yeni kullanıcı-modül işlem izinleri tablosundan yönetilir.

> Temel kural: Menüde bir butonun gizlenmesi yalnızca kullanıcı deneyimidir; asıl güvenlik her yazma route’unda backend izin kontrolü ile sağlanır.

## 2. İzin boyutları

Her kullanıcı için her modülde aşağıdaki altı işlem ayrı ayrı atanabilir.

| İşlem | Uygulamadaki karşılığı |
|---|---|
| **Görüntüle** | Liste, detay ve salt-okuma ekranlarına erişim |
| **Ekle** | Yeni cari, hareket, fatura, sipariş, stok veya iletişim kaydı oluşturma |
| **Güncelle** | Mevcut kaydı düzenleme, hareketi düzeltme veya taslağı değiştirme |
| **Sil** | Silme, pasife alma veya evrakı iptal etme |
| **Export** | CSV, Excel, Word, TXT, e-posta veya diğer rapor çıktıları |
| **Rapor** | Rapor, icmal, özet ve ilgili iş akışı ekranları |

Bir kullanıcı-modül satırında `Görüntüle` kapatılırsa backend yazma izinlerini de etkisiz kabul eder. Yeni veya mevcut bir atamada `Ekle`, `Güncelle` ya da `Sil` işaretlenirse ekran kolaylığı için `Görüntüle` otomatik işaretlenir. Bu kural yalnızca kullanıcı arayüzünde değil, backend servisinde de uygulanır.

## 3. Modül sözlüğü

| Modül kodu | Kapsam |
|---|---|
| `CARI` | Cari kartlar, adresler, iletişim bilgileri ve cari kart işlemleri |
| `CARI_HAREKET` | Fatura, tahsilat, tediye, çek, senet ve diğer cari hareketler |
| `FATURA` | Alış, satış ve hizmet faturaları |
| `STOK` | Stok kartı, varyant ve barkod işlemleri |
| `SIPARIS` | Alınan ve verilen siparişler |
| `FASON` | Fason operasyon ekranları |
| `URETIM` | Üretim kontrol ekranları |
| `MAILDESK` | Firma iletişimi, kontak ve e-posta taslakları |
| `RAPOR` | Rapor ekranları |
| `AYARLAR` | Uygulama ayar ekranları |

## 4. Veritabanı kurulumu

Migration dosyası `migrations/014_kullanici_islem_yetkileri.sql` konumundadır. MariaDB veya MySQL üzerinde proje veritabanına bağlanılarak bir kez çalıştırılmalıdır.

```bash
mysql -u KULLANICI -p parazit_erp < migrations/014_kullanici_islem_yetkileri.sql
```

Migration mevcut `Tbl_900_Kullanicilar.YetkiKodu` alanını silmez. İzin satırı bulunmayan eski kullanıcılar için uygulama, mevcut rol fallback davranışını sürdürür. Bir kullanıcı ve modül için aktif izin satırı oluşturulduğunda o satır kesin karar olur; eski `YetkiKodu` artık o modül satırını genişletemez.

Tablo, kullanıcı başına ve modül başına tek satır olacak şekilde benzersiz anahtar içerir. `AktifMi=0` olan bir satır aktif izin sayılmaz. Güncelleyen kullanıcı ve tarih alanları denetim amacıyla tutulur.

## 5. Admin panelinden izin atama

Gerçek sistem yöneticisi `admin` veya `sa` hesabıyla `/admin/users` ekranına girer. Kullanıcı satırındaki **İzinler** bağlantısı veya admin sidebar’daki **Kullanıcı İzinleri** bağlantısı açılır. Önce normal kullanıcı seçilir; daha sonra her modül için checkbox’lar işaretlenir ve **Değişiklikleri Kaydet** düğmesine basılır.

`admin` ve `sa` sistem hesapları kullanıcı izin atama listesinde görünmez. Bu hesaplar işlem bazlı izin tablosuna bağlanmadan sistem yöneticisi olarak değerlendirilir. Böylece yanlışlıkla sistem yöneticisinin operasyon yetkisinin kapatılması veya admin panelinin kilitlenmesi önlenir.

Atama ekranı iki farklı davranışı açıkça ayırır:

| Kullanım | Sonuç |
|---|---|
| Yalnızca Görüntüle | Liste ve detay açılır; yazma butonları görünmez ve backend yazmayı reddeder |
| Görüntüle + Ekle | Yeni kayıt akışı açılır; güncelleme ve silme kapalı kalır |
| Görüntüle + Güncelle | Mevcut kayıt düzenlenebilir; yeni kayıt ve silme kapalı kalır |
| Görüntüle + Sil | Pasife alma, iptal veya silme işlemi açılır; ekleme ve güncelleme kapalı kalır |
| Görüntüle + Export | Liste/rapor dışa aktarılabilir; kayıt yazma yetkisi verilmez |
| Görüntüle + Rapor | İlgili rapor ve özet ekranları açılır; operasyon kayıtları değiştirilemez |

## 6. Örnek kullanıcı profilleri

Aşağıdaki profiller rol değil, admin tarafından kullanıcı bazında atanabilecek pratik başlangıç şablonlarıdır.

| Profil | Atanacak temel izinler |
|---|---|
| **Muhasebe görüntüleyici** | `CARI:Görüntüle`, `CARI_HAREKET:Görüntüle`, `FATURA:Görüntüle`, `RAPOR:Görüntüle+Export+Rapor` |
| **Cari kayıt personeli** | `CARI:Görüntüle+Ekle+Güncelle`, `CARI_HAREKET:Görüntüle+Ekle`, `CARI:Export` ihtiyaca göre |
| **Tahsilat/ödeme personeli** | `CARI_HAREKET:Görüntüle+Ekle+Güncelle`; `Sil` yalnızca yönetici onayıyla |
| **Fatura personeli** | `CARI:Görüntüle`, `FATURA:Görüntüle+Ekle+Güncelle`; `Sil` kapalı |
| **Stok personeli** | `STOK:Görüntüle+Ekle+Güncelle`; `Sil` kapalı veya sorumluya atanmış |
| **Rapor kullanıcısı** | Gerekli modüllerde `Görüntüle`, `Export`, `Rapor`; tüm yazma izinleri kapalı |
| **Operasyon yöneticisi** | Sorumlu olduğu modüllerde `Görüntüle+Ekle+Güncelle`; `Sil` sadece kontrollü modüllerde |

## 7. Backend ve arayüz güvenliği

Yetki kontrolü `services/permission_service.py` içindeki merkezi servis ve `shared.helpers.requires_permission` decorator’ı üzerinden yapılır. Cari kart, cari hareket, fatura, stok, sipariş, fason, üretim, Mail Desk, rapor ve ayarlar route’ları modül/işlem koduyla korunur.

Kullanıcı arayüzü de backend kararıyla eşleştirilmiştir. Örneğin Cari kart listesinde yalnızca `Güncelle` izni olan kullanıcı Düzenle butonunu, yalnızca `Sil` izni olan kullanıcı Pasife Al butonunu görür. Cari hareketlerde Tekli/Toplu Giriş, Düzenle ve Evrakı İptal Et işlemleri ayrı bayraklara bağlıdır. Stok varyant ve barkod üretme formu `STOK:Ekle` izni olmadan gösterilmez.

Admin izin güncelleme API’si yalnızca `admin`/`sa` hesabına açıktır, admin CSRF koruması altındadır, modül ve işlem kodlarını allowlist ile doğrular ve veritabanı güncellemesini tek kullanıcı-modül satırı için atomik yapar. İzin cache’i güncelleme sonrasında temizlenir; böylece yeni kararın sonraki istekte uygulanması sağlanır.

## 8. Geçiş ve güvenli devreye alma

Migration uygulanmadan önce mevcut kullanıcıların erişimi bozulmaz; uygulama test ortamında sınırlı rol fallback’i, üretimde ise bağlantı ve migration hatalarında fail-closed davranış kullanır. Migration sonrasında normal kullanıcılar için açıkça izin satırı atanması önerilir. İlk geçişte her kullanıcıya önce `Görüntüle` verilmesi, yazma izinlerinin modül sorumlularıyla birlikte tek tek açılması daha güvenlidir.

Üretime almadan önce aşağıdaki kontrol listesi tamamlanmalıdır.

| Kontrol | Beklenen sonuç |
|---|---|
| Migration çalıştırıldı | `Tbl_900_KullaniciYetki` tablosu mevcut |
| Admin ile izin ekranı açıldı | Normal kullanıcı listesi ve tüm modüller görünür |
| Read-only test hesabı ile giriş yapıldı | Liste/detay açılır, yazma butonları görünmez |
| Ekle yetkili test hesabı denendi | Yalnızca yeni kayıt akışı çalışır |
| Güncelle yetkili test hesabı denendi | Yalnızca mevcut kayıt düzenlenir |
| Sil yetkili test hesabı denendi | Yalnızca pasife alma/iptal/silme çalışır |
| Yetkisiz POST doğrudan çağrıldı | Backend 403/redirect ile reddeder |
| İzin değiştirildi | Yeni karar cache beklemeden uygulanır |

## 9. Bilinen sınırlar

Bu sürüm modül ve işlem bazlı yetkilendirmeyi etkinleştirir. Kayıtların departman, şirket, şube veya kullanıcı sahibi bazında satır seviyesinde kısıtlanması ayrıca tasarlanmalıdır. Özellikle çok şirketli veya çok şubeli üretim yapısına geçildiğinde `FirmaID`, `SubeID` ve kayıt sahibi politikaları işlem izinlerinin üzerine eklenmelidir.

Stok modülü halen geçici/erken aşamadadır. Bu nedenle stok için izinler eklenmiş olsa da üretim stok hareketleri, rezervasyon, depo transferi, maliyet ve dönem kapanışı gibi süreçler tamamlanmadan üretim muhasebesinde tam yetkili olarak kullanılmamalıdır.
