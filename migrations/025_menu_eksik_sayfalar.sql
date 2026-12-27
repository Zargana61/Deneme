-- ==================================================
-- 025_menu_eksik_sayfalar.sql
-- AMAC: Menüde olmayan sistem sayfalarını menüye bağlamak
--       ("tüm sistem menü üzerinden çalışır").
--   * Cari > Yeni Cari Kartı (/cari/yeni)
--   * Stok > Yeni Stok Kartı (/stok/yeni)
--   * Modelhane > Yeni Model (/modelhane/yeni)
--   * Siparişler > Yeni Sipariş (/siparis/yeni)
--   * Faturalar > Yeni Fatura (/fatura/yeni)
--   * Üretim > Planlama (/uretim/planlama/), Kesimhane (/uretim/kesimhane/)
--   * Yardım Merkezi (/help/) üst seviye
-- Idempotent: MenuKodu üzerinden tekrar eklenmez.
-- Not: "Yeni ..." sayfaları EKLE yetkisine bağlıdır; menü filtresi
--      shared/menu_service.py içindeki _MENU_ACTIONS ile bu yetkiyi uygular.
-- ==================================================

-- 1) Cari > Yeni Cari Kartı
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Yeni Cari Kartı', 'CariYeni', '/cari/yeni', 'fa-solid fa-user-plus', 6, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'CARI'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'CariYeni');

-- 2) Stok > Yeni Stok Kartı
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Yeni Stok Kartı', 'StokYeni', '/stok/yeni', 'fa-solid fa-plus', 1, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'STOK'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'StokYeni');

-- 3) Modelhane > Yeni Model
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Yeni Model', 'ModelYeni', '/modelhane/yeni', 'fa-solid fa-plus', 1, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'MODELHANE'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'ModelYeni');

-- 4) Siparişler > Yeni Sipariş
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Yeni Sipariş', 'SiparisYeni', '/siparis/yeni', 'fa-solid fa-plus', 3, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'SIPARIS'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'SiparisYeni');

-- 5) Faturalar > Yeni Fatura
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Yeni Fatura', 'FaturaYeni', '/fatura/yeni', 'fa-solid fa-plus', 5, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'FATURA'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'FaturaYeni');

-- 6) Üretim > Planlama
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Planlama', 'UretimPlanlama', '/uretim/planlama/', 'fa-solid fa-calendar-days', 1, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'URETIM'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'UretimPlanlama');

-- 7) Üretim > Kesimhane
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Kesimhane', 'UretimKesimhane', '/uretim/kesimhane/', 'fa-solid fa-scissors', 2, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'URETIM'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'UretimKesimhane');

-- 8) Üst seviye > Yardım Merkezi
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT NULL, 'Yardım Merkezi', 'Yardim', '/help/', 'fa-solid fa-circle-question', 110, 1
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'Yardim');
