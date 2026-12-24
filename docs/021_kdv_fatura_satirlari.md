# 021 — Fatura satırları ve KDV tanımları

Bu değişiklik, mevcut `Tbl_200_Stoklar`, `Tbl_201_OlcuBirimleri` ve `Tbl_301_CariHareketSatir` tablolarını korur. Fatura satırında stok seçildiğinde mevcut `stokID` alanı gerçek `Tbl_200_Stoklar.StokID` değerine bağlanır; stok kodu, ürün adı ve ölçü birimi kodu stok kartından okunur.

KDV tanımları için açıkça istenen yeni `Tbl_900_KdvTanimlari` tablosu `migrations/021_kdv_tanimlari.sql` dosyasında oluşturulur. Tabloda KDV kodu, KDV oranı, aktiflik, sıra numarası ve oluşturulma tarihi bulunur; gereksiz `KdvAdi` alanı yoktur. Oranlar otomatik varsayım olarak eklenmez; yönetici, **Admin Paneli → Merkezi Tanımlar → KDV Tanımları** ekranından işletmenin geçerli KDV kod ve oranlarını girer.

KDV oranı Admin ekranında ve fatura combobox’ında yalnız oran olarak görünür; örneğin `3,00%`. KDV ve iskonto oranları iki ondalıkta tutulur ve gösterilir. Seçilen KDV oranı, mevcut gerçek şemaya uyumlu olarak satırdaki `Tbl_301_CariHareketSatir.kdvOrani` alanına snapshot olarak yazılır; `Tbl_301` içine varsayımsız yeni kolon eklenmez.

TL işlemlerinde parasal tutar ve miktar alanları iki, yabancı para işlemlerinde parasal tutar ve miktar alanları dört ondalıkla biçimlendirilir. İskonto oranı ve KDV oranı her iki para biriminde de iki ondalık kalır. Stok kodu/ürün-hizmet alanları uzun; birim ve iskonto alanları daha dar tutulur. Fatura satır tablosu yatay kaydırma oluşturmadan mevcut içerik alanına sığacak sabit kolonlarla düzenlenmiştir.

Migration yalnızca yeni KDV tablosunu oluşturur ve daha önce 021 sürümü `KdvAdi` ile çalıştırıldıysa bu gereksiz kolonu kaldırır. Mevcut cari, stok veya fatura verilerini silmez ve diğer tabloları değiştirmez.
