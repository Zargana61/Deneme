-- KDV tanımları
-- Mevcut cari/stok tablolarına dokunmaz; yalnızca açıkça istenen yeni tabloyu oluşturur.
USE parazit_erp;

CREATE TABLE IF NOT EXISTS Tbl_900_KdvTanimlari (
    KdvID INT NOT NULL AUTO_INCREMENT,
    KdvKodu VARCHAR(30) NOT NULL,
    KdvOrani DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    AktifMi TINYINT(1) NOT NULL DEFAULT 1,
    SiraNo INT NOT NULL DEFAULT 1,
    OlusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (KdvID),
    UNIQUE KEY uq_900_kdv_kodu (KdvKodu),
    KEY ix_900_kdv_aktif_sira (AktifMi, SiraNo, KdvOrani)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 021 daha önce KdvAdi ile çalıştırıldıysa gereksiz alanı kaldırır.
SET @drop_kdv_adi_sql = (
    SELECT IF(
        COUNT(*) > 0,
        'ALTER TABLE Tbl_900_KdvTanimlari DROP COLUMN KdvAdi',
        'SELECT 1'
    )
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'Tbl_900_KdvTanimlari'
      AND COLUMN_NAME = 'KdvAdi'
);
PREPARE drop_kdv_adi_stmt FROM @drop_kdv_adi_sql;
EXECUTE drop_kdv_adi_stmt;
DEALLOCATE PREPARE drop_kdv_adi_stmt;

-- Önceki 021 sürümü oranı dört hane oluşturduysa KDV oranını iki haneye indirir.
ALTER TABLE Tbl_900_KdvTanimlari
    MODIFY COLUMN KdvOrani DECIMAL(8,2) NOT NULL DEFAULT 0.00;

-- Oranlar otomatik varsayım olarak eklenmez. İşletmenin geçerli KDV tanımları
-- Admin Paneli > Merkezi Tanımlar > KDV Tanımları ekranından girilir.
