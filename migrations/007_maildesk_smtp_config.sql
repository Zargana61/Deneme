-- Parazit Mail Desk SMTP provider configuration
-- MariaDB 12.x uyumlu, idempotent migration.
USE parazit_erp;

CREATE TABLE IF NOT EXISTS Tbl_900_MailProviderConfig (
    mailConfigID INT NOT NULL AUTO_INCREMENT,
    providerCode VARCHAR(30) NOT NULL DEFAULT 'SMTP',
    profilAdi VARCHAR(120) NOT NULL DEFAULT 'Varsayılan SMTP',
    host VARCHAR(255) NULL,
    port SMALLINT UNSIGNED NOT NULL DEFAULT 587,
    securityMode VARCHAR(20) NOT NULL DEFAULT 'STARTTLS',
    username VARCHAR(320) NULL,
    senderAddress VARCHAR(320) NULL,
    senderName VARCHAR(255) NULL,
    replyTo VARCHAR(320) NULL,
    encryptedSecret LONGTEXT NULL,
    secretVersion INT NOT NULL DEFAULT 1,
    aktifMi TINYINT(1) NOT NULL DEFAULT 1,
    sonTestDurumu VARCHAR(20) NULL,
    sonTestTarihi DATETIME NULL,
    sonTestMesaji VARCHAR(500) NULL,
    sonGuncelleyenKullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    guncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (mailConfigID),
    KEY ix_mail_provider_active (aktifMi, providerCode),
    KEY ix_mail_provider_test (sonTestDurumu, sonTestTarihi)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Başlangıçta boş profil bırakılır. Uygulama, kayıt yoksa MAIL_* ortam değişkenleriyle
-- geriye dönük uyumlu şekilde çalışır; Admin Dashboard ilk kayıtta profil oluşturur.
