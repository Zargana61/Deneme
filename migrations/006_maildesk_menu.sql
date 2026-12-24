-- Parazit Mail Desk menü kaydı
-- Veritabanı adınız farklıysa aşağıdaki USE satırını kendi şema adınızla değiştirin.
USE parazit_erp;

-- Tbl_900_Menu kolonları mevcut dinamik sidebar sözleşmesine göre kullanılır.
-- Mevcut kurulumlarda Parazit Mail Desk kaydı varsa yeni kayıt eklenmez.

SET @maildesk_parent_id = (
    SELECT MenuID
    FROM Tbl_900_Menu
    WHERE (LOWER(MenuAdi) IN ('cari', 'firmalar') OR LOWER(MenuUrl) IN ('/cari', '/firmalar'))
      AND (ParentMenuID IS NULL OR ParentMenuID = 0)
    ORDER BY MenuSirasi, MenuID
    LIMIT 1
);

SET @maildesk_next_order = (
    SELECT COALESCE(MAX(MenuSirasi), 0) + 1
    FROM Tbl_900_Menu
    WHERE ParentMenuID = @maildesk_parent_id
);

INSERT INTO Tbl_900_Menu
    (ParentMenuID, MenuAdi, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT
    @maildesk_parent_id,
    'Parazit Mail Desk',
    '/maildesk/',
    'fa-solid fa-envelope-open-text',
    @maildesk_next_order,
    1
WHERE @maildesk_parent_id IS NOT NULL
  AND NOT EXISTS (
      SELECT 1 FROM Tbl_900_Menu
      WHERE MenuUrl IN ('/maildesk', '/maildesk/') OR MenuAdi = 'Parazit Mail Desk'
  );
