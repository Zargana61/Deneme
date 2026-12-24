# Faz 1 Modül Menüleri ve Yetki Kurulum Notu

## Neden gerekli?

Parazit ERP’nin sol menüsü sabit HTML listesinden değil, `Tbl_900_Menu` tablosundaki aktif kayıtlardan üretilir. Kullanıcı İzinleri ekranındaki modül satırları ise menü kaydı değildir. Bu nedenle blueprint’lerin uygulamaya kayıtlı olması tek başına modülün sol menüde görünmesi için yeterli değildir.

`migrations/015_modul_menuleri.sql` yeni kurulumlarda ana menü kayıtlarını oluşturur. Daha önce 015 çalıştırılmış kurulumlarda eksik kalan Faz 1 menüleri ve rol yetkileri için ayrıca `migrations/019_faz1_menu_izinleri.sql` çalıştırılmalıdır. 019 mevcut stok/model/sipariş verilerini silmez; yalnızca `Tbl_900_Menu`, `Tbl_900_SistemRolu`, `Tbl_900_SistemRoluYetki` ve uygun kullanıcı rol bağlantılarını ekler veya günceller.

## Uygulama sırası

DBeaver’da `parazit_erp` şemasını aktif edin ve ilgili dosyaların tamamını **Execute SQL Script** ile sırayla çalıştırın:

```text
migrations/017_tekstil_master_data.sql
migrations/018_siparis_kalici.sql
migrations/019_faz1_menu_izinleri.sql
```

Daha önce 017 ve 018’i başarıyla çalıştırdıysanız yalnızca aşağıdaki dosyanın çalıştırılması yeterlidir:

```text
migrations/019_faz1_menu_izinleri.sql
```

Terminal kullanıyorsanız:

```bash
mysql -u KULLANICI -p -D parazit_erp < migrations/019_faz1_menu_izinleri.sql
```

## Beklenen Faz 1 menüleri

| Menü | Menü kodu | URL |
|---|---|---|
| Stok | `STOK` | `/stok/` |
| Modelhane | `MODELHANE` | `/modelhane/` |
| Siparişler | `SIPARIS` | `/siparis/` |

## Yetki davranışı

019 migration’ı `ADMIN`, `SA`, `STOK_YONETICI`, `MODELHANE_YONETICI` ve `SIPARIS_YONETICI` rollerini tanımlar. `ADMIN` Faz 1 modüllerinde tam yetkiye, `SA` salt okunur yetkiye, ilgili operasyon rolleri ise kendi modüllerinde tam yetkiye sahip olur. Kullanıcının `Tbl_900_Kullanicilar.YetkiKodu` değeri bu rollerden biri ise uygun `Tbl_900_KullaniciRol` bağlantısı otomatik eklenir.

Kullanıcı `USER` rolündeyse modüllerin görünmemesi beklenen yetki davranışıdır. Bu kullanıcıya erişim vermek için `Tbl_900_KullaniciYetki` veya `Tbl_900_KullaniciRol` üzerinden açıkça yetki atanmalıdır. Yetki değişikliğinden sonra Flask uygulamasını yeniden başlatın, kullanıcıdan çıkış-giriş yapmasını isteyin ve tarayıcıyı yenileyin.

## Kontrol sorguları

Menü kayıtlarını kontrol etmek için:

```sql
SELECT MenuID, ParentMenuID, MenuAdi, MenuKodu, MenuUrl, MenuSirasi, AktifMi
FROM Tbl_900_Menu
WHERE MenuKodu IN ('STOK', 'MODELHANE', 'SIPARIS')
ORDER BY MenuSirasi, MenuID;
```

Admin ve rol yetkilerini kontrol etmek için:

```sql
SELECT RolKodu, ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor, AktifMi
FROM Tbl_900_SistemRoluYetki
WHERE ModulKodu IN ('STOK', 'MODELHANE', 'SIPARIS')
ORDER BY RolKodu, ModulKodu;
```

Kullanıcı bazlı rol bağlantılarını kontrol etmek için:

```sql
SELECT User_Id, RolKodu, BirincilMi, AktifMi
FROM Tbl_900_KullaniciRol
WHERE AktifMi=1
ORDER BY User_Id, RolKodu;
```

Blueprint route’ları uygulamaya kayıtlı olmalıdır. Faz 1 ekranları şu adreslerden doğrudan da açılabilir: `/stok/`, `/modelhane/`, `/siparis/`, `/siparis/alinan`, `/siparis/verilen`.
