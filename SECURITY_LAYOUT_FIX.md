# Parazit ERP — Yetki ve Modül Layout Düzeltmesi

## Kök neden

Stok ve cari modüllerindeki tüm liste, detay ve form şablonları `adminpanel/layout_admin_pro.html` şablonunu kalıtıyordu. Bu nedenle route doğru çalışsa bile ekran, admin panelinin sabit sidebar ve yönetim navigasyonu ile render ediliyordu. Bu durum doğrudan bir rota yetki bypass'ı olmasa da normal ERP modüllerinin admin arayüzüyle karışmasına ve yönetim ekranı görünürlüğünün yanlış oluşmasına neden oluyordu.

## Uygulanan düzeltmeler

1. `stok/templates/stok/*.html` ve `cari/templates/cari/*.html` şablonları `templates/layout.html` normal ERP shell'ine geçirildi.
2. Normal ERP layout'una child şablonların `extra_css` ve `extra_js` bloklarını çalıştırma desteği eklendi.
3. Stok ve cari bileşenleri için admin sidebar CSS'inden bağımsız `static/css/erp-modules.css` oluşturuldu.
4. Admin paneli erişimi merkezi `is_admin_user()` kontrolüne bağlandı. Yalnızca kullanıcı adı normalize edildikten sonra `admin` veya `sa` olan hesaplar admin paneline girebilir.
5. `YetkiKodu=ADMIN` veya `YetkiKodu=SA` değerinin tek başına admin paneline erişim sağlaması engellendi.
6. Ana yönlendirme, dashboard koruması, admin blueprint koruması, admin API kontrolleri, alt admin route dekoratörü ve sidebar yönetici bağlantısı aynı kullanıcı adı politikasına getirildi.
7. Login sırasında session'a formdaki ham değer yerine veritabanından dönen normalize edilmiş kullanıcı adı yazıldı.
8. Stale session kontrolü `user_id` ve `kullanici_adi` anahtarlarını birlikte arayacak şekilde sıkılaştırıldı.

## Doğrulama

- Python `compileall`: başarılı.
- Proje testleri: **10 başarılı**.
- Ek güvenlik/layout senaryoları: başarılı.
- Anonim kullanıcının `/stok/` erişimi login'e yönleniyor.
- Normal kullanıcının `/stok/` ve `/cari/` ekranları 200 dönüyor ve `admin-sidebar` / `admin-container` içermiyor.
- Normal kullanıcı, `YetkiKodu=ADMIN` olsa bile `/admin/` erişiminde dashboard'a yönleniyor.
- Gerçek `admin` kullanıcısı admin panelini açabiliyor ve normal stok ekranını admin shell'i olmadan görebiliyor.
- Gerçek `admin` kullanıcısı `/dashboard` adresine gittiğinde `/admin/` adresine yönleniyor.

Ek test kaynağı `tests/test_security_layout_fix.py` dosyasında bulunmaktadır.
