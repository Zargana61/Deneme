# Parazit Mail Desk – Admin SMTP Tasarım Taslağı

## Karar çerçevesi

Admin Dashboard’a SMTP ayar ekranı eklemek mantıklıdır; ancak mevcut `Tbl_900_SystemConfig` tablosuna parola düz metin olarak yazılan basit bir form yapılmamalıdır. Admin ekranı, yönetim ve doğrulama yüzü olmalı; secret’ın kendisi ayrı ve kontrollü bir katmanda tutulmalıdır. Mevcut Mail Desk sağlayıcısı ortam değişkenlerine bağlı olduğundan, ekran eklenirse gönderim kodu ile ekranın aynı etkin yapılandırma kaynağını kullanması gerekir.

“Kullanıcı bazlı SMTP” ifadesi iki farklı ihtiyacı ayırmalıdır. Birinci ihtiyaç, SMTP sunucusunun kullanıcı adı/parolasıyla kurumsal bir gönderim hesabını yapılandırmaktır; bu ilk fazda yapılabilir. İkinci ihtiyaç, her ERP kullanıcısının kendi Outlook/Gmail hesabıyla göndermesidir; bu çoklu kimlik ve OAuth mimarisi gerektirir ve ilk faza alınmamalıdır.

## Uygulanabilir seçenekler

| Yaklaşım | Trade-off | Maliyet | Kurulum karmaşıklığı |
| --- | --- | --- | --- |
| Ortam değişkeni / secret store, Admin ekranında yalnızca durum ve non-secret alanlar | En güvenli ve en az kod değişikliği; fakat parola değişimi için deployment veya sistem yöneticisi gerekir | Düşük | Düşük |
| Admin ekranından non-secret SMTP ayarları + parola şifreli DB’de, master key uygulama ortamında | Kullanıcı deneyimi iyi, tek sunucuda uygulanabilir; key yönetimi, rotation ve yedekleme sorumluluğu vardır | Düşük-Orta | Orta |
| Sağlayıcı profilleri + Microsoft 365 için OAuth/Graph | Kurumsal ve kullanıcı bazlı modele en uygun; tenant onayı, token lifecycle ve provider adaptörleri gerekir | Orta/Yüksek | Yüksek |

İlk üretim fazı için dengeli yaklaşım, ikinci satırdaki şifreli DB modelidir; ancak işletim ortamı zaten Docker/container secret veya işletim sistemi secret store kullanıyorsa birinci satır güvenlik açısından daha iyi olabilir. Microsoft 365 müşterilerinde parola tabanlı SMTP yerine üçüncü satırdaki OAuth/Graph adaptörü ikinci fazda eklenmelidir.

## Önerilen ayar modeli

Secret olmayan alanlar `Tbl_900_SystemConfig` içinde tutulabilir veya daha iyi izlenebilirlik için ayrı `Tbl_900_MailProviderConfig` tablosu oluşturulabilir. Önerilen alanlar providerCode, profilAdi, host, port, securityMode (`STARTTLS`, `SSL`, `NONE`), username, fromAddress, fromName, replyTo, aktifMi, secretRef/credentialVersion, sonTestDurumu, sonTestTarihi, sonTestMesaji, guncelleyenKullaniciID ve zaman damgalarıdır. Parola veya OAuth refresh token hiçbir GET response’unda geri dönmemeli; veritabanında yalnızca AES-GCM gibi authenticated encryption ile şifreli ciphertext tutulmalı ve şifreleme anahtarı veritabanının dışında, ortam secret’ında bulunmalıdır.

İlk fazda tek etkin profil yeterlidir. Çoklu profil ve kullanıcı eşlemesi için sonraki fazda provider profile tablosuna `Tbl_900_KullaniciMailProfili` gibi bir ilişki eklenebilir. Böylece bir kullanıcı, kendi posta hesabı veya departman göndericisiyle eşlenebilir; fakat gönderici domain’i ve yetki politikası ayrıca doğrulanmalıdır.

## Admin ekranı akışı

Admin Sistem Ayarları içindeki E-Posta (SMTP) sekmesi kalabilir, fakat mevcut sabit örnek değerler kaldırılmalıdır. Formda sağlayıcı tipi, SMTP host, port, güvenlik modu, SMTP kullanıcı adı, gönderen adresi, görünen ad, Reply-To ve parola değiştirme alanı bulunmalıdır. Parola alanı boş bırakılırsa mevcut secret korunmalı; secret’ı silmek ayrı ve açık bir “Kimlik bilgisini kaldır” eylemi olmalıdır. Ekran son başarılı test zamanı, son test sonucu, etkin profil ve provider durumunu göstermelidir.

`POST /admin/api/mail/config` yapılandırmayı kaydetmeli; `POST /admin/api/mail/test-connection` ise kaydedilmemiş form değerleriyle bağlantı testi yapabilmelidir. Test varsayılan olarak yalnızca DNS/TCP/TLS/AUTH aşamalarını kontrol etmeli, e-posta göndermemelidir. Ayrı ve açıkça adlandırılmış `POST /admin/api/mail/send-test` eylemi, admin’in belirlediği test adresine gerçek ileti gönderir. Her iki endpoint CSRF, gerçek `admin`/`sa` hesabı, input validation, audit ve rate limit ile korunmalıdır.

Bağlantı testinde SSRF riski göz önünde bulundurulmalıdır. Host alanı yalnızca geçerli hostname/IP kabul etmeli, `file://` veya URL şeması reddedilmeli, varsayılan olarak loopback/link-local/cloud metadata adresleri engellenmeli ve izin verilen SMTP host/port listesi tercih edilmelidir. Kurum içi SMTP için özel private network istisnası gerekiyorsa bu istisna yalnızca SA hesabı ve audit kaydı ile açılmalıdır. Timeout kısa tutulmalı, hata mesajları secret ve token içermemeli, SMTP banner/exception metni maskelenerek gösterilmelidir.

## Konfigürasyon kaynağı ve geçiş

Geçişte `MAIL_*` ortam değişkenleri ile DB ayarlarının aynı anda farklı değer taşıması engellenmelidir. `MAIL_CONFIG_SOURCE=ENV|DB` benzeri tek bir çalışma modu seçilmeli veya güvenli kural tanımlanmalıdır. Üretimde secret store varsa secret için ENV önceliği; non-secret alanlar için DB kullanımı uygulanabilir. Admin ekranı hangi alanın etkin olduğunu açıkça göstermelidir. Aksi durumda admin ekranında kaydedilen host ile worker’ın kullandığı host farklı olabilir.

`get_mail_provider()` yerine etkin provider config’i bir servis katmanından alınmalı; `SmtpMailProvider` bu config nesnesini kullanmalıdır. STARTTLS için sertifika doğrulaması açık kalmalı, implicit TLS için `SMTP_SSL` ayrı akış olarak uygulanmalı; `use_tls` isimli tek boolean SSL ve STARTTLS ayrımını temsil etmemelidir.

## Yetki, audit ve operasyon

SMTP ayarı değiştirme, secret rotation, secret silme, bağlantı testi ve gerçek test e-postası ayrı audit olayları olmalıdır. Audit kaydında host, port, kullanıcı, sender ve işlem sonucu bulunabilir; parola, refresh token ve Authorization header bulunmamalıdır. SMTP ayarını yalnızca gerçek `admin` ve `sa` hesabına bırakmak mevcut uygulama güvenlik modeline uygundur; genel YetkiKodu ile admin paneli açılmamalıdır.

Mevcut uygulamada global CSRF koruması `cari.*` ve `maildesk.*` mutation endpoint’leriyle sınırlıdır. Admin SMTP endpoint’leri eklenirken CSRF kapsamı ayrıca `admin.*` mutation endpoint’lerini de içermeli veya admin blueprint içinde açık bir doğrulama uygulanmalıdır. Bu konu uygulanmadan SMTP kaydetme/test endpoint’i yayınlanmamalıdır.

## İlk faz kapsamı

İlk fazda tek SMTP profili, STARTTLS/SSL ayrımı, güvenli secret saklama, bağlantı testi, audit, CSRF ve outbox worker’ın aynı config servisinden beslenmesi yapılmalıdır. Kullanıcı başına ayrı posta kutusu, OAuth/Graph, inbound IMAP, bounce webhook ve gelişmiş provider health ikinci faza bırakılmalıdır.
