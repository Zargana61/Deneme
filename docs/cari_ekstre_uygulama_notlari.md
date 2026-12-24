# Cari Bakiye ve Ekstre Uygulama Notları

## Ekran ayrımı

Cari listesinde **Bakiye** bağlantısı cari kartın aylık icmaline, **Ekstre** bağlantısı ise standart borç/alacak hareket dökümüne açılır. **Detay** bağlantısı kimlik, vergi, adres, iletişim, iş akışı ve bakiye özetini aynı cari kart ekranında gösterir.

## Bakiye ve aylık icmal

İcmal, hareketlerin `tutarTL` alanını esas alır. Dövizli cari hareketlerde bu değer, hareketin kaydedildiği kur snapshot’ına göre hesaplanan TL karşılığıdır. Her ay için fatura, tahsilat, tediye, çek/senet, kredi ve diğer hareketler ayrı sütunlarda gösterilir. Net sütun, ilgili ayın borç toplamından alacak toplamının çıkarılmasıyla hesaplanır.

| Kavram | Anlamı |
| --- | --- |
| Toplam Borç | Dönem öncesi açılış borcu + seçilen dönemdeki borç hareketleri |
| Toplam Alacak | Dönem öncesi açılış alacağı + seçilen dönemdeki alacak hareketleri |
| Borç Bakiyesi | Toplam borç toplam alacaktan büyükse aradaki fark |
| Alacak Bakiyesi | Toplam alacak toplam borçtan büyükse aradaki fark |
| Net Bakiye | Toplam borç − toplam alacak; pozitif değer borç, negatif değer alacak yönünü gösterir |

`bakiyeEtkisi=YOK` olan hareketler ve iptal edilmiş/soft-delete kayıtlar icmale ve ekstreye dahil edilmez. Böylece proforma, virman veya henüz bakiye etkisi tanımlanmamış belgeler finansal bakiye toplamını bozmaz.

## Standart ekstre

Ekstre ekranı tarih aralığı seçimine, açılış bakiyesine, belge ailesi icmaline ve yürüyen bakiyeli hareket tablosuna sahiptir. Hareket tablosunda borç ve alacak ayrı sütunlarda gösterilir; her satırdan sonra oluşan yürüyen bakiye ayrıca yazılır. Tarih aralığı değiştirildiğinde dönem öncesindeki tüm aktif hareketler açılış bakiyesi olarak hesaplanır.

## Çıktı ve e-posta

Ekstre ekranında yazdırma tarayıcının yazdırma penceresini açar ve yazdırma sırasında filtre, e-posta ve export araçları gizlenir. Dışa aktarma bağlantıları TXT, UTF-8 BOM’lu CSV, Excel `.xlsx` ve Word ile açılabilen `.doc` biçimlerini üretir. E-posta gönderimi, SMTP ayarları mevcutsa seçilen dosya biçimini ek olarak kullanır; e-posta adresi CSRF ve sunucu tarafı adres doğrulamasından geçirilir.

## Üretim önerisi

Günlük operasyon için cari kartta **Bakiye** icmali, mutabakat veya firma ile paylaşım için **Ekstre** kullanılmalıdır. Resmî mutabakat gönderiminden önce tarih aralığı kontrol edilmeli, dövizli hareketlerde TL karşılığı ve kur tarihi incelenmeli, ardından Excel veya Word çıktısı yerine arşiv politikası gerektiriyorsa CSV/TXT ham kayıt çıktısı da saklanmalıdır.
