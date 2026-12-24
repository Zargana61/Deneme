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
