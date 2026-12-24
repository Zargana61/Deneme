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
