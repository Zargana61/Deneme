# Kullanıcı Yetki Modeli — Doğrulama Notu

## Durum

Granüler kullanıcı-modül-işlem yetkilendirmesi uygulanmıştır. Normal kullanıcıların ERP operasyonlarına erişimi artık yalnızca `USER` rolüyle sınırlı değildir; her kullanıcı için `Görüntüle`, `Ekle`, `Güncelle`, `Sil`, `Export` ve `Rapor` kararları ayrı ayrı atanabilir.

## Uygulanan bileşenler

| Bileşen | Durum |
|---|---|
| Merkezi `services/permission_service.py` | Tamamlandı |
| `requires_permission` route decorator’ı | Tamamlandı |
| MariaDB/MySQL migration `014_kullanici_islem_yetkileri.sql` | Hazır |
| Admin `Kullanıcı İzinleri` ekranı | Tamamlandı |
| Admin kullanıcı listesi bağlantısı | Tamamlandı |
| Cari ve Cari Hareket UI işlem ayrımı | Tamamlandı |
| Fatura, stok, sipariş ve Mail Desk UI işlem ayrımı | Tamamlandı |
| Eski Yetki Matrisi yönlendirmesi | Tamamlandı |
| Admin mutasyonlarında aktif template CSRF uyumu | Tamamlandı |

## Otomatik doğrulama

Aşağıdaki komutlar proje kökünde çalıştırılmıştır:

```bash
python3 -m py_compile $(find . -type f -name '*.py' -not -path './.venv/*')
pytest -q
git diff --check
```

Sonuç: **114 test başarılı**, Python derlemesi başarılı ve diff biçim kontrolü temizdir. Testler arasında AI CSRF/upload güvenliği, kullanıcı-modül izin önceliği, route erişim reddi, canlı admin template render’ı ve normal kullanıcının admin erişim reddi bulunur.

## Kurulum

Üretim veya staging veritabanında migration bir kez uygulanmalıdır:

```bash
mysql -u KULLANICI -p parazit_erp < migrations/014_kullanici_islem_yetkileri.sql
mysql -u KULLANICI -p parazit_erp < migrations/015_modul_menuleri.sql
```

`014` kullanıcı-modül işlem yetkisi tablosunu, `015` ise dinamik sol menünün kullandığı eksik veya pasif modül kayıtlarını oluşturur. `015` mevcut tabloları silmez; Cari Kartlar, Cari Hareketler, Faturalar, Stok, Siparişler, Modelhane, Fason, Üretim, Mail Desk, Raporlar ve Ayarlar kayıtlarını eksikse ekler, mevcutsa aktif ve doğru URL ile eşitler.

Migration’lardan sonra şu sorguyla kontrol edin:

```sql
SELECT MenuID, ParentMenuID, MenuAdi, MenuKodu, MenuUrl, AktifMi
FROM Tbl_900_Menu
WHERE AktifMi = 1
ORDER BY MenuSirasi, MenuID;
```

Migration uygulanmadan önce eski `YetkiKodu` fallback davranışı korunur. Migration sonrasında açık kullanıcı-modül satırı o modül için kesin karar olur. `admin` ve `sa` sistem kullanıcıları ayrı admin erişim kuralıyla çalışır. Modelhane mevcut menü tablosundaki aktif bir modül olarak kullanıcı izinleri listesinde `MODELHANE` koduyla yer alır.

## İzinlerin sıfır görünmesi için düzeltme

İlk sürümde kullanıcı izinleri ekranı `Goruntule`, `Ekle`, `Guncelle`, `Sil`, `Export` ve `Rapor` alan adlarını gönderirken backend yalnızca büyük harfli işlem kodlarını bekliyordu. Bu nedenle kutular işaretli görünse bile kayıt sırasında değerler sıfıra dönüşebiliyordu. Güncel sürüm her iki adlandırma biçimini de kabul eder.

Güncel kodu kurduktan sonra izin ekranında ilgili modülü yeniden kaydedin. Daha önce `User_Id=9` için oluşturulmuş tüm modül satırlarına seçili altı izni topluca vermek isterseniz, yalnızca bu kullanıcıyı hedefleyen şu komutu çalıştırabilirsiniz:

```sql
UPDATE Tbl_900_KullaniciYetki
SET Goruntule=1, Ekle=1, Guncelle=1, Sil=1, Export=1, Rapor=1, AktifMi=1
WHERE User_Id=9;
```

Bu komut kullanıcı `9` içindeki mevcut satırları düzeltir; başka kullanıcıları etkilemez. Uygulama girişinden sonra sol menüdeki görünürlük için özellikle `Goruntule=1` ve `AktifMi=1` koşulları gereklidir.

## Devreye alma önerisi

Önce staging ortamında bir read-only test hesabı, yalnızca Cari ekleme yetkili bir hesap ve Cari Hareket ekleme/güncelleme yetkili bir hesapla uçtan uca test yapılmalıdır. Kullanıcı izinleri ekranından yazma yetkileri tek tek açılmalı; `Sil` ve finansal iptal yetkileri yalnızca sorumlu personele verilmelidir.

Stok modülü geçici/erken aşamada olduğundan izin altyapısı hazır olsa da stok hareketleri, depo transferleri, maliyet ve dönem kapanışı tamamlanmadan üretim muhasebesinde tam yetkili kullanıma alınmamalıdır.
