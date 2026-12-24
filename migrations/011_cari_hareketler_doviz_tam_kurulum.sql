-- Parazit ERP tek dosyalık cari hareket + döviz kurulum migrationı
-- Menü kaydı en sonda çalışır; menü hatası çekirdek cari/döviz tablolarını durdurmaz.
-- ===== 003_cari_professional.sql =====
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
-- ===== 009_cari_hareketler.sql: core tables =====
-- Cari Hareketler modülü
-- Başlık + belgeye bağlı satırlar yapısı kullanılır. Stok tarafı geçici olduğu için
-- stokID/stokKodu alanları nullable tutulmuş, stok tablosuna zorunlu FK verilmemiştir.
USE parazit_erp;

CREATE TABLE IF NOT EXISTS Tbl_300_CariHareket (
    hareketID BIGINT NOT NULL AUTO_INCREMENT,
    cariID INT NOT NULL,
    hareketTarihi DATE NOT NULL,
    belgeTipi VARCHAR(40) NOT NULL,
    belgeNo VARCHAR(100) NULL,
    belgeID VARCHAR(100) NULL,
    borcAlacak CHAR(1) NOT NULL DEFAULT 'B',
    tutar DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    dovizCinsi VARCHAR(10) NOT NULL DEFAULT 'TRY',
    kur DECIMAL(18,6) NOT NULL DEFAULT 1.000000,
    yerelTutar DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    vadeTarihi DATE NULL,
    durum VARCHAR(30) NOT NULL DEFAULT 'BEKLEMEDE',
    aciklama VARCHAR(1000) NULL,
    detayJSON LONGTEXT NULL,
    belgeOzetJSON LONGTEXT NULL,
    snapshotID BIGINT NULL,
    olusturanKullaniciID INT NULL,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    guncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (hareketID),
    KEY ix_cari_hareket_cari_tarih (cariID, hareketTarihi, hareketID),
    KEY ix_cari_hareket_tip (belgeTipi, hareketTarihi),
    KEY ix_cari_hareket_belge (belgeTipi, belgeNo),
    KEY ix_cari_hareket_snapshot (snapshotID),
    CONSTRAINT fk_cari_hareket_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_cari_hareket_snapshot
        FOREIGN KEY (snapshotID) REFERENCES Tbl_900_CariBelgeSnapshot (snapshotID)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Tbl_301_CariHareketSatir (
    hareketSatirID BIGINT NOT NULL AUTO_INCREMENT,
    hareketID BIGINT NOT NULL,
    satirNo INT NOT NULL DEFAULT 1,
    stokID BIGINT NULL,
    stokKodu VARCHAR(100) NULL,
    urunHizmetAdi VARCHAR(255) NOT NULL,
    aciklama VARCHAR(500) NULL,
    miktar DECIMAL(18,4) NOT NULL DEFAULT 1.0000,
    birim VARCHAR(30) NULL,
    birimFiyat DECIMAL(18,4) NOT NULL DEFAULT 0.0000,
    iskontoOrani DECIMAL(8,4) NOT NULL DEFAULT 0.0000,
    iskontoTutari DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    kdvOrani DECIMAL(8,4) NOT NULL DEFAULT 0.0000,
    kdvTutari DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    araToplam DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    satirToplami DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (hareketSatirID),
    KEY ix_cari_hareket_satir_hareket (hareketID, satirNo),
    CONSTRAINT fk_cari_hareket_satir_hareket
        FOREIGN KEY (hareketID) REFERENCES Tbl_300_CariHareket (hareketID)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
-- ===== 010_doviz_ve_belge_tipleri.sql =====
-- Cari belge tipleri + TCMB günlük döviz kurları
-- 009_cari_hareketler.sql dosyasından sonra çalıştırılmalıdır.
USE parazit_erp;

CREATE TABLE IF NOT EXISTS Tbl_125_DovizTipi (
    dovizKodu VARCHAR(10) NOT NULL,
    dovizSembol VARCHAR(10) NOT NULL,
    dovizAdi VARCHAR(100) NOT NULL,
    PRIMARY KEY (dovizKodu)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO Tbl_125_DovizTipi (dovizKodu, dovizSembol, dovizAdi)
VALUES
    ('TRY', '₺', 'Türk Lirası'),
    ('USD', '$', 'Amerikan Doları'),
    ('EUR', '€', 'Euro'),
    ('GBP', '£', 'İngiliz Sterlini')
ON DUPLICATE KEY UPDATE
    dovizSembol=VALUES(dovizSembol), dovizAdi=VALUES(dovizAdi);

CREATE TABLE IF NOT EXISTS Tbl_302_CariBelgeTipi (
    belgeTipiID INT NOT NULL AUTO_INCREMENT,
    belgeKodu VARCHAR(60) NOT NULL,
    belgeAdi VARCHAR(150) NOT NULL,
    belgeAilesi VARCHAR(30) NOT NULL,
    formKodu VARCHAR(30) NOT NULL,
    bakiyeEtkisi VARCHAR(10) NOT NULL DEFAULT 'BORC',
    varsayilanYonu CHAR(1) NOT NULL DEFAULT 'B',
    aktifMi TINYINT(1) NOT NULL DEFAULT 0,
    menuGrubu VARCHAR(50) NOT NULL,
    aciklama VARCHAR(500) NULL,
    siraNo INT NOT NULL DEFAULT 100,
    PRIMARY KEY (belgeTipiID),
    UNIQUE KEY uq_cari_belge_tipi_kodu (belgeKodu),
    KEY ix_cari_belge_tipi_aktif (aktifMi, menuGrubu, siraNo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO Tbl_302_CariBelgeTipi
    (belgeKodu, belgeAdi, belgeAilesi, formKodu, bakiyeEtkisi, varsayilanYonu, aktifMi, menuGrubu, siraNo)
VALUES
    ('SATIS_FATURA', 'Toptan Satış Faturası', 'FATURA', 'FATURA', 'BORC', 'B', 1, 'Satış ve Pazarlama', 10),
    ('ALIS_FATURA', 'Alım Faturası', 'FATURA', 'FATURA', 'ALACAK', 'A', 1, 'Satın Alma', 20),
    ('SATILAN_HIZMET_FATURA', 'Satılan Hizmet Faturası', 'FATURA', 'FATURA', 'BORC', 'B', 1, 'Satış ve Pazarlama', 30),
    ('ALINAN_HIZMET_FATURA', 'Alınan Hizmet Faturası', 'FATURA', 'FATURA', 'ALACAK', 'A', 1, 'Satın Alma', 40),
    ('NAKIT_TAHSILAT', 'Nakit Tahsilat Makbuzu', 'TAHSILAT', 'TAHSILAT', 'ALACAK', 'A', 1, 'Tahsilat', 50),
    ('POS_TAHSILAT', 'Kredi Kartı Tahsilat Fişi (POS)', 'TAHSILAT', 'TAHSILAT', 'ALACAK', 'A', 1, 'Tahsilat', 60),
    ('BANKA_TAHSILAT', 'Banka Havale / EFT Tahsilat Fişi', 'TAHSILAT', 'TAHSILAT', 'ALACAK', 'A', 1, 'Tahsilat', 70),
    ('NAKIT_TEDIYE', 'Nakit Tediye Makbuzu', 'TEDIYE', 'TEDIYE', 'BORC', 'B', 1, 'Tediye / Ödeme', 80),
    ('BANKA_TEDIYE', 'Banka Havale / EFT Tediye Fişi', 'TEDIYE', 'TEDIYE', 'BORC', 'B', 1, 'Tediye / Ödeme', 90),
    ('KREDI_FINANSMAN', 'Kredi / Finansman Hareketi', 'KREDI', 'KREDI', 'BORC', 'B', 1, 'Finansman', 95),
    ('PROFORMA', 'Proforma Fatura', 'FATURA', 'FATURA', 'YOK', 'B', 0, 'Satış ve Pazarlama', 100),
    ('E_FATURA', 'e-Fatura', 'FATURA', 'FATURA', 'BORC', 'B', 0, 'Satış ve Pazarlama', 110),
    ('E_ARSIV_FATURA', 'e-Arşiv Fatura', 'FATURA', 'FATURA', 'BORC', 'B', 0, 'Satış ve Pazarlama', 120),
    ('IHRACAT_FATURA', 'İhracat Faturası', 'FATURA', 'FATURA', 'BORC', 'B', 0, 'Satış ve Pazarlama', 130),
    ('FIYAT_FARKI_SATIS', 'Fiyat Farkı Faturası (Satış)', 'FATURA', 'FATURA', 'BORC', 'B', 0, 'Satış ve Pazarlama', 140),
    ('KUR_FARKI_SATIS', 'Kur Farkı Faturası (Satış)', 'FATURA', 'FATURA', 'BORC', 'B', 0, 'Satış ve Pazarlama', 150),
    ('ITHALAT_FATURA', 'İthalat Faturası / İthalat Kapanış Fişi', 'FATURA', 'FATURA', 'ALACAK', 'A', 0, 'Satın Alma', 160),
    ('MUSTAHSIL', 'Müstahsil Makbuzu', 'FATURA', 'FATURA', 'ALACAK', 'A', 0, 'Satın Alma', 170),
    ('GIDER_PUSULASI', 'Gider Pusulası', 'FATURA', 'FATURA', 'ALACAK', 'A', 0, 'Satın Alma', 180),
    ('SMM', 'Serbest Meslek Makbuzu (SMM)', 'FATURA', 'FATURA', 'ALACAK', 'A', 0, 'Satın Alma', 190),
    ('FIYAT_FARKI_ALIM', 'Fiyat Farkı Faturası (Alım)', 'FATURA', 'FATURA', 'ALACAK', 'A', 0, 'Satın Alma', 200),
    ('KUR_FARKI_ALIM', 'Kur Farkı Faturası (Alım)', 'FATURA', 'FATURA', 'ALACAK', 'A', 0, 'Satın Alma', 210),
    ('SATIS_IADE', 'Satış İade Faturası', 'FATURA', 'FATURA', 'ALACAK', 'A', 0, 'İadeler', 220),
    ('ALIM_IADE', 'Alım İade Faturası', 'FATURA', 'FATURA', 'BORC', 'B', 0, 'İadeler', 230),
    ('MUSTERI_CEK_GIRIS', 'Müşteri Çek Giriş Bordrosu', 'CEK', 'CEK', 'ALACAK', 'A', 1, 'Tahsilat', 240),
    ('MUSTERI_SENET_GIRIS', 'Müşteri Senet Giriş Bordrosu', 'SENET', 'SENET', 'ALACAK', 'A', 1, 'Tahsilat', 250),
    ('MAIL_ORDER', 'Gelen Mail Order Fişi', 'TAHSILAT', 'TAHSILAT', 'ALACAK', 'A', 0, 'Tahsilat', 260),
    ('KRIPTO_TAHSILAT', 'Kripto / Alternatif Ödeme Fişi', 'TAHSILAT', 'TAHSILAT', 'ALACAK', 'A', 0, 'Tahsilat', 270),
    ('FIRMA_CIKIS_CEK', 'Firma Çıkış Çeki Bordrosu', 'CEK', 'CEK', 'BORC', 'B', 0, 'Tediye / Ödeme', 280),
    ('FIRMA_CIKIS_SENET', 'Firma Çıkış Senedi Bordrosu', 'SENET', 'SENET', 'BORC', 'B', 0, 'Tediye / Ödeme', 290),
    ('CIRO_CEK', 'Ciro Edilen Çek Bordrosu', 'CEK', 'CEK', 'BORC', 'B', 0, 'Tediye / Ödeme', 300),
    ('CIRO_SENET', 'Ciro Edilen Senet Bordrosu', 'SENET', 'SENET', 'BORC', 'B', 0, 'Tediye / Ödeme', 310),
    ('KREDI_KARTI_ODEME', 'Kredi Kartı Ödeme Fişi', 'TEDIYE', 'TEDIYE', 'BORC', 'B', 0, 'Tediye / Ödeme', 320),
    ('GIDER_FISI', 'Gider Fişi / Kasadan Ödeme', 'TEDIYE', 'TEDIYE', 'BORC', 'B', 0, 'Tediye / Ödeme', 330),
    ('CARI_VIRMAN', 'Cari Virman Fişi', 'MAHSUP', 'MAHSUP', 'YOK', 'B', 0, 'Mahsup ve Düzeltme', 340),
    ('CARI_BORC_DEKONTU', 'Cari Borç Dekontu', 'MAHSUP', 'MAHSUP', 'BORC', 'B', 0, 'Mahsup ve Düzeltme', 350),
    ('CARI_ALACAK_DEKONTU', 'Cari Alacak Dekontu', 'MAHSUP', 'MAHSUP', 'ALACAK', 'A', 0, 'Mahsup ve Düzeltme', 360),
    ('ACILIS_DEVIR', 'Açılış / Devir Fişi', 'DEVIR', 'DEVIR', 'YOK', 'B', 0, 'Mahsup ve Düzeltme', 370),
    ('KUR_FARKI_VIRMAN', 'Kur Farkı Virman / Düzeltme Fişi', 'MAHSUP', 'MAHSUP', 'YOK', 'B', 0, 'Mahsup ve Düzeltme', 380),
    ('MUKTEBIL_MAHSUP', 'Mütekabil Mahsup Fişi', 'MAHSUP', 'MAHSUP', 'YOK', 'B', 0, 'Mahsup ve Düzeltme', 390),
    ('KARSILIKSIZ_CEK', 'Karşılıksız Çek İade Bordrosu', 'CEK', 'CEK', 'BORC', 'B', 0, 'Risk ve Takip', 400),
    ('PROTESTOLU_SENET', 'Protestolu Senet İade Bordrosu', 'SENET', 'SENET', 'BORC', 'B', 0, 'Risk ve Takip', 410),
    ('ICRA_TAKIP', 'İcra / Yasal Takip Fişi', 'MAHSUP', 'MAHSUP', 'YOK', 'B', 0, 'Risk ve Takip', 420)
ON DUPLICATE KEY UPDATE
    belgeAdi=VALUES(belgeAdi), belgeAilesi=VALUES(belgeAilesi), formKodu=VALUES(formKodu),
    bakiyeEtkisi=VALUES(bakiyeEtkisi), varsayilanYonu=VALUES(varsayilanYonu),
    menuGrubu=VALUES(menuGrubu), siraNo=VALUES(siraNo);

CREATE TABLE IF NOT EXISTS Tbl_126_DovizKur (
    kurID BIGINT NOT NULL AUTO_INCREMENT,
    kurTarihi DATE NOT NULL,
    dovizKodu VARCHAR(10) NOT NULL,
    dovizAdi VARCHAR(100) NULL,
    birim DECIMAL(18,6) NOT NULL DEFAULT 1.000000,
    forexAlis DECIMAL(18,8) NULL,
    forexSatis DECIMAL(18,8) NULL,
    efektifAlis DECIMAL(18,8) NULL,
    efektifSatis DECIMAL(18,8) NULL,
    parite DECIMAL(18,8) NULL,
    kaynak VARCHAR(30) NOT NULL DEFAULT 'TCMB',
    kaynakUrl VARCHAR(255) NULL,
    cekilmeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    hamVeri LONGTEXT NULL,
    PRIMARY KEY (kurID),
    UNIQUE KEY uq_doviz_kur_tarih (kurTarihi, dovizKodu),
    KEY ix_doviz_kur_kod_tarih (dovizKodu, kurTarihi)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- MySQL ve MariaDB uyumluluğu için kolon/index varlığı bilgi şemasından kontrol edilir.
SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND COLUMN_NAME='belgeAltTipi')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD COLUMN belgeAltTipi VARCHAR(60) NULL AFTER belgeTipi',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND COLUMN_NAME='kurTarihi')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD COLUMN kurTarihi DATE NULL AFTER dovizCinsi',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND COLUMN_NAME='kurTuru')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD COLUMN kurTuru VARCHAR(30) NOT NULL DEFAULT ''FOREX_SELLING'' AFTER kurTarihi',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND COLUMN_NAME='kurBirim')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD COLUMN kurBirim DECIMAL(18,6) NOT NULL DEFAULT 1.000000 AFTER kur',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND COLUMN_NAME='tutarTL')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD COLUMN tutarTL DECIMAL(18,2) NOT NULL DEFAULT 0.00 AFTER yerelTutar',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND COLUMN_NAME='kurID')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD COLUMN kurID BIGINT NULL AFTER tutarTL',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.COLUMNS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND COLUMN_NAME='bakiyeEtkisi')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD COLUMN bakiyeEtkisi VARCHAR(10) NOT NULL DEFAULT ''BORC'' AFTER borcAlacak',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = IF(
    (SELECT COUNT(*) FROM information_schema.STATISTICS
     WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Tbl_300_CariHareket' AND INDEX_NAME='ix_cari_hareket_kur')=0,
    'ALTER TABLE Tbl_300_CariHareket ADD KEY ix_cari_hareket_kur (kurID, kurTarihi)',
    'SELECT 1'
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Eski hareketlerin kur snapshot ve bakiye etkisi alanlarını doldur.
UPDATE Tbl_300_CariHareket
SET kurTarihi=COALESCE(kurTarihi, hareketTarihi),
    kurTuru=CASE WHEN dovizCinsi='TRY' THEN 'TRY' ELSE COALESCE(NULLIF(kurTuru, ''), 'FOREX_SELLING') END,
    kurBirim=COALESCE(NULLIF(kurBirim, 0), 1),
    tutarTL=COALESCE(NULLIF(tutarTL, 0), yerelTutar),
    bakiyeEtkisi=CASE WHEN borcAlacak='A' THEN 'ALACAK' ELSE 'BORC' END;
-- ===== 009_cari_hareketler.sql: menu =====
-- Dinamik sidebar için Cari/Firmalar altında idempotent alt menü.
SET @cari_hareket_parent_id = (
    SELECT MenuID
    FROM Tbl_900_Menu
    WHERE (LOWER(MenuAdi) IN ('cari', 'firmalar') OR LOWER(MenuUrl) IN ('/cari', '/cari/'))
      AND (ParentMenuID IS NULL OR ParentMenuID = 0)
    ORDER BY MenuSirasi, MenuID
    LIMIT 1
);

SET @cari_hareket_next_order = (
    SELECT COALESCE(MAX(MenuSirasi), 0) + 1
    FROM Tbl_900_Menu
    WHERE ParentMenuID = @cari_hareket_parent_id
);

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT
    @cari_hareket_parent_id,
    'Cari Hareketler',
    'CARI_HAREKETLER',
    '/cari/hareketler/',
    'fa-solid fa-arrows-rotate',
    @cari_hareket_next_order,
    1,
    CURRENT_TIMESTAMP
WHERE @cari_hareket_parent_id IS NOT NULL
  AND NOT EXISTS (
      SELECT 1 FROM Tbl_900_Menu
      WHERE MenuKodu = 'CARI_HAREKETLER'
         OR MenuUrl IN ('/cari/hareketler', '/cari/hareketler/')
         OR MenuAdi = 'Cari Hareketler'
  );

-- Eski/yanlış URL ile oluşmuş Cari Hareketler kaydını düzelt.
UPDATE Tbl_900_Menu
SET ParentMenuID = COALESCE(ParentMenuID, @cari_hareket_parent_id),
    MenuKodu = 'CARI_HAREKETLER',
    MenuUrl = '/cari/hareketler/',
    MenuIcon = 'fa-solid fa-arrows-rotate',
    AktifMi = 1
WHERE MenuAdi = 'Cari Hareketler';
