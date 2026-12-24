# Untitled.sql — Kullanıcı ve Yetki Şeması İncelemesi

## İncelenen kaynak

İnceleme, kullanıcı tarafından yüklenen `/home/ubuntu/upload/Untitled.sql` dosyası üzerinden yapılmıştır. Dosya dolu ve okunabilir durumdadır; veritabanı adı `parazit_erp`, karakter seti `utf8mb4` olarak tanımlanmıştır.

## Gerçek kullanıcı tablosu

`Untitled.sql` içinde `Tbl_900_Kullanicilar` tablosu 649–666. satırlar arasında tanımlıdır. Birincil anahtar `User_Id INT(11) NOT NULL AUTO_INCREMENT` alanıdır. Kullanıcı adı `KullaniciAdi` alanında benzersizdir. Mevcut `YetkiKodu` alanı `VARCHAR(20) DEFAULT 'USER'` değerine sahiptir. Kullanıcı tablosunda ayrıca `Aktifmi`, `DepartmanID`, başarısız giriş ve kilit alanları bulunmaktadır.

| Kontrol | Untitled.sql sonucu | 014 migration uyumu |
|---|---|---|
| Kullanıcı tablosu | `Tbl_900_Kullanicilar` | Uyumlu |
| Kullanıcı PK | `User_Id INT(11)` | `User_Id INT` ile uyumlu |
| Eski rol alanı | `YetkiKodu VARCHAR(20)` | Korunuyor, fallback olarak kullanılıyor |
| Departman alanı | `DepartmanID INT(11)` | Mevcut rol/departman yapısı korunuyor |
| Motor | InnoDB | Foreign key için uyumlu |
| Karakter seti | utf8mb4 | Yeni tablo utf8mb4 ile oluşturuluyor |

## Mevcut yetki tabloları

Dump içinde iki eski yetki yaklaşımı vardır. `Tbl_900_PermissionMatrix` 712–727. satırlar arasında bulunur ve `DepartmanID` üzerinden departman bazlı izin saklar. `Tbl_900_YetkiMatrix` 750–756. satırlar arasında bulunur ve `RolKodu`, `ModulAdi`, `IslemTipi` alanlarını içerir; ancak kullanıcıya doğrudan bağlanan `User_Id` alanı yoktur.

Bu iki tablo, bir kullanıcının örneğin yalnızca `CARI_HAREKET:Ekle` veya `CARI:Güncelle` yetkisini doğrudan ve bağımsız atamak için yeterli değildir. Departman veya rol üzerinden dolaylı yetki verirler; aynı departmandaki kullanıcıları birbirinden ayırmak mümkün değildir. Bu nedenle mevcut tabloları değiştirmek yerine kullanıcıya doğrudan bağlı ayrı bir tablo oluşturmak doğru karardır.

| Mevcut tablo | Yetki seviyesi | Neden tek başına yeterli değil |
|---|---|---|
| `Tbl_900_PermissionMatrix` | Departman + modül + işlem bayrakları | Aynı departmandaki kullanıcılar ayrılamaz |
| `Tbl_900_YetkiMatrix` | Rol + modül + işlem adı | `User_Id` bağı yok; kullanıcıya özel CRUD atanamaz |
| `Tbl_900_Kullanicilar` | Kullanıcı + eski `YetkiKodu` | Tek bir genel rol alanı CRUD ayrımı yapamaz |
| `Tbl_900_KullaniciYetki` | Kullanıcı + modül + altı işlem bayrağı | İstenen kullanıcı bazlı model; yeni migration ile eklenir |

## Cari hareket tablolarıyla ilişki kontrolü

Dump içinde cari hareket ana tablosu `Tbl_300_CariHareket` 436–474. satırlar arasında, satır tablosu `Tbl_301_CariHareketSatir` 476–497. satırlar arasında ve hareket audit tablosu `Tbl_303_CariHareketAudit` 516–528. satırlar arasında tanımlıdır. Bu tabloların kullanıcı alanları `olusturanKullaniciID` ve `silenKullaniciID` olarak `INT(11)` tipindedir. Yeni kullanıcı yetki tablosundaki `User_Id INT` tipiyle uyumludur.

## Migration kararı

`migrations/014_kullanici_islem_yetkileri.sql` dosyası bu gerçek şemaya uyumludur. Tablo `Tbl_900_Kullanicilar(User_Id)` alanına iki foreign key ile bağlanır: atanan kullanıcı ve atamayı yapan yönetici. `(User_Id, ModulKodu)` benzersiz anahtarı, aynı kullanıcı-modül için birden fazla çelişkili satır oluşmasını engeller.

Migration mevcut `Tbl_900_PermissionMatrix`, `Tbl_900_YetkiMatrix` veya `Tbl_900_Kullanicilar.YetkiKodu` yapılarını silmez ve değiştirmez. Bu, mevcut kurulumun geri dönüşünü kolaylaştırır. Yeni tabloda aktif satır varsa o kullanıcı-modül için kesin karar yeni satırdaki bayraklardır; aktif satır yoksa uygulama eski fallback davranışını kullanır.

## Uygulanacak sonuç

Aşağıdaki komut gerçek dump’taki tablo adları ve anahtar tipleriyle uyumludur:

```bash
mysql -u KULLANICI -p parazit_erp < migrations/014_kullanici_islem_yetkileri.sql
```

Komut, mevcut sistem tablolarını silmeden yalnızca `Tbl_900_KullaniciYetki` tablosunu ekler. Uygulama sonrasında admin hesabıyla kullanıcı izin ekranı açılmalı ve önce bir test kullanıcısına yalnızca `CARI:Görüntüle` atanarak backend reddi doğrulanmalıdır.

## Sonuç

Sistem tabloları incelendiğinde önceki karar doğrulanmıştır: **mevcut dump kullanıcı bazlı CRUD yetkisi için yeni tabloya ihtiyaç duyuyor**. `014_kullanici_islem_yetkileri.sql` yanlış bir tabloya foreign key vermemekte; `Tbl_900_Kullanicilar.User_Id INT(11)` ile uyumlu, mevcut yetki tablolarını bozmayan ve istenen kullanıcı bazlı işlem atamasını sağlayan doğru ek migration’dır.
