
USE parazit_erp;

CREATE TABLE Tbl_205_Siparisler (
    SiparisID BIGINT NOT NULL AUTO_INCREMENT,
    SiparisNo VARCHAR(40) NOT NULL,
    SiparisTipi VARCHAR(20) NOT NULL,
    KarsiCariID INT NOT NULL,
    BelgeTarihi DATE NOT NULL,
    TeslimTarihi DATE DEFAULT NULL,
    Durum VARCHAR(30) NOT NULL DEFAULT 'TASLAK',
    ParaBirimi VARCHAR(10) NOT NULL DEFAULT 'TRY',
    ToplamTutar DECIMAL(18,6) NOT NULL DEFAULT 0,
    Aciklama VARCHAR(2000) DEFAULT NULL,
    OlusturanKullaniciID INT DEFAULT NULL,
    OlusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    GuncellemeTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (SiparisID),
    UNIQUE KEY uq_205_siparis_no (SiparisNo),
    KEY ix_205_siparis_tip_tarih (SiparisTipi, BelgeTarihi, SiparisID),
    KEY ix_205_siparis_cari (KarsiCariID, SiparisTipi, Durum)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE Tbl_206_SiparisSatirlari (
    SiparisSatirID BIGINT NOT NULL AUTO_INCREMENT,
    SiparisID BIGINT NOT NULL,
    SatirNo INT NOT NULL,
    ModelID INT DEFAULT NULL,
    SKU_ID INT DEFAULT NULL,
    StokID INT DEFAULT NULL,
    TedarikciCariID INT DEFAULT NULL,
    SatirAciklama VARCHAR(500) NOT NULL,
    Miktar DECIMAL(18,4) NOT NULL DEFAULT 0,
    Birim VARCHAR(20) NOT NULL DEFAULT 'ADET',
    BirimFiyat DECIMAL(18,6) NOT NULL DEFAULT 0,
    ParaBirimi VARCHAR(10) NOT NULL DEFAULT 'TRY',
    TeslimTarihi DATE DEFAULT NULL,
    OlusturmaTarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (SiparisSatirID),
    UNIQUE KEY uq_206_siparis_satir (SiparisID, SatirNo),
    KEY ix_206_siparis_model (ModelID),
    KEY ix_206_siparis_sku (SKU_ID),
    KEY ix_206_siparis_stok (StokID),
    KEY ix_206_siparis_tedarikci (TedarikciCariID),
    CONSTRAINT fk_206_siparis_satir_baslik FOREIGN KEY (SiparisID)
        REFERENCES Tbl_205_Siparisler(SiparisID)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_206_siparis_satir_model FOREIGN KEY (ModelID)
        REFERENCES Tbl_203_Modeller(ModelID)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_206_siparis_satir_sku FOREIGN KEY (SKU_ID)
        REFERENCES Tbl_204_SKU(SKU_ID)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_206_siparis_satir_stok FOREIGN KEY (StokID)
        REFERENCES Tbl_200_Stoklar(StokID)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
