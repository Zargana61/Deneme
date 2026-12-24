-- Cari Profesyonelleştirme Migration
-- MariaDB/MySQL uyumludur; generated column kullanmaz.
-- Bu dosya parazit_erp veritabanı seçiliyken bir kez çalıştırılmalıdır.

-- ADD COLUMN IF NOT EXISTS bazı SQL istemcilerinde her satırı ayrı çalıştırırken
-- mevcut kolonlar için duplicate column uyarısı üretebilir. Bilgi şeması kontrolü
-- ile her kolon yalnızca eksikse eklenir; mevcut kolonlar korunur.
SET @cari_prof_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'vergiMukellefiMi') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN vergiMukellefiMi TINYINT(1) NOT NULL DEFAULT 1',
    'SELECT 1'
);
PREPARE cari_prof_stmt FROM @cari_prof_sql;
EXECUTE cari_prof_stmt;
DEALLOCATE PREPARE cari_prof_stmt;

SET @cari_prof_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'vergiStatusu') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN vergiStatusu VARCHAR(50) NULL',
    'SELECT 1'
);
PREPARE cari_prof_stmt FROM @cari_prof_sql;
EXECUTE cari_prof_stmt;
DEALLOCATE PREPARE cari_prof_stmt;

SET @cari_prof_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'kdvIstisnaMi') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN kdvIstisnaMi TINYINT(1) NOT NULL DEFAULT 0',
    'SELECT 1'
);
PREPARE cari_prof_stmt FROM @cari_prof_sql;
EXECUTE cari_prof_stmt;
DEALLOCATE PREPARE cari_prof_stmt;

SET @cari_prof_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'kdvIstisnaKodu') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN kdvIstisnaKodu VARCHAR(30) NULL',
    'SELECT 1'
);
PREPARE cari_prof_stmt FROM @cari_prof_sql;
EXECUTE cari_prof_stmt;
DEALLOCATE PREPARE cari_prof_stmt;

SET @cari_prof_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'tevkifatMi') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN tevkifatMi TINYINT(1) NOT NULL DEFAULT 0',
    'SELECT 1'
);
PREPARE cari_prof_stmt FROM @cari_prof_sql;
EXECUTE cari_prof_stmt;
DEALLOCATE PREPARE cari_prof_stmt;

SET @cari_prof_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'tevkifatKodu') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN tevkifatKodu VARCHAR(30) NULL',
    'SELECT 1'
);
PREPARE cari_prof_stmt FROM @cari_prof_sql;
EXECUTE cari_prof_stmt;
DEALLOCATE PREPARE cari_prof_stmt;

SET @cari_prof_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = 'Tbl_100_Cari'
       AND COLUMN_NAME = 'sonDegisiklikNedeni') = 0,
    'ALTER TABLE Tbl_100_Cari ADD COLUMN sonDegisiklikNedeni VARCHAR(500) NULL',
    'SELECT 1'
);
PREPARE cari_prof_stmt FROM @cari_prof_sql;
EXECUTE cari_prof_stmt;
DEALLOCATE PREPARE cari_prof_stmt;

CREATE TABLE IF NOT EXISTS Tbl_100_CariVersiyon (
    cariVersiyonID BIGINT NOT NULL AUTO_INCREMENT,
    cariID INT NOT NULL,
    versiyonNo INT NOT NULL,
    gecerlilikBaslangic DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    gecerlilikBitis DATETIME NULL,
    degisiklikNedeni VARCHAR(500) NULL,
    snapshotJSON LONGTEXT NOT NULL,
    olusturanKullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (cariVersiyonID),
    UNIQUE KEY uq_cari_versiyon (cariID, versiyonNo),
    KEY ix_cari_versiyon_tarih (cariID, gecerlilikBaslangic),
    CONSTRAINT fk_cari_versiyon_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_100_CariDegisiklikLog (
    degisiklikID BIGINT NOT NULL AUTO_INCREMENT,
    cariID INT NOT NULL,
    cariVersiyonID BIGINT NULL,
    islemTipi VARCHAR(30) NOT NULL,
    degisiklikNedeni VARCHAR(500) NULL,
    eskiDegerlerJSON LONGTEXT NULL,
    yeniDegerlerJSON LONGTEXT NULL,
    kullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (degisiklikID),
    KEY ix_cari_log_tarih (cariID, olusturmaTarihi),
    KEY ix_cari_log_versiyon (cariVersiyonID),
    CONSTRAINT fk_cari_log_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_cari_log_versiyon
        FOREIGN KEY (cariVersiyonID) REFERENCES Tbl_100_CariVersiyon (cariVersiyonID)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_900_CariBelgeSnapshot (
    snapshotID BIGINT NOT NULL AUTO_INCREMENT,
    cariID INT NOT NULL,
    belgeTipi VARCHAR(40) NOT NULL,
    belgeID VARCHAR(100) NOT NULL,
    belgeNo VARCHAR(100) NULL,
    belgeTarihi DATE NULL,
    cariKod VARCHAR(100) NULL,
    cariUnvan VARCHAR(255) NULL,
    sahisMi TINYINT(1) NULL,
    vergiDairesi VARCHAR(100) NULL,
    vergiNo VARCHAR(50) NULL,
    vergiStatusu VARCHAR(50) NULL,
    adresDetay VARCHAR(255) NULL,
    il VARCHAR(60) NULL,
    ilce VARCHAR(60) NULL,
    pk VARCHAR(8) NULL,
    ulkeID INT NULL,
    dovizCinsi VARCHAR(10) NULL,
    odemeTipID INT NULL,
    odemeSekliID INT NULL,
    vadeGunu INT NULL,
    eFaturaMusterisiMi TINYINT(1) NULL,
    eFaturaEtiketi VARCHAR(100) NULL,
    kdvIstisnaMi TINYINT(1) NULL,
    kdvIstisnaKodu VARCHAR(30) NULL,
    tevkifatMi TINYINT(1) NULL,
    tevkifatKodu VARCHAR(30) NULL,
    snapshotJSON LONGTEXT NOT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (snapshotID),
    UNIQUE KEY uq_belge_snapshot (belgeTipi, belgeID),
    KEY ix_snapshot_cari_tarih (cariID, belgeTarihi),
    CONSTRAINT fk_snapshot_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Mevcut cari kayıtlarına ilk versiyon, uygulama açılışındaki servis tarafından
-- snapshotJSON ile oluşturulur. Migration mevcut veriyi değiştirmez.
