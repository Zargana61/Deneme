USE parazit_erp;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Cari Kartlar', 'CARI', '/cari/', 'fa-solid fa-address-book', 10, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'CARI'
       OR MenuUrl IN ('/cari', '/cari/')
       OR LOWER(MenuAdi) IN ('cari', 'firmalar', 'cari kartlar')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Cari Kartlar', MenuKodu = 'CARI', MenuUrl = '/cari/',
    MenuIcon = 'fa-solid fa-address-book', MenuSirasi = 10, AktifMi = 1
WHERE (MenuKodu = 'CARI' OR MenuUrl IN ('/cari', '/cari/')
       OR LOWER(MenuAdi) IN ('cari', 'firmalar', 'cari kartlar'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT parent.MenuID, 'Cari Hareketler', 'CARI_HAREKET', '/cari/hareketler/',
       'fa-solid fa-arrows-rotate', 20, 1, CURRENT_TIMESTAMP
FROM Tbl_900_Menu parent
WHERE parent.MenuKodu = 'CARI'
  AND (parent.ParentMenuID IS NULL OR parent.ParentMenuID = 0)
  AND NOT EXISTS (
      SELECT 1 FROM Tbl_900_Menu
      WHERE MenuKodu IN ('CARI_HAREKET', 'CARI_HAREKETLER')
         OR MenuUrl IN ('/cari/hareketler', '/cari/hareketler/')
         OR MenuAdi = 'Cari Hareketler'
  )
LIMIT 1;

UPDATE Tbl_900_Menu
SET MenuAdi = 'Cari Hareketler', MenuKodu = 'CARI_HAREKET',
    MenuUrl = '/cari/hareketler/', MenuIcon = 'fa-solid fa-arrows-rotate',
    MenuSirasi = 20, AktifMi = 1
WHERE (MenuKodu IN ('CARI_HAREKET', 'CARI_HAREKETLER')
       OR MenuUrl IN ('/cari/hareketler', '/cari/hareketler/')
       OR MenuAdi = 'Cari Hareketler')
LIMIT 1;

UPDATE Tbl_900_Menu child
JOIN Tbl_900_Menu parent
  ON parent.MenuKodu = 'CARI'
 AND (parent.ParentMenuID IS NULL OR parent.ParentMenuID = 0)
SET child.ParentMenuID = parent.MenuID
WHERE child.MenuKodu = 'CARI_HAREKET';

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Faturalar', 'FATURA', '/fatura/', 'fa-solid fa-file-invoice', 30, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'FATURA'
       OR MenuUrl IN ('/fatura', '/fatura/')
       OR LOWER(MenuAdi) IN ('fatura', 'faturalar')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Faturalar', MenuKodu = 'FATURA', MenuUrl = '/fatura/',
    MenuIcon = 'fa-solid fa-file-invoice', MenuSirasi = 30, AktifMi = 1
WHERE (MenuKodu = 'FATURA' OR MenuUrl IN ('/fatura', '/fatura/')
       OR LOWER(MenuAdi) IN ('fatura', 'faturalar'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Stok', 'STOK', '/stok/', 'fa-solid fa-boxes-stacked', 40, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'STOK'
       OR MenuUrl IN ('/stok', '/stok/')
       OR LOWER(MenuAdi) IN ('stok', 'stok kartlar')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Stok', MenuKodu = 'STOK', MenuUrl = '/stok/',
    MenuIcon = 'fa-solid fa-boxes-stacked', MenuSirasi = 40, AktifMi = 1
WHERE (MenuKodu = 'STOK' OR MenuUrl IN ('/stok', '/stok/')
       OR LOWER(MenuAdi) IN ('stok', 'stok kartlar'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Modelhane', 'MODELHANE', '/modelhane/', 'fa-solid fa-shirt', 45, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'MODELHANE'
       OR MenuUrl IN ('/modelhane', '/modelhane/')
       OR LOWER(MenuAdi) IN ('modelhane', 'model atölyesi', 'model atelyesi')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Modelhane', MenuKodu = 'MODELHANE', MenuUrl = '/modelhane/',
    MenuIcon = 'fa-solid fa-shirt', MenuSirasi = 45, AktifMi = 1
WHERE (MenuKodu = 'MODELHANE' OR MenuUrl IN ('/modelhane', '/modelhane/')
       OR LOWER(MenuAdi) IN ('modelhane', 'model atölyesi', 'model atelyesi'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Siparişler', 'SIPARIS', '/siparis/', 'fa-solid fa-cart-shopping', 50, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'SIPARIS'
       OR MenuUrl IN ('/siparis', '/siparis/')
       OR LOWER(MenuAdi) IN ('sipariş', 'siparişler', 'siparis', 'siparisler')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Siparişler', MenuKodu = 'SIPARIS', MenuUrl = '/siparis/',
    MenuIcon = 'fa-solid fa-cart-shopping', MenuSirasi = 50, AktifMi = 1
WHERE (MenuKodu = 'SIPARIS' OR MenuUrl IN ('/siparis', '/siparis/')
       OR LOWER(MenuAdi) IN ('sipariş', 'siparişler', 'siparis', 'siparisler'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Fason', 'FASON', '/fason/', 'fa-solid fa-industry', 60, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'FASON'
       OR MenuUrl IN ('/fason', '/fason/')
       OR LOWER(MenuAdi) = 'fason'
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Fason', MenuKodu = 'FASON', MenuUrl = '/fason/',
    MenuIcon = 'fa-solid fa-industry', MenuSirasi = 60, AktifMi = 1
WHERE (MenuKodu = 'FASON' OR MenuUrl IN ('/fason', '/fason/')
       OR LOWER(MenuAdi) = 'fason')
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Üretim', 'URETIM', '/uretim/', 'fa-solid fa-gears', 70, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'URETIM'
       OR MenuUrl IN ('/uretim', '/uretim/')
       OR LOWER(MenuAdi) IN ('üretim', 'uretim')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Üretim', MenuKodu = 'URETIM', MenuUrl = '/uretim/',
    MenuIcon = 'fa-solid fa-gears', MenuSirasi = 70, AktifMi = 1
WHERE (MenuKodu = 'URETIM' OR MenuUrl IN ('/uretim', '/uretim/')
       OR LOWER(MenuAdi) IN ('üretim', 'uretim'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Mail Desk', 'MAILDESK', '/maildesk/', 'fa-solid fa-envelope-open-text', 80, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'MAILDESK'
       OR MenuUrl IN ('/maildesk', '/maildesk/')
       OR LOWER(MenuAdi) IN ('mail desk', 'parazit mail desk')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Mail Desk', MenuKodu = 'MAILDESK', MenuUrl = '/maildesk/',
    MenuIcon = 'fa-solid fa-envelope-open-text', MenuSirasi = 80, AktifMi = 1
WHERE (MenuKodu = 'MAILDESK' OR MenuUrl IN ('/maildesk', '/maildesk/')
       OR LOWER(MenuAdi) IN ('mail desk', 'parazit mail desk'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Raporlar', 'RAPOR', '/raporlar/', 'fa-solid fa-chart-line', 90, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'RAPOR'
       OR MenuUrl IN ('/raporlar', '/raporlar/')
       OR LOWER(MenuAdi) IN ('rapor', 'raporlar')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Raporlar', MenuKodu = 'RAPOR', MenuUrl = '/raporlar/',
    MenuIcon = 'fa-solid fa-chart-line', MenuSirasi = 90, AktifMi = 1
WHERE (MenuKodu = 'RAPOR' OR MenuUrl IN ('/raporlar', '/raporlar/')
       OR LOWER(MenuAdi) IN ('rapor', 'raporlar'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Ayarlar', 'AYARLAR', '/ayarlar/', 'fa-solid fa-gear', 100, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu = 'AYARLAR'
       OR MenuUrl IN ('/ayarlar', '/ayarlar/')
       OR LOWER(MenuAdi) IN ('ayarlar', 'genel ayarlar')
);

UPDATE Tbl_900_Menu
SET MenuAdi = 'Ayarlar', MenuKodu = 'AYARLAR', MenuUrl = '/ayarlar/',
    MenuIcon = 'fa-solid fa-gear', MenuSirasi = 100, AktifMi = 1
WHERE (MenuKodu = 'AYARLAR' OR MenuUrl IN ('/ayarlar', '/ayarlar/')
       OR LOWER(MenuAdi) IN ('ayarlar', 'genel ayarlar'))
LIMIT 1;
