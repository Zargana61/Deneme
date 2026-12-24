# SA ve ADMIN Yetki Mimarisi

## Amaç

Parazit ERP’de `ADMIN` günlük kullanıcı ve operasyon yönetimini yürütür. `SA` (Sistem Yöneticisi) ise sistem rolleri, kullanıcı işlem izinleri, kritik yapılandırma ve yüksek riskli işlemler üzerinde üst kontroldür.

Aynı giriş ekranı kullanılır. Girişten sonra `YetkiKodu=SA` olan kullanıcı `/sa/` adresindeki Sistem Yöneticisi paneline, `YetkiKodu=ADMIN` olan kullanıcı `/admin/` adresindeki Admin paneline, diğer kullanıcılar `/dashboard` adresindeki ERP paneline yönlendirilir.

## Veritabanı kurulumu

Önce 014 ve 015 migration’ları, daha sonra aşağıdaki migration çalıştırılmalıdır:

```bash
mysql -u KULLANICI -p -D parazit_erp < migrations/016_sa_admin_yetki_matrisi.sql
```

DBeaver kullanılıyorsa `parazit_erp` şeması aktif seçilmeli ve dosyadaki komutlar birlikte script olarak çalıştırılmalıdır. `USE parazit_erp;` satırı tek başına seçilip sonraki sorgu çalıştırılmamalıdır.

Migration şu tabloları oluşturur:

| Tablo | Amaç |
|---|---|
| `Tbl_900_SistemRolu` | SA, ADMIN, MANAGER ve USER sistem rol tanımları |
| `Tbl_900_SistemRoluYetki` | Rol-modül işlem matrisi |
| `Tbl_900_KullaniciRol` | Kullanıcı-rol ataması ve birincil rol |
| `Tbl_900_KritikIslemLog` | Kritik işlem, risk, hedef, eski/yeni değer ve sonuç audit’i |

Mevcut kullanıcıların `Tbl_900_Kullanicilar.YetkiKodu` değerleri yeni `Tbl_900_KullaniciRol` tablosuna aktarılır. Kullanıcı adı `sa` olan mevcut hesap varsa, migration bu hesabı `YetkiKodu=SA` olarak eşler. Parola oluşturulmaz, değiştirilmez ve migration içine yazılmaz.

## İlk SA hesabı

İlk SA hesabı güvenlik nedeniyle migration tarafından varsayılan parola ile oluşturulmaz. Mevcut bir yönetici hesabını SA’ya çevirmek gerekiyorsa, veritabanı yedeği alındıktan sonra yalnızca yetkili bakım oturumunda rolü güncelleyin:

```sql
UPDATE parazit_erp.Tbl_900_Kullanicilar
SET YetkiKodu = 'SA'
WHERE User_Id = 1;

INSERT INTO parazit_erp.Tbl_900_KullaniciRol
    (User_Id, RolKodu, BirincilMi, AktifMi)
VALUES (1, 'SA', 1, 1)
ON DUPLICATE KEY UPDATE BirincilMi=1, AktifMi=1;
```

`User_Id=1` yalnızca örnektir; gerçek SA yapılacak hesabın ID’si kullanılmalıdır. Sonrasında SA parolası güvenli bir kullanıcı güncelleme akışıyla belirlenmeli ve eski oturumlar kapatılmalıdır.

## Panel ayrımı

`/sa/` paneli ayrı layout ve route’lara sahiptir. SA paneli son kritik işlemleri, bekleyen kayıtları ve aktif sistem yöneticilerini gösterir. SA, gerektiğinde `/admin/` paneline kontrollü bağlantıyla geçebilir. Admin sidebar’ındaki **Rol Yönetimi**, **Kullanıcı İzinleri**, **Kritik Olaylar** ve **SA Paneli** bağlantıları yalnızca `YetkiKodu=SA` olan oturumda görünür; ADMIN oturumunda bu menülerin gizli olması güvenlik politikasının beklenen sonucudur.

ADMIN, normal kullanıcı ve operasyon yönetimini sürdürebilir. Ancak ADMIN aşağıdaki işlemleri yapamaz:

- SA veya ADMIN hesabını görüntüleme, düzenleme, pasife alma veya rolünü değiştirme.
- Kullanıcı işlem izinleri matrisini değiştirme.
- Sistem rolü oluşturma, silme, yeniden adlandırma veya toplu rol atama.
- Kritik olayları inceleme/sonuçlandırma.
- Sistem ayarlarını ve veritabanı yedeklerini yönetme.

İşlem yetkileri ve kullanıcı bazlı modül izinleri ayrı kavramlardır. `Tbl_900_KullaniciYetki` satırı varsa kullanıcı bazlı değer kesin karardır. Satır yoksa `Tbl_900_KullaniciRol` ve `Tbl_900_SistemRoluYetki` matrisi değerlendirilir. **USER rolü tek başına hiçbir ERP modülünü açmaz**; kullanıcıya modül erişimi verilmesi için SA’nın Kullanıcı İzinleri ekranında ilgili modülün `Goruntule` yetkisini açması veya yetkili bir operasyon rolünü rol matrisiyle ataması gerekir. Yetki değişikliğinden sonra kullanıcı oturumdan çıkıp tekrar giriş yapmalıdır.

## Kritik audit

Kritik işlemler değişiklikten önce `BEKLIYOR` durumunda `Tbl_900_KritikIslemLog` kaydı açar. İşlem başarıyla tamamlanırsa `TAMAMLANDI`, hata olursa `HATA` durumuna geçirilir. Kayıt; işlemi isteyen kullanıcıyı, hedefi, risk seviyesini, IP adresini, eski/yeni değer snapshot’larını ve sonucu taşır.

Web üzerinden otomatik yedek geri yükleme uygulanmaz. Geri yükleme veri kaybı riski taşıdığı için bakım penceresinde, SA onayı ve doğrulanmış yedek ile kontrollü olarak yapılmalıdır. Yedek oluşturma, indirme ve silme route’ları ayrı ayrı korunmalıdır; mevcut uygulamada oluşturma ve silme kritik SA işlemi olarak audit edilir.

## SA parolası belirleme

SA hesabının parolasını düz metin SQL ile değiştirmeyin. Projede bulunan yardımcı script parola sorusunu terminalde gizli olarak alır, Werkzeug `scrypt` hash’i üretir, `Tbl_900_Kullanicilar.Sifre` alanını günceller ve hesabın `YetkiKodu` değerini `SA` olarak eşitler. Parola ekrana yazılmaz veya dosyaya kaydedilmez.

Fedora’da proje sanal ortamını açtıktan sonra şu komutu çalıştırın:

```bash
cd ~/parazit_erp
source venv/bin/activate
python tools/set_sa_password.py --username sa
```

Script iki kez parola ister. Parola en az 16 karakter, büyük harf, küçük harf, rakam ve özel karakter içermelidir. Ekrandaki `sa` hesabı User_Id `8` ise bu hesap güncellenir; User_Id sabit kodlanmamıştır. Hesap adı farklıysa `--username` değeri değiştirilir. Parola mesaj, SQL veya shell geçmişine yazılmamalıdır.

## Doğrulama sorguları

```sql
SELECT User_Id, KullaniciAdi, YetkiKodu, Aktifmi
FROM parazit_erp.Tbl_900_Kullanicilar
ORDER BY User_Id;

SELECT User_Id, RolKodu, BirincilMi, AktifMi
FROM parazit_erp.Tbl_900_KullaniciRol
ORDER BY User_Id, RolKodu;

SELECT KritikLogID, IslemKodu, RiskSeviyesi, Durum,
       TalepEdenUserID, HedefUserID, TalepTarihi, SonucTarihi
FROM parazit_erp.Tbl_900_KritikIslemLog
ORDER BY KritikLogID DESC;
```

## Test senaryosu

SA hesabıyla giriş yapıldığında `/sa/` açılmalı, ADMIN hesabıyla giriş yapıldığında `/admin/` açılmalıdır. ADMIN hesabı `/sa/` adresine gittiğinde `/admin/` dashboard’una dönmelidir. Normal kullanıcı kritik admin route’larına girememelidir. ADMIN’in rol atama, kullanıcı işlem izni, kritik olay ve yedek mutation endpoint’leri `403` döndürmelidir. SA’nın normal admin dashboard’una ve ERP dashboard’una kontrollü bağlantıları çalışmalıdır.
