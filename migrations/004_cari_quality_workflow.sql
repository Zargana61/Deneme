-- Cari kalite ve workflow migration
-- MariaDB 12.x uyumlu; mevcut cari kayıtlarını silmez ve generated column kullanmaz.

SET @cari_quality_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'birlesmeDurumu') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN birlesmeDurumu VARCHAR(20) NOT NULL DEFAULT ''AKTIF''',
    'SELECT 1'
);
PREPARE cari_quality_stmt FROM @cari_quality_sql;
EXECUTE cari_quality_stmt;
DEALLOCATE PREPARE cari_quality_stmt;

SET @cari_quality_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'birlesmeHedefCariID') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN birlesmeHedefCariID INT NULL',
    'SELECT 1'
);
PREPARE cari_quality_stmt FROM @cari_quality_sql;
EXECUTE cari_quality_stmt;
DEALLOCATE PREPARE cari_quality_stmt;

SET @cari_quality_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'birlesmeTarihi') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN birlesmeTarihi DATETIME NULL',
    'SELECT 1'
);
PREPARE cari_quality_stmt FROM @cari_quality_sql;
EXECUTE cari_quality_stmt;
DEALLOCATE PREPARE cari_quality_stmt;

SET @cari_quality_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'birlesmeNedeni') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN birlesmeNedeni VARCHAR(500) NULL',
    'SELECT 1'
);
PREPARE cari_quality_stmt FROM @cari_quality_sql;
EXECUTE cari_quality_stmt;
DEALLOCATE PREPARE cari_quality_stmt;

CREATE TABLE IF NOT EXISTS Tbl_100_CariBirlesmeTalep (
    talepID BIGINT NOT NULL AUTO_INCREMENT,
    kaynakCariID INT NOT NULL,
    hedefCariID INT NOT NULL,
    durum VARCHAR(20) NOT NULL DEFAULT 'BEKLEMEDE',
    talepNedeni VARCHAR(500) NOT NULL,
    talepEdenKullaniciID INT NULL,
    talepTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    kararVerenKullaniciID INT NULL,
    kararTarihi DATETIME NULL,
    kararNotu VARCHAR(500) NULL,
    PRIMARY KEY (talepID),
    KEY ix_birlestirme_kaynak (kaynakCariID, durum),
    KEY ix_birlestirme_hedef (hedefCariID, durum),
    CONSTRAINT fk_birlestirme_kaynak
        FOREIGN KEY (kaynakCariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_birlestirme_hedef
        FOREIGN KEY (hedefCariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_100_CariKrediOnay (
    krediOnayID BIGINT NOT NULL AUTO_INCREMENT,
    cariID INT NOT NULL,
    mevcutRiskLimiti DECIMAL(18,2) NULL,
    talepRiskLimiti DECIMAL(18,2) NOT NULL,
    mevcutVadeGunu INT NULL,
    talepVadeGunu INT NULL,
    durum VARCHAR(20) NOT NULL DEFAULT 'BEKLEMEDE',
    talepNedeni VARCHAR(500) NOT NULL,
    talepEdenKullaniciID INT NULL,
    talepTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    kararVerenKullaniciID INT NULL,
    kararTarihi DATETIME NULL,
    kararNotu VARCHAR(500) NULL,
    PRIMARY KEY (krediOnayID),
    KEY ix_kredi_onay_cari (cariID, durum, talepTarihi),
    CONSTRAINT fk_kredi_onay_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
