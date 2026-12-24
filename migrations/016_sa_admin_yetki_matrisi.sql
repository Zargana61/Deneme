USE parazit_erp;

CREATE TABLE IF NOT EXISTS Tbl_900_SistemRolu (
    RolID INT NOT NULL AUTO_INCREMENT,
    RolKodu VARCHAR(30) NOT NULL,
    RolAdi VARCHAR(100) NOT NULL,
    Aciklama VARCHAR(500) DEFAULT NULL,
    SistemRolu TINYINT(1) NOT NULL DEFAULT 0,
    KritikYonetici TINYINT(1) NOT NULL DEFAULT 0,
    AktifMi TINYINT(1) NOT NULL DEFAULT 1,
    KayitTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    GuncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (RolID),
    UNIQUE KEY uq_sistem_rol_kodu (RolKodu),
    KEY ix_sistem_rol_aktif (AktifMi, SistemRolu, KritikYonetici)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_900_SistemRoluYetki (
    RolYetkiID BIGINT NOT NULL AUTO_INCREMENT,
    RolKodu VARCHAR(30) NOT NULL,
    ModulKodu VARCHAR(50) NOT NULL,
    Goruntule TINYINT(1) NOT NULL DEFAULT 0,
    Ekle TINYINT(1) NOT NULL DEFAULT 0,
    Guncelle TINYINT(1) NOT NULL DEFAULT 0,
    Sil TINYINT(1) NOT NULL DEFAULT 0,
    Export TINYINT(1) NOT NULL DEFAULT 0,
    Rapor TINYINT(1) NOT NULL DEFAULT 0,
    AktifMi TINYINT(1) NOT NULL DEFAULT 1,
    KayitTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    GuncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (RolYetkiID),
    UNIQUE KEY uq_sistem_rol_modul (RolKodu, ModulKodu),
    KEY ix_sistem_rol_yetki_modul (ModulKodu, AktifMi),
    CONSTRAINT fk_sistem_rol_yetki_rol FOREIGN KEY (RolKodu)
        REFERENCES Tbl_900_SistemRolu (RolKodu)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_900_KullaniciRol (
    KullaniciRolID BIGINT NOT NULL AUTO_INCREMENT,
    User_Id INT NOT NULL,
    RolKodu VARCHAR(30) NOT NULL,
    BirincilMi TINYINT(1) NOT NULL DEFAULT 1,
    AktifMi TINYINT(1) NOT NULL DEFAULT 1,
    AtayanUserID INT DEFAULT NULL,
    KayitTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    GuncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (KullaniciRolID),
    UNIQUE KEY uq_kullanici_rol (User_Id, RolKodu),
    KEY ix_kullanici_rol_aktif (User_Id, AktifMi, BirincilMi),
    CONSTRAINT fk_kullanici_rol_user FOREIGN KEY (User_Id)
        REFERENCES Tbl_900_Kullanicilar (User_Id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_kullanici_rol_role FOREIGN KEY (RolKodu)
        REFERENCES Tbl_900_SistemRolu (RolKodu)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_kullanici_rol_assigned_by FOREIGN KEY (AtayanUserID)
        REFERENCES Tbl_900_Kullanicilar (User_Id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_900_KritikIslemLog (
    KritikLogID BIGINT NOT NULL AUTO_INCREMENT,
    IslemKodu VARCHAR(80) NOT NULL,
    IslemAdi VARCHAR(150) NOT NULL,
    RiskSeviyesi VARCHAR(20) NOT NULL DEFAULT 'YUKSEK',
    Durum VARCHAR(20) NOT NULL DEFAULT 'TAMAMLANDI',
    TalepEdenUserID INT NOT NULL,
    HedefUserID INT DEFAULT NULL,
    HedefTipi VARCHAR(60) DEFAULT NULL,
    HedefID VARCHAR(100) DEFAULT NULL,
    EskiDegerlerJSON LONGTEXT DEFAULT NULL,
    YeniDegerlerJSON LONGTEXT DEFAULT NULL,
    OnaylayanUserID INT DEFAULT NULL,
    OnayNotu VARCHAR(1000) DEFAULT NULL,
    IPAdres VARCHAR(45) DEFAULT NULL,
    SessionID VARCHAR(100) DEFAULT NULL,
    TalepTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    SonucTarihi DATETIME DEFAULT NULL,
    PRIMARY KEY (KritikLogID),
    KEY ix_kritik_log_tarih (TalepTarihi, KritikLogID),
    KEY ix_kritik_log_islem (IslemKodu, Durum),
    KEY ix_kritik_log_talep (TalepEdenUserID, TalepTarihi),
    KEY ix_kritik_log_hedef (HedefTipi, HedefID),
    CONSTRAINT fk_kritik_log_requester FOREIGN KEY (TalepEdenUserID)
        REFERENCES Tbl_900_Kullanicilar (User_Id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_kritik_log_target_user FOREIGN KEY (HedefUserID)
        REFERENCES Tbl_900_Kullanicilar (User_Id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_kritik_log_approver FOREIGN KEY (OnaylayanUserID)
        REFERENCES Tbl_900_Kullanicilar (User_Id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO Tbl_900_SistemRolu
    (RolKodu, RolAdi, Aciklama, SistemRolu, KritikYonetici, AktifMi)
VALUES
    ('SA', 'Sistem Yöneticisi', 'Sistem, güvenlik, rol politikası ve kritik işlemlerin üst yöneticisi.', 1, 1, 1),
    ('ADMIN', 'Admin', 'Günlük kullanıcı ve operasyon yönetimi; SA hesabı ve kritik güvenlik ayarları hariç.', 1, 0, 1),
    ('MANAGER', 'Yönetici', 'Sınırlı operasyon ve onay işlemleri.', 0, 0, 1),
    ('USER', 'Kullanıcı', 'Kullanıcı bazlı modül ve işlem izinleri.', 0, 0, 1)
ON DUPLICATE KEY UPDATE
    RolAdi = VALUES(RolAdi),
    Aciklama = VALUES(Aciklama),
    SistemRolu = VALUES(SistemRolu),
    KritikYonetici = VALUES(KritikYonetici),
    AktifMi = VALUES(AktifMi);

UPDATE Tbl_900_Kullanicilar
SET YetkiKodu = 'SA'
WHERE LOWER(TRIM(KullaniciAdi)) = 'sa';

INSERT INTO Tbl_900_KullaniciRol
    (User_Id, RolKodu, BirincilMi, AktifMi, AtayanUserID)
SELECT u.User_Id, r.RolKodu, 1, 1, NULL
FROM Tbl_900_Kullanicilar u
JOIN Tbl_900_SistemRolu r ON r.RolKodu = UPPER(TRIM(u.YetkiKodu))
WHERE u.YetkiKodu IS NOT NULL
  AND TRIM(u.YetkiKodu) <> ''
ON DUPLICATE KEY UPDATE
    BirincilMi = 1,
    AktifMi = 1;

INSERT INTO Tbl_900_SistemRoluYetki
    (RolKodu, ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor, AktifMi)
SELECT 'SA', ModulKodu, 1, 1, 1, 1, 1, 1, 1
FROM Tbl_900_KullaniciYetki
GROUP BY ModulKodu
ON DUPLICATE KEY UPDATE
    Goruntule = 1,
    Ekle = 1,
    Guncelle = 1,
    Sil = 1,
    Export = 1,
    Rapor = 1,
    AktifMi = 1;

INSERT INTO Tbl_900_SistemRoluYetki
    (RolKodu, ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor, AktifMi)
SELECT 'ADMIN', ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor, 1
FROM Tbl_900_KullaniciYetki
GROUP BY ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor
ON DUPLICATE KEY UPDATE
    Goruntule = VALUES(Goruntule),
    Ekle = VALUES(Ekle),
    Guncelle = VALUES(Guncelle),
    Sil = VALUES(Sil),
    Export = VALUES(Export),
    Rapor = VALUES(Rapor),
    AktifMi = 1;

ALTER TABLE Tbl_900_AuditLog
    ADD COLUMN IF NOT EXISTS RiskSeviyesi VARCHAR(20) NOT NULL DEFAULT 'NORMAL',
    ADD COLUMN IF NOT EXISTS Sonuc VARCHAR(20) NOT NULL DEFAULT 'BASARILI',
    ADD COLUMN IF NOT EXISTS EskiDegerlerJSON LONGTEXT DEFAULT NULL,
    ADD COLUMN IF NOT EXISTS YeniDegerlerJSON LONGTEXT DEFAULT NULL,
    ADD COLUMN IF NOT EXISTS OnaylayanUserID INT DEFAULT NULL,
    ADD COLUMN IF NOT EXISTS KritikLogID BIGINT DEFAULT NULL;
