# Döviz Kaydı Kök Neden Teşhis Notu

## İlk kritik bulgu

`migrations/010_doviz_ve_belge_tipleri.sql` dosyasında şu kullanım bulunuyor:

```sql
ALTER TABLE Tbl_300_CariHareket
    ADD COLUMN IF NOT EXISTS ...,
    ADD KEY IF NOT EXISTS ix_cari_hareket_kur (...);
```

Resmi MySQL 8.4 `ALTER TABLE` sözdizimi `ADD {INDEX|KEY} [index_name] ...` biçimini gösteriyor; `ADD KEY IF NOT EXISTS` biçimi MySQL sözdiziminde yer almıyor. MariaDB dokümantasyonu ise `ADD {INDEX|KEY} [IF NOT EXISTS]` biçimini açıkça destekliyor. Bu nedenle uygulama MySQL üzerinde çalışıyorsa migration’ın `ALTER TABLE` bölümünde durması kuvvetle muhtemeldir.

Migration bu noktada durduğunda `Tbl_300_CariHareket` tablosuna `belgeAltTipi`, `kurTarihi`, `kurTuru`, `kurBirim`, `tutarTL`, `kurID` ve `bakiyeEtkisi` alanları eklenmez. Uygulama ise yeni INSERT sorgusunda bu kolonları kullanır. Sonuç olarak MySQL `Unknown column` hatası üretir, transaction rollback olur ve kullanıcı hiçbir kaydın oluşmadığını görür.

## Doğrulanması gerekenler

```sql
SHOW COLUMNS FROM Tbl_300_CariHareket;
SHOW TABLES LIKE 'Tbl_126_DovizKur';
SHOW TABLES LIKE 'Tbl_302_CariBelgeTipi';
SHOW INDEX FROM Tbl_300_CariHareket;
```

Ayrıca uygulama logunda `Unknown column 'belgeAltTipi'`, `Unknown column 'kurTarihi'` veya `Unknown column 'kurID'` mesajları aranmalıdır.

## İlgili resmi kaynaklar

MySQL 8.4 ALTER TABLE: https://dev.mysql.com/doc/refman/8.4/en/alter-table.html

MariaDB ALTER TABLE: https://mariadb.com/docs/server/reference/sql-statements/data-definition/alter/alter-table
