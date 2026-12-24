USE parazit_erp;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Stok', 'STOK', '/stok/', 'fa-solid fa-boxes-stacked', 40, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu='STOK' OR MenuUrl IN ('/stok','/stok/')
);

UPDATE Tbl_900_Menu
SET MenuAdi='Stok', MenuKodu='STOK', MenuUrl='/stok/',
    MenuIcon='fa-solid fa-boxes-stacked', MenuSirasi=40, AktifMi=1
WHERE MenuKodu='STOK' OR MenuUrl IN ('/stok','/stok/')
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Modelhane', 'MODELHANE', '/modelhane/', 'fa-solid fa-shirt', 45, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu='MODELHANE' OR MenuUrl IN ('/modelhane','/modelhane/')
);

UPDATE Tbl_900_Menu
SET MenuAdi='Modelhane', MenuKodu='MODELHANE', MenuUrl='/modelhane/',
    MenuIcon='fa-solid fa-shirt', MenuSirasi=45, AktifMi=1
WHERE MenuKodu='MODELHANE' OR MenuUrl IN ('/modelhane','/modelhane/')
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT NULL, 'Siparişler', 'SIPARIS', '/siparis/', 'fa-solid fa-cart-shopping', 50, 1, CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM Tbl_900_Menu
    WHERE MenuKodu='SIPARIS' OR MenuUrl IN ('/siparis','/siparis/')
);

UPDATE Tbl_900_Menu
SET MenuAdi='Siparişler', MenuKodu='SIPARIS', MenuUrl='/siparis/',
    MenuIcon='fa-solid fa-cart-shopping', MenuSirasi=50, AktifMi=1
WHERE MenuKodu='SIPARIS' OR MenuUrl IN ('/siparis','/siparis/')
LIMIT 1;

INSERT INTO Tbl_900_SistemRolu
    (RolKodu, RolAdi, Aciklama, SistemRolu, KritikYonetici, AktifMi, KayitTarihi)
SELECT x.RolKodu, x.RolAdi, x.Aciklama, 1, x.KritikYonetici, 1, CURRENT_TIMESTAMP
FROM (
    SELECT 'ADMIN' AS RolKodu, 'Sistem Yöneticisi' AS RolAdi, 'ERP ve yönetim modüllerine tam erişim' AS Aciklama, 1 AS KritikYonetici
    UNION ALL SELECT 'SA', 'Salt Okunur Denetçi', 'ERP modüllerinde salt okunur erişim', 1
    UNION ALL SELECT 'STOK_YONETICI', 'Stok Yöneticisi', 'Stok modülünde tam erişim', 0
    UNION ALL SELECT 'MODELHANE_YONETICI', 'Modelhane Yöneticisi', 'Modelhane ve SKU modülünde tam erişim', 0
    UNION ALL SELECT 'SIPARIS_YONETICI', 'Sipariş Yöneticisi', 'Sipariş modülünde tam erişim', 0
) x
WHERE NOT EXISTS (SELECT 1 FROM Tbl_900_SistemRolu r WHERE r.RolKodu=x.RolKodu);

UPDATE Tbl_900_SistemRolu
SET AktifMi=1
WHERE RolKodu IN ('ADMIN','SA','STOK_YONETICI','MODELHANE_YONETICI','SIPARIS_YONETICI');

INSERT INTO Tbl_900_SistemRoluYetki
    (RolKodu, ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor, AktifMi, KayitTarihi)
SELECT r.RolKodu, x.ModulKodu,
       CASE WHEN r.RolKodu IN ('ADMIN','SA') THEN 1 ELSE 1 END,
       CASE WHEN r.RolKodu IN ('ADMIN','STOK_YONETICI','MODELHANE_YONETICI','SIPARIS_YONETICI') THEN 1 ELSE 0 END,
       CASE WHEN r.RolKodu IN ('ADMIN','STOK_YONETICI','MODELHANE_YONETICI','SIPARIS_YONETICI') THEN 1 ELSE 0 END,
       CASE WHEN r.RolKodu IN ('ADMIN','STOK_YONETICI','MODELHANE_YONETICI','SIPARIS_YONETICI') THEN 1 ELSE 0 END,
       1, 1, 1, CURRENT_TIMESTAMP
FROM Tbl_900_SistemRolu r
JOIN (
    SELECT 'ADMIN' AS RolKodu, 'STOK' AS ModulKodu
    UNION ALL SELECT 'ADMIN', 'MODELHANE'
    UNION ALL SELECT 'ADMIN', 'SIPARIS'
    UNION ALL SELECT 'SA', 'STOK'
    UNION ALL SELECT 'SA', 'MODELHANE'
    UNION ALL SELECT 'SA', 'SIPARIS'
    UNION ALL SELECT 'STOK_YONETICI', 'STOK'
    UNION ALL SELECT 'MODELHANE_YONETICI', 'MODELHANE'
    UNION ALL SELECT 'SIPARIS_YONETICI', 'SIPARIS'
) x ON x.RolKodu=r.RolKodu
ON DUPLICATE KEY UPDATE
    Goruntule=VALUES(Goruntule), Ekle=VALUES(Ekle),
    Guncelle=VALUES(Guncelle), Sil=VALUES(Sil),
    Export=VALUES(Export), Rapor=VALUES(Rapor), AktifMi=1;

INSERT INTO Tbl_900_KullaniciRol
    (User_Id, RolKodu, BirincilMi, AktifMi, KayitTarihi)
SELECT u.User_Id, CASE UPPER(REPLACE(COALESCE(u.YetkiKodu,''), '-', '_'))
           WHEN 'ADMIN' THEN 'ADMIN'
           WHEN 'SA' THEN 'SA'
           WHEN 'STOK' THEN 'STOK_YONETICI'
           WHEN 'STOK_YONETICI' THEN 'STOK_YONETICI'
           WHEN 'MODELHANE' THEN 'MODELHANE_YONETICI'
           WHEN 'MODELHANE_YONETICI' THEN 'MODELHANE_YONETICI'
           WHEN 'SIPARIS' THEN 'SIPARIS_YONETICI'
           WHEN 'SIPARIS_YONETICI' THEN 'SIPARIS_YONETICI'
         END,
       1, 1, CURRENT_TIMESTAMP
FROM Tbl_900_Kullanicilar u
WHERE COALESCE(u.Aktifmi,1)=1
  AND UPPER(REPLACE(COALESCE(u.YetkiKodu,''), '-', '_')) IN
      ('ADMIN','SA','STOK','STOK_YONETICI','MODELHANE','MODELHANE_YONETICI','SIPARIS','SIPARIS_YONETICI')
ON DUPLICATE KEY UPDATE AktifMi=1, BirincilMi=1;
