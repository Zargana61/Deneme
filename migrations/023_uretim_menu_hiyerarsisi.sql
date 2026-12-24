USE parazit_erp;

/*
   Üretim menüsünü tek parent altında toplar:
   Üretim
   ├── Planlama
   ├── Kesimhane
   └── Fason

   Yalnızca mevcut Tbl_900_Menu kayıtlarına veri ekler/günceller.
   Yeni tablo veya kolon oluşturmaz.
*/

UPDATE Tbl_900_Menu
SET MenuAdi = 'Üretim', MenuKodu = 'URETIM', MenuUrl = '/uretim/',
    MenuIcon = 'fa-solid fa-gears', MenuSirasi = 70, AktifMi = 1
WHERE (MenuKodu = 'URETIM' OR MenuUrl IN ('/uretim', '/uretim/')
       OR LOWER(MenuAdi) IN ('üretim', 'uretim'))
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT parent.MenuID, 'Planlama', 'URETIM_PLANLAMA', '/uretim/planlama/',
       'fa-solid fa-list-check', 10, 1, CURRENT_TIMESTAMP
FROM Tbl_900_Menu parent
WHERE parent.MenuKodu = 'URETIM'
  AND NOT EXISTS (
      SELECT 1 FROM Tbl_900_Menu
      WHERE MenuKodu = 'URETIM_PLANLAMA'
         OR MenuUrl IN ('/uretim/planlama', '/uretim/planlama/')
  )
LIMIT 1;

UPDATE Tbl_900_Menu child
JOIN Tbl_900_Menu parent ON parent.MenuKodu = 'URETIM'
SET child.MenuAdi = 'Planlama', child.MenuKodu = 'URETIM_PLANLAMA',
    child.MenuUrl = '/uretim/planlama/', child.MenuIcon = 'fa-solid fa-list-check',
    child.MenuSirasi = 10, child.ParentMenuID = parent.MenuID, child.AktifMi = 1
WHERE (child.MenuKodu = 'URETIM_PLANLAMA'
       OR child.MenuUrl IN ('/uretim/planlama', '/uretim/planlama/')
       OR LOWER(child.MenuAdi) = 'planlama')
LIMIT 1;

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi, KayitTarihi)
SELECT parent.MenuID, 'Kesimhane', 'URETIM_KESIMHANE', '/uretim/kesimhane/',
       'fa-solid fa-scissors', 20, 1, CURRENT_TIMESTAMP
FROM Tbl_900_Menu parent
WHERE parent.MenuKodu = 'URETIM'
  AND NOT EXISTS (
      SELECT 1 FROM Tbl_900_Menu
      WHERE MenuKodu = 'URETIM_KESIMHANE'
         OR MenuUrl IN ('/uretim/kesimhane', '/uretim/kesimhane/')
  )
LIMIT 1;

UPDATE Tbl_900_Menu child
JOIN Tbl_900_Menu parent ON parent.MenuKodu = 'URETIM'
SET child.MenuAdi = 'Kesimhane', child.MenuKodu = 'URETIM_KESIMHANE',
    child.MenuUrl = '/uretim/kesimhane/', child.MenuIcon = 'fa-solid fa-scissors',
    child.MenuSirasi = 20, child.ParentMenuID = parent.MenuID, child.AktifMi = 1
WHERE (child.MenuKodu = 'URETIM_KESIMHANE'
       OR child.MenuUrl IN ('/uretim/kesimhane', '/uretim/kesimhane/')
       OR LOWER(child.MenuAdi) IN ('kesimhane', 'kesim hane'))
LIMIT 1;

UPDATE Tbl_900_Menu child
JOIN Tbl_900_Menu parent ON parent.MenuKodu = 'URETIM'
SET child.ParentMenuID = parent.MenuID, child.MenuAdi = 'Fason',
    child.MenuKodu = 'FASON', child.MenuUrl = '/fason/',
    child.MenuIcon = 'fa-solid fa-industry', child.MenuSirasi = 30,
    child.AktifMi = 1
WHERE (child.MenuKodu = 'FASON' OR child.MenuUrl IN ('/fason', '/fason/')
       OR LOWER(child.MenuAdi) = 'fason')
LIMIT 1;
