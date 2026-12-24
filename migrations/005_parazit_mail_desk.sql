-- Parazit Mail Desk temel veri modeli
-- Veritabanı adınız farklıysa aşağıdaki USE satırını kendi şema adınızla değiştirin.
USE parazit_erp;

-- MariaDB 12.x uyumlu, standart InnoDB sütunları kullanır.
-- Uygulama sırası: 002_cari_adres.sql, 003_cari_professional.sql,
-- 004_cari_quality_workflow.sql, ardından bu migration.
-- Mesaj klasörleri: DRAFT, OUTBOX, SENT, FAILED, ARCHIVED.
-- Alıcı türleri: TO, CC, BCC.

CREATE TABLE IF NOT EXISTS Tbl_112_CariYetkiliRol (
    yetkiliRolKodu VARCHAR(50) NOT NULL,
    yetkiliRolAdi VARCHAR(120) NOT NULL,
    aktifMi TINYINT(1) NOT NULL DEFAULT 1,
    PRIMARY KEY (yetkiliRolKodu),
    UNIQUE KEY uq_cari_yetkili_rol_adi (yetkiliRolAdi)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO Tbl_112_CariYetkiliRol (yetkiliRolKodu, yetkiliRolAdi, aktifMi)
SELECT 'FINANCE', 'Muhasebe / Finans', 1
WHERE NOT EXISTS (SELECT 1 FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu = 'FINANCE');
INSERT INTO Tbl_112_CariYetkiliRol (yetkiliRolKodu, yetkiliRolAdi, aktifMi)
SELECT 'PURCHASING', 'Satın Alma', 1
WHERE NOT EXISTS (SELECT 1 FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu = 'PURCHASING');
INSERT INTO Tbl_112_CariYetkiliRol (yetkiliRolKodu, yetkiliRolAdi, aktifMi)
SELECT 'MANAGEMENT', 'Yönetim', 1
WHERE NOT EXISTS (SELECT 1 FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu = 'MANAGEMENT');
INSERT INTO Tbl_112_CariYetkiliRol (yetkiliRolKodu, yetkiliRolAdi, aktifMi)
SELECT 'WAREHOUSE', 'Depo / Sevkiyat', 1
WHERE NOT EXISTS (SELECT 1 FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu = 'WAREHOUSE');
INSERT INTO Tbl_112_CariYetkiliRol (yetkiliRolKodu, yetkiliRolAdi, aktifMi)
SELECT 'EINVOICE', 'E-Fatura / E-Arşiv', 1
WHERE NOT EXISTS (SELECT 1 FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu = 'EINVOICE');
INSERT INTO Tbl_112_CariYetkiliRol (yetkiliRolKodu, yetkiliRolAdi, aktifMi)
SELECT 'CONTRACT', 'Sözleşme / Hukuk', 1
WHERE NOT EXISTS (SELECT 1 FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu = 'CONTRACT');
INSERT INTO Tbl_112_CariYetkiliRol (yetkiliRolKodu, yetkiliRolAdi, aktifMi)
SELECT 'OTHER', 'Diğer', 1
WHERE NOT EXISTS (SELECT 1 FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu = 'OTHER');

CREATE TABLE IF NOT EXISTS Tbl_104_CariYetkili (
    yetkiliID INT NOT NULL AUTO_INCREMENT,
    cariID INT NOT NULL,
    ad VARCHAR(100) NOT NULL,
    soyad VARCHAR(100) NULL,
    unvan VARCHAR(150) NULL,
    departman VARCHAR(100) NULL,
    yetkiliRolKodu VARCHAR(50) NULL,
    aktifMi TINYINT(1) NOT NULL DEFAULT 1,
    notlar TEXT NULL,
    olusturanKullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    guncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (yetkiliID),
    KEY ix_yetkili_cari_aktif (cariID, aktifMi),
    KEY ix_yetkili_rol (yetkiliRolKodu),
    CONSTRAINT fk_yetkili_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_yetkili_rol
        FOREIGN KEY (yetkiliRolKodu) REFERENCES Tbl_112_CariYetkiliRol (yetkiliRolKodu)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_105_CariYetkiliIletisim (
    yetkiliIletisimID INT NOT NULL AUTO_INCREMENT,
    yetkiliID INT NOT NULL,
    kanalTipi VARCHAR(30) NOT NULL,
    kanalDegeri VARCHAR(320) NOT NULL,
    etiket VARCHAR(100) NULL,
    birincilMi TINYINT(1) NOT NULL DEFAULT 0,
    dogrulandiMi TINYINT(1) NOT NULL DEFAULT 0,
    dogrulamaTarihi DATETIME NULL,
    aktifMi TINYINT(1) NOT NULL DEFAULT 1,
    olusturanKullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    guncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (yetkiliIletisimID),
    UNIQUE KEY uq_yetkili_kanal (yetkiliID, kanalTipi, kanalDegeri),
    KEY ix_yetkili_iletisim_aktif (yetkiliID, aktifMi),
    KEY ix_yetkili_kanal_tipi (kanalTipi),
    CONSTRAINT fk_yetkili_iletisim_yetkili
        FOREIGN KEY (yetkiliID) REFERENCES Tbl_104_CariYetkili (yetkiliID)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_106_CariPaylasimTercihi (
    paylasimTercihiID INT NOT NULL AUTO_INCREMENT,
    yetkiliID INT NOT NULL,
    yetkiliIletisimID INT NOT NULL,
    belgeKategorisi VARCHAR(40) NOT NULL,
    gonderilebilirMi TINYINT(1) NOT NULL DEFAULT 1,
    otomatikMi TINYINT(1) NOT NULL DEFAULT 0,
    izinDurumu VARCHAR(20) NOT NULL DEFAULT 'BEKLEMEDE',
    izinKaynak VARCHAR(80) NULL,
    izinTarihi DATETIME NULL,
    retTarihi DATETIME NULL,
    notlar VARCHAR(500) NULL,
    olusturanKullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    guncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (paylasimTercihiID),
    UNIQUE KEY uq_paylasim_tercihi (yetkiliID, yetkiliIletisimID, belgeKategorisi),
    KEY ix_paylasim_kategori (belgeKategorisi, gonderilebilirMi, otomatikMi),
    CONSTRAINT fk_paylasim_yetkili
        FOREIGN KEY (yetkiliID) REFERENCES Tbl_104_CariYetkili (yetkiliID)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_paylasim_iletisim
        FOREIGN KEY (yetkiliIletisimID) REFERENCES Tbl_105_CariYetkiliIletisim (yetkiliIletisimID)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_110_CariDosya (
    dosyaID BIGINT NOT NULL AUTO_INCREMENT,
    cariID INT NULL,
    yukleyenKullaniciID INT NULL,
    gorunenDosyaAdi VARCHAR(255) NOT NULL,
    storageKey VARCHAR(500) NOT NULL,
    mimeType VARCHAR(150) NOT NULL,
    byteSize BIGINT NOT NULL DEFAULT 0,
    sha256 CHAR(64) NULL,
    dosyaKategorisi VARCHAR(40) NULL,
    guvenlikDurumu VARCHAR(20) NOT NULL DEFAULT 'BEKLEMEDE',
    guvenlikMesaji VARCHAR(500) NULL,
    aktifMi TINYINT(1) NOT NULL DEFAULT 1,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (dosyaID),
    UNIQUE KEY uq_cari_dosya_storage (storageKey),
    KEY ix_cari_dosya (cariID, aktifMi),
    KEY ix_cari_dosya_guvenlik (guvenlikDurumu),
    CONSTRAINT fk_cari_dosya_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_106_CariMesaj (
    mesajID BIGINT NOT NULL AUTO_INCREMENT,
    cariID INT NULL,
    konusmaKodu VARCHAR(160) NULL,
    klasor VARCHAR(20) NOT NULL DEFAULT 'DRAFT',
    durum VARCHAR(30) NOT NULL DEFAULT 'DRAFT',
    konu VARCHAR(500) NULL,
    govdeHTML MEDIUMTEXT NULL,
    govdeText MEDIUMTEXT NULL,
    gonderenKullaniciID INT NULL,
    saglayiciKodu VARCHAR(40) NULL,
    providerMessageID VARCHAR(255) NULL,
    internetMessageID VARCHAR(500) NULL,
    denemeSayisi INT NOT NULL DEFAULT 0,
    sonHataMesaji VARCHAR(1000) NULL,
    sonHataTarihi DATETIME NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    guncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    gonderimTarihi DATETIME NULL,
    PRIMARY KEY (mesajID),
    KEY ix_mesaj_cari_klasor (cariID, klasor, guncellemeTarihi),
    KEY ix_mesaj_durum (durum, guncellemeTarihi),
    KEY ix_mesaj_konusma (konusmaKodu),
    UNIQUE KEY uq_mesaj_provider (saglayiciKodu, providerMessageID),
    CONSTRAINT fk_mesaj_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_107_CariMesajAlici (
    mesajAliciID BIGINT NOT NULL AUTO_INCREMENT,
    mesajID BIGINT NOT NULL,
    yetkiliID INT NULL,
    yetkiliIletisimID INT NULL,
    aliciTipi VARCHAR(5) NOT NULL DEFAULT 'TO',
    aliciAdresSnapshot VARCHAR(320) NOT NULL,
    aliciAdSnapshot VARCHAR(255) NULL,
    izinKontrolSonucu VARCHAR(30) NULL,
    teslimatDurumu VARCHAR(30) NULL,
    providerRecipientID VARCHAR(255) NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (mesajAliciID),
    KEY ix_mesaj_alici_mesaj (mesajID, aliciTipi),
    KEY ix_mesaj_alici_yetkili (yetkiliID),
    CONSTRAINT fk_mesaj_alici_mesaj
        FOREIGN KEY (mesajID) REFERENCES Tbl_106_CariMesaj (mesajID)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_mesaj_alici_yetkili
        FOREIGN KEY (yetkiliID) REFERENCES Tbl_104_CariYetkili (yetkiliID)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_mesaj_alici_iletisim
        FOREIGN KEY (yetkiliIletisimID) REFERENCES Tbl_105_CariYetkiliIletisim (yetkiliIletisimID)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_108_CariMesajEk (
    mesajEkID BIGINT NOT NULL AUTO_INCREMENT,
    mesajID BIGINT NOT NULL,
    ekTipi VARCHAR(20) NOT NULL DEFAULT 'DOSYA',
    dosyaID BIGINT NULL,
    belgeTipi VARCHAR(50) NULL,
    belgeID BIGINT NULL,
    snapshotID BIGINT NULL,
    gorunenDosyaAdi VARCHAR(255) NOT NULL,
    mimeType VARCHAR(150) NULL,
    byteSize BIGINT NOT NULL DEFAULT 0,
    sha256 CHAR(64) NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (mesajEkID),
    KEY ix_mesaj_ek_mesaj (mesajID),
    KEY ix_mesaj_ek_belge (belgeTipi, belgeID),
    CONSTRAINT fk_mesaj_ek_mesaj
        FOREIGN KEY (mesajID) REFERENCES Tbl_106_CariMesaj (mesajID)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_mesaj_ek_dosya
        FOREIGN KEY (dosyaID) REFERENCES Tbl_110_CariDosya (dosyaID)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_109_CariGonderimDenemesi (
    gonderimDenemesiID BIGINT NOT NULL AUTO_INCREMENT,
    mesajID BIGINT NOT NULL,
    denemeNo INT NOT NULL,
    saglayiciKodu VARCHAR(40) NULL,
    durum VARCHAR(30) NOT NULL,
    providerResponse VARCHAR(2000) NULL,
    hataMesaji VARCHAR(1000) NULL,
    baslangicTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    bitisTarihi DATETIME NULL,
    PRIMARY KEY (gonderimDenemesiID),
    UNIQUE KEY uq_mesaj_deneme (mesajID, denemeNo),
    KEY ix_gonderim_durum (durum, baslangicTarihi),
    CONSTRAINT fk_gonderim_deneme_mesaj
        FOREIGN KEY (mesajID) REFERENCES Tbl_106_CariMesaj (mesajID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_111_CariMesajAudit (
    mesajAuditID BIGINT NOT NULL AUTO_INCREMENT,
    mesajID BIGINT NOT NULL,
    islemTipi VARCHAR(30) NOT NULL,
    eskiDegerlerJSON LONGTEXT NULL,
    yeniDegerlerJSON LONGTEXT NULL,
    degisiklikNedeni VARCHAR(500) NULL,
    kullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (mesajAuditID),
    KEY ix_mesaj_audit (mesajID, olusturmaTarihi),
    CONSTRAINT fk_mesaj_audit_mesaj
        FOREIGN KEY (mesajID) REFERENCES Tbl_106_CariMesaj (mesajID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
