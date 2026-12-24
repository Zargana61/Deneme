# 014 Migration — MariaDB 1064 Kurulum Notu

## Hata

MariaDB’nin `CREATE TABLE IF NOT EXISTS Tbl_900_KullaniciYetki` yakınında 1064 hatası vermesi, sunucuya gönderilen metinde bu `CREATE TABLE` komutundan hemen önceki komutun kapanmamış olabileceğini gösterir. Örneğin aynı editörde `USE parazit_erp` veya `SET FOREIGN_KEY_CHECKS=0` satırı noktalı virgül olmadan bırakılırsa MariaDB iki komutu tek cümle gibi yorumlar.

Güncellenen `014_kullanici_islem_yetkileri.sql` dosyası yalnızca tek bir `CREATE TABLE IF NOT EXISTS` komutu içerir. `USE`, `SET`, yorum veya önceki migration komutu içermez. Bu nedenle mevcut şeması seçilmiş yeni bir SQL sekmesinde tek başına çalıştırılmalıdır.

## DBeaver ile önerilen uygulama

Önce sol taraftaki bağlantı üzerinde `parazit_erp` şemasını seçin. Ardından yeni bir SQL Editor açın, yalnızca teslim edilen `014_kullanici_islem_yetkileri.sql` dosyasını açın ve **Execute SQL Script** ile dosyanın tamamını çalıştırın. Başka bir dump, `CREATE DATABASE` komutu veya editörde önceki sorgu seçili olmamalıdır.

Dosya içeriğini elle çalıştıracaksanız aşağıdaki tek komutun tamamını seçip çalıştırın:

```sql
CREATE TABLE IF NOT EXISTS `Tbl_900_KullaniciYetki` (
    `KullaniciYetkiID` INT NOT NULL AUTO_INCREMENT,
    `User_Id` INT NOT NULL,
    `ModulKodu` VARCHAR(40) NOT NULL,
    `Goruntule` TINYINT(1) NOT NULL DEFAULT 0,
    `Ekle` TINYINT(1) NOT NULL DEFAULT 0,
    `Guncelle` TINYINT(1) NOT NULL DEFAULT 0,
    `Sil` TINYINT(1) NOT NULL DEFAULT 0,
    `Export` TINYINT(1) NOT NULL DEFAULT 0,
    `Rapor` TINYINT(1) NOT NULL DEFAULT 0,
    `AktifMi` TINYINT(1) NOT NULL DEFAULT 1,
    `GuncelleyenUserId` INT NULL,
    `KayitTarihi` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `GuncellemeTarihi` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`KullaniciYetkiID`),
    UNIQUE KEY `uq_kullanici_modul_yetki` (`User_Id`, `ModulKodu`),
    KEY `ix_kullanici_yetki_user_active` (`User_Id`, `AktifMi`),
    KEY `ix_kullanici_yetki_modul` (`ModulKodu`),
    CONSTRAINT `fk_kullanici_yetki_user`
        FOREIGN KEY (`User_Id`) REFERENCES `Tbl_900_Kullanicilar` (`User_Id`),
    CONSTRAINT `fk_kullanici_yetki_updated_by`
        FOREIGN KEY (`GuncelleyenUserId`) REFERENCES `Tbl_900_Kullanicilar` (`User_Id`)
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## mysql/MariaDB terminal uygulaması

Şema adını komut satırında açıkça vererek çalıştırın:

```bash
mysql -u KULLANICI -p -D parazit_erp < migrations/014_kullanici_islem_yetkileri.sql
```

Kullanıcı yetkileri tablosu oluştu mu diye kontrol edin:

```sql
SHOW TABLES LIKE 'Tbl_900_KullaniciYetki';
DESCRIBE Tbl_900_KullaniciYetki;
```

## Ön koşul

`Tbl_900_Kullanicilar` tablosu ve `User_Id` alanı migration’dan önce mevcut olmalıdır. Kullanıcının yüklediği `Untitled.sql` içinde bu tablo 649–666. satırlar arasında, `User_Id INT(11) NOT NULL AUTO_INCREMENT` olarak tanımlıdır. Dolayısıyla önce ana sistem dump’ı, sonra 014 migration çalıştırılmalıdır.

## Başarılı kurulumdan sonra

Admin hesabıyla `/admin/user-permissions` ekranını açın. Normal bir kullanıcı seçin ve önce yalnızca `CARI:Görüntüle` iznini verin. Kullanıcıyla giriş yapıldığında liste/detay ekranı açılmalı, Ekle/Güncelle/Sil butonları görünmemeli ve doğrudan yetkisiz POST denemesi backend tarafından reddedilmelidir.
