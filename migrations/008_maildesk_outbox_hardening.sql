-- Parazit Mail Desk outbox worker hardening
-- MariaDB 12.x uyumlu, idempotent migration.
USE parazit_erp;

SET @outbox_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_106_CariMesaj'
       AND COLUMN_NAME = 'claimToken') = 0,
    'ALTER TABLE Tbl_106_CariMesaj ADD COLUMN claimToken VARCHAR(80) NULL',
    'SELECT 1'
);
PREPARE outbox_stmt FROM @outbox_sql;
EXECUTE outbox_stmt;
DEALLOCATE PREPARE outbox_stmt;

SET @outbox_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_106_CariMesaj'
       AND COLUMN_NAME = 'claimWorkerID') = 0,
    'ALTER TABLE Tbl_106_CariMesaj ADD COLUMN claimWorkerID VARCHAR(160) NULL',
    'SELECT 1'
);
PREPARE outbox_stmt FROM @outbox_sql;
EXECUTE outbox_stmt;
DEALLOCATE PREPARE outbox_stmt;

SET @outbox_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_106_CariMesaj'
       AND COLUMN_NAME = 'claimBaslangicTarihi') = 0,
    'ALTER TABLE Tbl_106_CariMesaj ADD COLUMN claimBaslangicTarihi DATETIME NULL',
    'SELECT 1'
);
PREPARE outbox_stmt FROM @outbox_sql;
EXECUTE outbox_stmt;
DEALLOCATE PREPARE outbox_stmt;

SET @outbox_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_106_CariMesaj'
       AND COLUMN_NAME = 'nextAttemptAt') = 0,
    'ALTER TABLE Tbl_106_CariMesaj ADD COLUMN nextAttemptAt DATETIME NULL',
    'SELECT 1'
);
PREPARE outbox_stmt FROM @outbox_sql;
EXECUTE outbox_stmt;
DEALLOCATE PREPARE outbox_stmt;

SET @outbox_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_106_CariMesaj'
       AND COLUMN_NAME = 'lastAttemptAt') = 0,
    'ALTER TABLE Tbl_106_CariMesaj ADD COLUMN lastAttemptAt DATETIME NULL',
    'SELECT 1'
);
PREPARE outbox_stmt FROM @outbox_sql;
EXECUTE outbox_stmt;
DEALLOCATE PREPARE outbox_stmt;

SET @outbox_sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS
     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Tbl_106_CariMesaj'
       AND INDEX_NAME = 'ix_mail_outbox_claim') = 0,
    'ALTER TABLE Tbl_106_CariMesaj ADD KEY ix_mail_outbox_claim (klasor, durum, nextAttemptAt, claimBaslangicTarihi)',
    'SELECT 1'
);
PREPARE outbox_stmt FROM @outbox_sql;
EXECUTE outbox_stmt;
DEALLOCATE PREPARE outbox_stmt;
