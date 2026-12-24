# Mail Desk Firma Kontakları Manuel Doğrulama

Firma detayındaki **Firma Kontakları** tablosunda e-posta, mobil ve telefon kanalları varsayılan olarak `Bekliyor` durumunda görünür. Bu durum, kanalın henüz yetkili kullanıcı tarafından kontrol edilmediğini ifade eder; sistem dış servise doğrulama kodu göndermez.

Yazma yetkisi olan kullanıcı, ilgili satırdaki **Doğrula** düğmesine basarak kanalın firma tarafından kontrol edildiğini kaydedebilir. İşlemden önce onay sorulur. Karar kaydedildiğinde `dogrulandiMi=1`, `dogrulamaTarihi=CURRENT_TIMESTAMP` olarak güncellenir ve durum `Doğrulandı` olur.

Doğrulama hatalıysa aynı satırdaki **Kaldır** düğmesi kullanılabilir. Bu durumda `dogrulandiMi=0`, `dogrulamaTarihi=NULL` yapılır ve durum tekrar `Bekliyor` olur.

Her iki karar da `Tbl_100_CariDegisiklikLog` tablosuna `CONTACT_CHANNEL_VERIFY` veya `CONTACT_CHANNEL_UNVERIFY` işlem koduyla audit kaydı olarak yazılır. İşlemler yalnızca Mail Desk yazma yetkisi bulunan kullanıcılar için görünür; salt-okuma kullanıcıları durumu görebilir ancak değiştiremez.
