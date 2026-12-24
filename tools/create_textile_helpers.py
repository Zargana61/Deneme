#!/usr/bin/env python3
"""
Create helper textile tables (Tbl_210..Tbl_215) and seed sample size groups, sizes, colors, models.
Run with: DB_PASSWORD=... ./venv/bin/python tools/create_textile_helpers.py
"""
import os, sys
# Ensure project root is on sys.path when script is executed from tools/
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from database import get_db_connection

CREATES = [
    ("Tbl_210_BedenGruplari", """
    CREATE TABLE IF NOT EXISTS Tbl_210_BedenGruplari (
        BedenGrupID INT PRIMARY KEY AUTO_INCREMENT,
        BedenGrupKodu VARCHAR(50) NOT NULL,
        BedenGrupAdi VARCHAR(100) NOT NULL,
        AktifMi TINYINT DEFAULT 1,
        SiraNo INT DEFAULT 0
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_211_Bedenler", """
    CREATE TABLE IF NOT EXISTS Tbl_211_Bedenler (
        BedenID INT PRIMARY KEY AUTO_INCREMENT,
        BedenGrupID INT NOT NULL,
        BedenKodu VARCHAR(50) NOT NULL,
        BedenAdi VARCHAR(100) NOT NULL,
        SiraNo INT DEFAULT 0,
        AktifMi TINYINT DEFAULT 1,
        FOREIGN KEY (BedenGrupID) REFERENCES Tbl_210_BedenGruplari(BedenGrupID) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_212_Renkler_Helper", """
    CREATE TABLE IF NOT EXISTS Tbl_212_Renkler_Helper (
        RenkID INT PRIMARY KEY AUTO_INCREMENT,
        RenkKodu VARCHAR(50) NOT NULL,
        RenkAdiTR VARCHAR(100) NOT NULL,
        RenkAdiEN VARCHAR(100),
        HexCode VARCHAR(7),
        AktifMi TINYINT DEFAULT 1,
        SiraNo INT DEFAULT 0
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_213_Modeller", """
    CREATE TABLE IF NOT EXISTS Tbl_213_Modeller (
        ModelID INT PRIMARY KEY AUTO_INCREMENT,
        ModelKodu VARCHAR(100) NOT NULL,
        ModelAdi VARCHAR(255) NOT NULL,
        AktifMi TINYINT DEFAULT 1,
        SiraNo INT DEFAULT 0
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_214_ModelRenkleri", """
    CREATE TABLE IF NOT EXISTS Tbl_214_ModelRenkleri (
        ModelRenkID INT PRIMARY KEY AUTO_INCREMENT,
        ModelID INT NOT NULL,
        RenkID INT NOT NULL,
        ModelRenkKodu VARCHAR(100),
        AktifMi TINYINT DEFAULT 1,
        FOREIGN KEY (ModelID) REFERENCES Tbl_213_Modeller(ModelID) ON DELETE CASCADE,
        FOREIGN KEY (RenkID) REFERENCES Tbl_212_Renkler_Helper(RenkID) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_215_ModelRenkBedenleri", """
    CREATE TABLE IF NOT EXISTS Tbl_215_ModelRenkBedenleri (
        ModelRenkBedenID INT PRIMARY KEY AUTO_INCREMENT,
        ModelRenkID INT NOT NULL,
        BedenID INT NOT NULL,
        KavalaID INT DEFAULT NULL,
        AktifMi TINYINT DEFAULT 1,
        FOREIGN KEY (ModelRenkID) REFERENCES Tbl_214_ModelRenkleri(ModelRenkID) ON DELETE CASCADE,
        FOREIGN KEY (BedenID) REFERENCES Tbl_211_Bedenler(BedenID) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_216_StokVaryantlari", """
    CREATE TABLE IF NOT EXISTS Tbl_216_StokVaryantlari (
        VaryantID INT PRIMARY KEY AUTO_INCREMENT,
        StokID INT NOT NULL,
        RenkID INT,
        BedenID INT,
        KavalaID INT,
        SKU VARCHAR(150) UNIQUE,
        BarkodEAN13 VARCHAR(20) UNIQUE,
        Fiyat DECIMAL(18,4) DEFAULT NULL,
        AktifMi TINYINT DEFAULT 1,
        OlusturmaTarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (StokID) REFERENCES Tbl_200_Stoklar(StokID) ON DELETE CASCADE,
        FOREIGN KEY (RenkID) REFERENCES Tbl_212_Renkler_Helper(RenkID) ON DELETE SET NULL,
        FOREIGN KEY (BedenID) REFERENCES Tbl_211_Bedenler(BedenID) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_217_KavalaRatios", """
    CREATE TABLE IF NOT EXISTS Tbl_217_KavalaRatios (
        KavalaID INT PRIMARY KEY AUTO_INCREMENT,
        StokID INT NOT NULL,
        RatioName VARCHAR(150),
        CartonBarcodeITF14 VARCHAR(20) UNIQUE,
        TotalQuantityPerCarton INT NOT NULL DEFAULT 0,
        AktifMi TINYINT DEFAULT 1,
        OlusturmaTarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (StokID) REFERENCES Tbl_200_Stoklar(StokID) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """),
    ("Tbl_218_KavalaItems", """
    CREATE TABLE IF NOT EXISTS Tbl_218_KavalaItems (
        KavalaItemID INT PRIMARY KEY AUTO_INCREMENT,
        KavalaID INT NOT NULL,
        BedenID INT NOT NULL,
        QuantityPerCarton INT NOT NULL DEFAULT 0,
        FOREIGN KEY (KavalaID) REFERENCES Tbl_217_KavalaRatios(KavalaID) ON DELETE CASCADE,
        FOREIGN KEY (BedenID) REFERENCES Tbl_211_Bedenler(BedenID) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)
]

SEEDS = {
    'BedenGruplari': [
        ('BG-ERK-XS3XL', 'Erkek Harfli (XS-3XL)', 1),
        ('BG-KAD-36-44', 'Kadın Standart (36-44)', 2),
    ],
    'Bedenler': [
        # group 1: XS S M L XL 2XL 3XL
        (1, 'XS', 'XS', 1),
        (1, 'S', 'S', 2),
        (1, 'M', 'M', 3),
        (1, 'L', 'L', 4),
        (1, 'XL', 'XL', 5),
        (1, '2XL', '2XL', 6),
        (1, '3XL', '3XL', 7),
        # group 2: 36 38 40 42 44
        (2, '36', '36', 1),
        (2, '38', '38', 2),
        (2, '40', '40', 3),
        (2, '42', '42', 4),
        (2, '44', '44', 5),
    ],
    'Renkler': [
        ('BLK', 'Siyah', 'Black', '#000000', 1),
        ('NAV', 'Lacivert', 'Navy', '#001f3f', 2),
        ('WHT', 'Beyaz', 'White', '#ffffff', 3),
        ('GRY', 'Melanj Gri', 'Melange Grey', '#9b9b9b', 4),
    ],
    'Modeller': [
        ('TS-2026-001', 'Slim-Fit Polo T-Shirt', 1),
        ('DR-2026-05', 'Yazlık Elbise', 2),
    ]
}


def run():
    conn = get_db_connection()
    if not conn:
        print('Veritabanı bağlantısı kurulamadı. DB_PASSWORD ortam değişkenini kontrol edin.')
        return
    cursor = conn.cursor()
    try:
        for name, sql in CREATES:
            print(f'Creating table {name}...')
            cursor.execute(sql)
        conn.commit()
        print('Tables created or already exist.')

        # Seed beden gruplari
        print('Seeding example data (if not exists)...')
        # BedenGruplari
        for code, name, order in SEEDS['BedenGruplari']:
            cursor.execute('SELECT BedenGrupID FROM Tbl_210_BedenGruplari WHERE BedenGrupKodu=%s LIMIT 1', (code,))
            if cursor.fetchone() is None:
                cursor.execute('INSERT INTO Tbl_210_BedenGruplari (BedenGrupKodu, BedenGrupAdi, SiraNo) VALUES (%s,%s,%s)', (code, name, order))
        conn.commit()

        # Fetch created group ids
        cursor.execute('SELECT BedenGrupID, BedenGrupKodu FROM Tbl_210_BedenGruplari')
        groups = {row[1]: row[0] for row in cursor.fetchall()}

        # Bedenler
        for group_idx, code, name, order in SEEDS['Bedenler']:
            # map group_idx to actual BedenGrupID using insertion order assumption
            # group_idx refers to the SEEDS BedenGruplari order as inserted above
            # find by SiraNo
            cursor.execute('SELECT BedenGrupID FROM Tbl_210_BedenGruplari WHERE SiraNo=%s LIMIT 1', (group_idx,))
            res = cursor.fetchone()
            if res:
                bgid = res[0]
                cursor.execute('SELECT BedenID FROM Tbl_211_Bedenler WHERE BedenGrupID=%s AND BedenKodu=%s LIMIT 1', (bgid, code))
                if cursor.fetchone() is None:
                    cursor.execute('INSERT INTO Tbl_211_Bedenler (BedenGrupID, BedenKodu, BedenAdi, SiraNo) VALUES (%s,%s,%s,%s)', (bgid, code, name, order))
        conn.commit()

        # Renkler
        for code, tr, en, hexc, order in SEEDS['Renkler']:
            cursor.execute('SELECT RenkID FROM Tbl_212_Renkler_Helper WHERE RenkKodu=%s LIMIT 1', (code,))
            if cursor.fetchone() is None:
                cursor.execute('INSERT INTO Tbl_212_Renkler_Helper (RenkKodu, RenkAdiTR, RenkAdiEN, HexCode, SiraNo) VALUES (%s,%s,%s,%s,%s)', (code, tr, en, hexc, order))
        conn.commit()

        # Modeller
        for code, name, order in SEEDS['Modeller']:
            cursor.execute('SELECT ModelID FROM Tbl_213_Modeller WHERE ModelKodu=%s LIMIT 1', (code,))
            if cursor.fetchone() is None:
                cursor.execute('INSERT INTO Tbl_213_Modeller (ModelKodu, ModelAdi, SiraNo) VALUES (%s,%s,%s)', (code, name, order))
        conn.commit()

        # Link models to colors and sizes so the new stock workflow has usable decisions immediately.
        cursor.execute('SELECT ModelID, ModelKodu FROM Tbl_213_Modeller')
        model_rows = cursor.fetchall()
        cursor.execute('SELECT RenkID, RenkKodu FROM Tbl_212_Renkler_Helper WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, RenkKodu')
        color_rows = cursor.fetchall()
        for model_id, model_code in model_rows:
            for renk_id, renk_kodu in color_rows:
                cursor.execute('SELECT ModelRenkID FROM Tbl_214_ModelRenkleri WHERE ModelID=%s AND RenkID=%s LIMIT 1', (model_id, renk_id))
                if cursor.fetchone() is None:
                    cursor.execute(
                        'INSERT INTO Tbl_214_ModelRenkleri (ModelID, RenkID, ModelRenkKodu, AktifMi) VALUES (%s,%s,%s,1)',
                        (model_id, renk_id, f'{model_code}-{renk_kodu}')
                    )
        conn.commit()

        cursor.execute('SELECT mr.ModelRenkID, mr.ModelID, mr.RenkID FROM Tbl_214_ModelRenkleri mr ORDER BY mr.ModelRenkID')
        model_renk_rows = cursor.fetchall()
        cursor.execute('SELECT BedenID, BedenKodu FROM Tbl_211_Bedenler WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BedenKodu')
        beden_rows = cursor.fetchall()
        for model_renk_id, model_id, renk_id in model_renk_rows:
            for beden_id, beden_kodu in beden_rows:
                cursor.execute('SELECT 1 FROM Tbl_215_ModelRenkBedenleri WHERE ModelRenkID=%s AND BedenID=%s LIMIT 1', (model_renk_id, beden_id))
                if cursor.fetchone() is None:
                    cursor.execute(
                        'INSERT INTO Tbl_215_ModelRenkBedenleri (ModelRenkID, BedenID, KavalaID, AktifMi) VALUES (%s,%s,NULL,1)',
                        (model_renk_id, beden_id)
                    )
        conn.commit()

        print('Seeding complete.')
    except Exception as exc:
        print('Hata:', exc)
        conn.rollback()
    finally:
        cursor.close()
        conn.close()


if __name__ == '__main__':
    run()
