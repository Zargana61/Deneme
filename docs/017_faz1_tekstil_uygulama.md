# Faz 1 Tekstil Uygulama Notları

Bu sürümde mevcut SQL şeması tek kaynak kabul edilir. Yeni ürün türü veya stok alt grup tablosu oluşturulmaz.

## Gerçek veri sözleşmesi

- Stok kartı: `Tbl_200_Stoklar`
- Ürün türü: `Tbl_200_Stoklar.UrunTuru` metin alanı
- Stok tipi: `Tbl_201_StokTipleri`
- Stok grubu: `Tbl_201_StokGruplari`
- Ölçü birimi: `Tbl_201_OlcuBirimleri`
- Renk, beden ve kavala: `Tbl_202_*`
- Model ve SKU: `Tbl_203_*` ve `Tbl_204_*`

Ürün türleri Admin ekranında ayrı kayıt tablosu olarak yazılmaz. Admin ekranı mevcut `Tbl_200_Stoklar.UrunTuru` değerlerini yalnızca listeler. İlk ürün türü, stok kartı açılırken metin olarak girilebilir; daha sonra aynı değer stok formundaki öneri listesinde görünür.

## Uygulama sırası

Mevcut veritabanınızda önemli Faz 1 verileri varsa reset migration’ı çalıştırmayın. Güncel uygulama ZIP’ini kurup Flask’ı yeniden başlatmanız yeterlidir. Eski `Tbl_201_UrunTurleri` araması uygulamadan kaldırılmıştır.

Sıfırdan kurulum özellikle isteniyorsa ve ilgili Faz 1 verilerinin silinmesi onaylandıysa dosyalar şu sırayla çalıştırılır:

```text
migrations/017_tekstil_master_data.sql
migrations/018_siparis_kalici.sql
migrations/019_faz1_menu_izinleri.sql
```

`migrations/020_admin_stok_tanimlari_onarim.sql` artık bilinçli olarak yalnızca bilgilendirme sorgusudur; yeni tablo oluşturmaz ve çalıştırılması gerekmez.

## Kullanım akışı

Önce Admin Paneli’nden Stok Tipi, Stok Grubu ve Ölçü Birimi kayıtlarını oluşturun. Ardından `/stok/` ekranında yeni hammadde kartını açın. Ürün türü mevcut değerlerden seçilebilir veya ilk kez kullanılıyorsa metin olarak girilebilir. Stok tipi, stok grubu ve ölçü birimi açılır listelerinden seçilir. Tanım gruplarındaki `SiraNo` alanı kullanıcıdan alınmaz; yeni kayıtta sistem tarafından ilgili tablonun en yüksek sıra numarasının bir fazlası atanır.

`...` bağlantıları yalnızca kısa yol olarak bırakılmıştır; kullanıcı deneyimini değiştirecek başka bir menü metni eklenmemiştir.

## Doğrulama

Python sözdizimi, Jinja şablonları, Faz 1 route kayıtları ve mevcut test paketi güncel kaynak üzerinde kontrol edilmelidir. Canlı MariaDB bağlantısı olmadan veritabanı migration’ının uygulanmış olduğu doğrulanamaz; migration çalıştırma sonrası Admin ve Stok ekranında gerçek verilerle kontrol yapılmalıdır.

## Sonraki adım

Bu temel akış doğrulanmadan yeni sipariş, üretim veya maliyet ekranı eklenmemelidir.

