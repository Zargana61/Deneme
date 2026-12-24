-- Stok kartı varsayılanları
-- Mevcut Tbl_200_Stoklar kayıtlarını silmez veya resetlemez.
-- Her ALTER TABLE komutu doğrudan ve ayrı çalıştırılabilir.
USE parazit_erp;

ALTER TABLE Tbl_200_Stoklar
    ADD COLUMN IF NOT EXISTS KdvID INT NULL;

ALTER TABLE Tbl_200_Stoklar
    ADD COLUMN IF NOT EXISTS MinMiktar DECIMAL(18,2) NULL DEFAULT NULL;

ALTER TABLE Tbl_200_Stoklar
    ADD COLUMN IF NOT EXISTS MaxMiktar DECIMAL(18,2) NULL DEFAULT NULL;

ALTER TABLE Tbl_200_Stoklar
    ADD COLUMN IF NOT EXISTS PerakendeIskonto DECIMAL(8,2) NOT NULL DEFAULT 0.00;

ALTER TABLE Tbl_200_Stoklar
    ADD COLUMN IF NOT EXISTS ToptanIskonto DECIMAL(8,2) NOT NULL DEFAULT 0.00;

ALTER TABLE Tbl_200_Stoklar
    ADD COLUMN IF NOT EXISTS FiyatlandirmaKodu VARCHAR(50) NULL;

-- Önceki denemede MinMiktar/MaxMiktar dört hane ile oluştuysa iki haneye düzeltir.
ALTER TABLE Tbl_200_Stoklar
    MODIFY COLUMN MinMiktar DECIMAL(18,2) NULL DEFAULT NULL,
    MODIFY COLUMN MaxMiktar DECIMAL(18,2) NULL DEFAULT NULL;
