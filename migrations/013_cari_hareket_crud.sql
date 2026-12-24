-- Cari hareket düzenleme, satır yenileme, soft-delete ve audit migrationı
-- MariaDB/MySQL uyumludur; mevcut verileri silmez.
USE parazit_erp;

ALTER TABLE Tbl_300_CariHareket ADD COLUMN IF NOT EXISTS aktifMi TINYINT(1) NOT NULL DEFAULT 1;
ALTER TABLE Tbl_300_CariHareket ADD COLUMN IF NOT EXISTS silinmeTarihi DATETIME NULL;
ALTER TABLE Tbl_300_CariHareket ADD COLUMN IF NOT EXISTS silenKullaniciID INT NULL;

CREATE TABLE IF NOT EXISTS Tbl_303_CariHareketAudit (
    auditID BIGINT NOT NULL AUTO_INCREMENT,
    hareketID BIGINT NOT NULL,
    islemTuru VARCHAR(20) NOT NULL,
    oncekiJSON LONGTEXT NULL,
    sonrakiJSON LONGTEXT NULL,
    aciklama VARCHAR(500) NULL,
    kullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (auditID),
    KEY ix_hareket_audit_hareket (hareketID, olusturmaTarihi),
    KEY ix_hareket_audit_islem (islemTuru, olusturmaTarihi)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

UPDATE Tbl_300_CariHareket SET aktifMi=1 WHERE aktifMi IS NULL;

SELECT 'Cari hareket CRUD ve audit migrationı tamamlandı' AS mesaj;
