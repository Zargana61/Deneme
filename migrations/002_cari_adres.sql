-- 002_cari_adres.sql
-- Cari kartlara adres tipi bazlı çoklu adres desteği.
-- Çalıştırma: parazit_erp veritabanı seçiliyken bir kez uygulanır.

CREATE TABLE IF NOT EXISTS Tbl_101_CariAdres (
    adresID INT NOT NULL AUTO_INCREMENT,
    cariID INT NOT NULL,
    adresTipID INT NOT NULL,
    adresBaslik VARCHAR(100) NOT NULL,
    adresDetay VARCHAR(2000) NOT NULL,
    il VARCHAR(60) NULL,
    pk VARCHAR(8) NULL,
    -- MariaDB uyumluluğu için generated column kullanılmaz.
    -- Tek varsayılan adres kuralı servis transaction’ında uygulanır.
    varsayilanMi TINYINT(1) NOT NULL DEFAULT 0,
    olusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    guncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (adresID),
    KEY ix_cari_adres_cari (cariID),
    KEY ix_cari_adres_tip (adresTipID),
    KEY ix_cari_adres_varsayilan (cariID, varsayilanMi),
    UNIQUE KEY uq_cari_adres_baslik (cariID, adresTipID, adresBaslik),
    CONSTRAINT fk_cari_adres_cari
        FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_cari_adres_tip
        FOREIGN KEY (adresTipID) REFERENCES Tbl_122_AdresTipi (adresTipID)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Mevcut kurulumlarda eksik standart adres tiplerini ekler; mevcut kayıtları değiştirmez.
INSERT INTO Tbl_122_AdresTipi (adresTipAdi, Durum)
SELECT 'Fatura Adresi', 1
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_122_AdresTipi WHERE adresTipAdi = 'Fatura Adresi'
);

INSERT INTO Tbl_122_AdresTipi (adresTipAdi, Durum)
SELECT 'Sevkiyat Adresi', 1
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_122_AdresTipi WHERE adresTipAdi = 'Sevkiyat Adresi'
);

INSERT INTO Tbl_122_AdresTipi (adresTipAdi, Durum)
SELECT 'Depo / Fabrika', 1
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_122_AdresTipi WHERE adresTipAdi = 'Depo / Fabrika'
);

INSERT INTO Tbl_122_AdresTipi (adresTipAdi, Durum)
SELECT 'Şube', 1
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_122_AdresTipi WHERE adresTipAdi = 'Şube'
);
