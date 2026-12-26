-- ==================================================
-- 024_menu_baglanti_onarim.sql
-- AMAC: Tbl_900_Menu baglantilarini gercek sayfalara baglamak.
--   * Alt menuler modul kokune (/cari, /fatura, /siparis) gidiyordu;
--     ilgili alt sayfalara yonlendirilir.
--   * Ayarlar alt menusundeki 8 kayit /GenelAyarlar (bos placeholder) yerine
--     /ayarlar/?tanim=<lookup_key> adresine baglanir (024 ile gelen Genel Ayarlar ekrani).
--   * Yer tutucu menuler (S menu xxxx/yyy, F menu xxx/yyy) silinmez, pasiflestirilir.
--   * Eksik menu: Cari > Doviz Kurlari (/cari/doviz-kurlari).
-- Idempotent: tekrar calistirilabilir; MenuKodu uzerinden eslesir.
-- ==================================================

-- 1) Cari alt menuleri
UPDATE Tbl_900_Menu SET MenuUrl = '/cari/' WHERE MenuKodu = 'CariKartlar' AND MenuUrl IN ('/cari', '/cari/');
UPDATE Tbl_900_Menu SET MenuUrl = '/cari/hareketler/tekli' WHERE MenuKodu = 'Cari_tekli';
UPDATE Tbl_900_Menu SET MenuUrl = '/cari/hareketler/toplu' WHERE MenuKodu = 'Cari_belge';

-- 2) Stok
UPDATE Tbl_900_Menu SET MenuUrl = '/stok/' WHERE MenuKodu = 'StokKartlar';

-- 3) Siparis
UPDATE Tbl_900_Menu SET MenuUrl = '/siparis/alinan' WHERE MenuKodu = 'AlınanSipariş';
UPDATE Tbl_900_Menu SET MenuUrl = '/siparis/verilen' WHERE MenuKodu = 'VerilenSipariş';

-- 4) Fatura
UPDATE Tbl_900_Menu SET MenuUrl = '/fatura/alis' WHERE MenuKodu = 'ALISFATURA';
UPDATE Tbl_900_Menu SET MenuUrl = '/fatura/satis' WHERE MenuKodu = 'SATISFATURA';
UPDATE Tbl_900_Menu SET MenuUrl = '/fatura/alinan-hizmet' WHERE MenuKodu = 'ALINANHIZFAT';
UPDATE Tbl_900_Menu SET MenuUrl = '/fatura/verilen-hizmet' WHERE MenuKodu = 'VERILENHIZFAT';

-- 5) Ayarlar alt menuleri: her biri kendi tanim sekmesini acar.
--    (MenuAdi yazim duzeltmeleri: 'Adrss Tipi' -> 'Adres Tipi', cift bosluk -> tek bosluk)
UPDATE Tbl_900_Menu SET MenuUrl = '/ayarlar/?tanim=iletisim_tipleri' WHERE MenuKodu = 'iletisimtipi';
UPDATE Tbl_900_Menu
SET MenuAdi = 'Adres Tipi', MenuUrl = '/ayarlar/?tanim=adres_tipleri'
WHERE MenuKodu = 'AdresTipi';
UPDATE Tbl_900_Menu SET MenuUrl = '/ayarlar/?tanim=cari_tipi' WHERE MenuKodu = 'CariTipi';
UPDATE Tbl_900_Menu SET MenuUrl = '/ayarlar/?tanim=odeme_tipleri' WHERE MenuKodu = 'OdemeTipi';
UPDATE Tbl_900_Menu
SET MenuAdi = 'Ödeme Şekli', MenuUrl = '/ayarlar/?tanim=odeme_sekilleri'
WHERE MenuKodu = 'OdemeSekli';
UPDATE Tbl_900_Menu SET MenuUrl = '/ayarlar/?tanim=dovizler' WHERE MenuKodu = 'DovizTipi';
UPDATE Tbl_900_Menu SET MenuUrl = '/ayarlar/?tanim=ulkeler' WHERE MenuKodu = 'UlkeTanimlari';
UPDATE Tbl_900_Menu SET MenuUrl = '/ayarlar/?tanim=personeller' WHERE MenuKodu = 'Personel';

-- 6) Kullanilmayan yer tutucu menuler pasiflestirilir (kayit silinmez).
UPDATE Tbl_900_Menu SET AktifMi = 0 WHERE MenuKodu IN ('SMENUXXX', 'SMENUYYY', 'FMENUXXX', 'FMENUYYY');

-- 7) Eksik menu: Cari > Doviz Kurlari (cari/doviz-kurlari ekrani).
INSERT INTO Tbl_900_Menu (ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuIcon, MenuSirasi, AktifMi)
SELECT p.MenuID, 'Döviz Kurları', 'DovizKurlari', '/cari/doviz-kurlari', 'fa-solid fa-coins', 5, 1
FROM Tbl_900_Menu p
WHERE p.MenuKodu = 'CARI'
  AND NOT EXISTS (SELECT 1 FROM Tbl_900_Menu x WHERE x.MenuKodu = 'DovizKurlari');
