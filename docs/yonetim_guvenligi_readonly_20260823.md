# Parazit ERP Yönetim Güvenliği Güncellemesi

Bu paket, `parazit_erp_cari_hareketler_yardim_merkezi_20260822.zip` temel alınarak hazırlanmıştır. Yardım Merkezi içeriği korunmuş, tekstil stok Faz 1 uygulama dosyaları bu güvenlik paketine eklenmemiştir. Mevcut geçici stok modülü ve önceki cari hareketler kapsamı korunur; Faz 1 stok geliştirmesi ayrıca yetkilendirme sonrasında başlatılmalıdır.

## Yetki matrisi

| Alan | ADMIN | SA | Normal kullanıcı |
|---|---|---|---|
| Giriş sonrası panel | `/admin/` | `/sa/` | `/dashboard` |
| Admin Paneli görüntüleme | Evet | Evet, salt-okunur | Hayır |
| ERP modüllerine geçiş | Evet | Evet, salt-okunur | Atanmış izin kadar |
| Kullanıcı ekleme/düzenleme/pasife alma | Evet, normal kullanıcılar | Hayır | Hayır |
| Rol tanımı ve operasyon rolü atama | Evet | Hayır, yalnız görüntüleme | Hayır |
| Kullanıcı işlem izinleri | Evet | Hayır, yalnız görüntüleme | Hayır |
| Merkezi tanımlar, SMTP, sistem ayarları ve yedekleme | Evet | Hayır, yalnız görüntüleme | Hayır |
| Kritik olay denetimi | Görüntüleme kapsamı | SA panelinde denetim | Hayır |

SA için salt-okunurluk yalnızca arayüzdeki düğmeleri gizlemekten ibaret değildir. Admin ve ERP blueprint’lerindeki veri değiştiren HTTP istekleri merkezi middleware ile reddedilir; route seviyesindeki izin kontrolleri de SA için yalnızca `GORUNTULE`, `EXPORT` ve `RAPOR` aksiyonlarını kabul eder.

## Rol Yönetimi

`Rol Yönetimi` bağlantısı ADMIN ve SA oturumlarında görünür. ADMIN operasyon rolleri oluşturabilir, yeniden adlandırabilir, silebilir ve normal kullanıcılara atayabilir. `SA` aynı sayfayı inceler; mutation düğmeleri ve toplu atama alanları gösterilmez. `SA` veya `ADMIN` sistem rollerinin hesabı genel kullanıcı düzenleme ve rol atama akışlarından değiştirilemez.

## Admin kendi parola değişikliği

ADMIN kullanıcısı **Kullanıcı Yönetimi → Kendi Parolamı Değiştir** düğmesini kullanır. Akış mevcut parolayı doğrular, yeni parolayı iki kez alır, en az 12 karakter şartını uygular, parola hash’ini günceller ve başarısız giriş sayaçlarını sıfırlar. Genel kullanıcı düzenleme endpoint’i sistem hesabını değiştiremez. Audit kaydında parola veya parola hash’i tutulmaz.

## Kurulum

Önce mevcut proje ve veritabanı için normal yedeğinizi alın. Arşivi Fedora cihazınızda proje klasörüne açın; veritabanı tablolarını silmeden yalnızca bu paketin içerdiği uygulama dosyalarını kullanın. Ortam değişkenlerini mevcut kurulumunuzdaki değerlerle ayarlayıp uygulamayı daha önce kullandığınız sanal ortam ve başlatma betiğiyle yeniden başlatın. Tarayıcıda oturumu kapatın, tekrar giriş yapın ve gerekirse zorunlu önbellek yenilemesi uygulayın.

Bu paket yeni bir veritabanı migration’ı gerektirmez. Uygulamanın kullandığı mevcut `Tbl_900_Kullanicilar`, rol, yetki, audit ve menü tabloları korunur. Parola değişikliği sırasında düz metin parola SQL’e veya log’a yazılmaz.

## Doğrulama

Paket çalışma kopyasında `python3 -m compileall -q .` ve `python3 -m pytest -q` başarıyla çalıştırılmıştır. Temiz Help Center temelindeki toplam test sonucu **146 başarılı test**tir. Paketleme öncesinde runtime ve duplicate admin layout, kullanıcı yönetimi ve rol yönetimi şablonları byte düzeyinde senkronlanmıştır.
