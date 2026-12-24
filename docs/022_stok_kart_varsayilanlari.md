# 022 — Stok kartı varsayılanları

Bu migration yalnızca mevcut `Tbl_200_Stoklar` tablosuna yeni stok kartı bilgilerini ekler; mevcut stok, cari ve fatura kayıtlarını silmez. Eklenen alanlar `KdvID`, `MinMiktar`, `MaxMiktar`, `PerakendeIskonto`, `ToptanIskonto` ve `FiyatlandirmaKodu` alanlarıdır.

`KdvID`, Admin Paneli → Merkezi Tanımlar → KDV Tanımları grubundaki `Tbl_900_KdvTanimlari.KdvID` değerini taşır. Stok seçildiğinde fatura satırına bu tanıma ait KDV oranı varsayılan olarak gelir; kullanıcı fatura satırında farklı bir KDV seçebilir.

`FiyatlandirmaKodu`, ileride oluşturulacak fiyat tablosuna bağlanacak anahtardır. Bu aşamada fiyat tablosu veya varsayımsal bir fiyat kolonu oluşturulmaz. Stok kartındaki fiyatlandırma kodu fatura satırına bilgi olarak taşınır; fiyat tablosu oluşturulduğunda aynı stok ve fiyatlandırma kodu üzerinden birim fiyat otomatik doldurulacak, kullanıcı yine değiştirebilecektir.

Fiyatlandırma kodu `PERAKENDE` içeriyorsa perakende iskonto, `TOPTAN` içeriyorsa toptan iskonto fatura satırına varsayılan olarak gelir. Kullanıcı bu oranı fatura girişinde değiştirebilir. Min–max miktar alanları iki ondalık hassasiyetindedir ve min değer max değerden büyük olamaz; iskonto oranları da 0–100 aralığında iki ondalık hassasiyettedir.

`migrations/022_stok_kart_varsayilanlari.sql` mevcut tabloya kolonları yalnızca bulunmuyorsa ekler. Önceki reset migration’ları bu değişiklik için çalıştırılmamalıdır.
