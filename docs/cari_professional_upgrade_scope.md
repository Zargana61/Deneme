# Cari Profesyonelleştirme Kapsamı

## Mevcut mimari bulguları

`Tbl_100_Cari` mevcut cari kart ana tablosudur. Cari servisinde kayıt ve güncelleme sorguları sabit kolon seti kullanır: cari tipi, cari kodu, şahıs/firma bilgileri, adres, vergi bilgileri, e-fatura bilgileri, risk limiti, vade, döviz, ödeme tipi/şekli, plasiyer, durum ve açıklama.

Cari adresleri `Tbl_101_CariAdres`, iletişimleri `Tbl_103_Iletisim` tablosunda tutulmaktadır. Tanım tabloları beyaz listeyle yönetilmektedir. İletişim varsayılan kuralı cariID + iletisimTipID kapsamına güncellenmiştir.

Fatura modülü şu anda `INVOICE_SEED` isimli bellek içi liste kullanmaktadır. Fatura yeni kaydı cari ve fatura adresini alarak bu listeye ekler; kalıcı fatura başlığı/satır tablosu bulunmamaktadır. Ayrı bir cari hareket modülü de mevcut dosya ağacında bulunmamaktadır.

## Profesyonel hedef mimari

1. Cari kart güncel ana kayıttır; pasif cari silinmez ve yeni işlemlerde kullanılamaz.
2. Cari değişiklikleri `Tbl_100_CariDegisiklikLog` ile before/after JSON, kullanıcı, tarih ve neden bilgisiyle denetlenir.
3. Fatura başlığı ve hareket kayıtlarında cari adı, vergi bilgileri, fatura adresi, para birimi, ödeme koşulu ve vergi statüsü belge anındaki snapshot olarak saklanır.
4. Döviz ve ödeme tipi cari için varsayılan olabilir; belge oluştururken değiştirilebilir ve seçilen değer snapshot’a kopyalanır.
5. KDV oranı cari kartta tek oran olarak tutulmaz. Cari kartta vergi statüsü, istisna ve tevkifat varsayılanları tutulabilir; uygulanan oran belge/satır seviyesinde saklanır.
6. Fatura ve hareket kayıtları cari kart sonradan değişse bile değişmez kalır.

## Uygulama sırası

Önce idempotent MariaDB migration hazırlanacak, ardından servis katmanı ve cari ekranı eklenecek. Fatura modülünün bellek içi seed yapısı korunarak snapshot sözleşmesi ve servis yardımcıları eklenebilir; gerçek kalıcı fatura tabloları bulunmadığı için bu aşamada migration, belge snapshot tablolarını ve fatura kayıtlarını açık biçimde ayırmalıdır.
