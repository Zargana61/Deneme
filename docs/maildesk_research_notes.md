# Parazit Mail Desk Derin Analiz Notları

## Resmi kaynak bulguları

### OWASP Secrets Management Cheat Sheet
Kaynak: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html

- Secret yönetiminde least privilege uygulanmalı; her mühendis veya yönetici tüm secret’ları okuyamamalı.
- Secret yaşam döngüsü creation, rotation, revocation ve expiration aşamalarından oluşur.
- Secret’lar mümkünse belirli bir süre sonunda expire olacak şekilde tasarlanmalı ve düzenli rotate edilmelidir.
- Secret yönetimi; oluşturma, tüketme, arşivleme, rotation ve silme zamanını, aktörü, kullanım amacını ve sorumlusunu audit edebilmelidir.
- Secret’lar düz metin aktarılmamalı; TLS kullanılmalıdır.

### Microsoft Learn – IMAP/POP/SMTP için OAuth
Kaynak: https://learn.microsoft.com/en-us/exchange/client-developer/legacy-protocols/how-to-authenticate-an-imap-pop-smtp-application-by-using-oauth

- Microsoft 365 / Outlook.com için SMTP OAuth desteği bulunmaktadır.
- Uygulama kaydı, access token alma ve token ile bağlantıyı authenticate etme adımları gerekir.
- SMTP AUTH kapsamı `https://outlook.office.com/SMTP.Send` olarak belirtilmiştir.
- Uzun süreli çalışma için `offline_access` ve refresh token akışı kullanılabilir.
- Microsoft 365 entegrasyonu yalnızca kullanıcı adı/parola alanlarından ibaret değildir; OAuth/Entra uygulama kaydı, izinler ve yönetici onayı tasarlanmalıdır.

## Kod inceleme sırasında not edilen teknik noktalar

- Mevcut `maildesk/email_provider.py` yalnızca SMTP sağlayıcısını ve ortam değişkenlerini destekliyor; DB tabanlı ayar, bağlantı test endpoint’i, OAuth, SSL modu, provider health veya rotation yok.
- `process_maildesk_outbox()` kuyruk kayıtlarını seçiyor ancak claim/lease veya satır bazlı gönderim sahipliği görünmüyor; iki worker aynı mesajı eşzamanlı gönderebilir.
- `Tbl_109_CariGonderimDenemesi` ve `Tbl_111_CariMesajAudit` retry/audit temelini sağlıyor; fakat inbound mail, bounce/webhook, idempotency ve worker lease alanları yok.
- `Tbl_106_CariPaylasimTercihi` şemada mevcut; mevcut servis/arayüz akışında izin politikası kararına bağlanmış görünmüyor.
- Ek dosya akışında allowlist, imza kontrolü, SHA-256, UUID storage key ve webroot dışı saklama var; antivirüs/CDR/DLP ve asenkron tarama bulunmuyor.
- Admin Sistem Ayarları ekranında SMTP tabı görsel form olarak mevcut; alanlar sabit örnek değerlerle doldurulmuş, gerçek kaydetme/test API’sine bağlı değil.
- Admin panel erişimi uygulamada gerçek `admin`/`sa` hesabı kontrolüyle korunuyor; SMTP gibi yüksek etkili ayarların yalnızca bu iki sistem hesabına bırakılması uygun.
- Mevcut test paketi 79 testi başarıyla tamamladı; ancak bu test sonucu SMTP’nin gerçek ağ, worker yarış koşulu, secret redaction, bağlantı test timeout’u veya üretim teslimatını kanıtlamaz.

## Teslimat ve sağlayıcı bulguları

### Google Gmail Sender Guidelines
Kaynak: https://support.google.com/mail/answer/81126?hl=en

- Tüm göndericiler için SPF veya DKIM; yüksek hacimli göndericiler için SPF, DKIM ve DMARC beklenmektedir.
- TLS ile gönderim, domain kimlik doğrulaması ve düşük spam oranı teslimat için temel kontrollerdir.
- DMARC’ta From domain ile SPF/DKIM doğrulama domaininin hizalı olması gerekir.
- Google, gönderici domaini için DMARC raporlarının izlenmesini tavsiye eder; bu, yanlış yapılandırma ve impersonation tespitine yardım eder.

### Microsoft Graph sendMail
Kaynak: https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0&tabs=http

- Graph `sendMail` JSON veya MIME formatını destekler.
- JSON formatında dosya eki gönderilebilir; MIME formatında header/MIME içeriği base64 olarak taşınır.
- Gönderim Sent Items’a kaydedilir veya önce draft oluşturulup sonra gönderilebilir.
- Bu model, Microsoft 365 kullanan müşteriler için SMTP kullanıcı adı/parola yerine OAuth/Graph adaptörünün eklenmesini mantıklı bir ikinci sağlayıcı yapar.

## 2026-08-20 Fernet ve OWASP doğrulama notları

- Cryptography resmi Fernet dokümantasyonuna göre Fernet authenticated symmetric cryptography sağlar; token değiştirilemez veya anahtar olmadan okunamaz.
- Fernet token içinde oluşturulma zamanı plaintext olarak bulunur; SMTP parolasının kendisi plaintext değildir ancak token metadata’sı zaman bilgisi taşır.
- `decrypt(ttl=None)` varsayılan olarak token yaşını sınırlamaz; parola secret için TTL kullanmak yerine DB erişimi ve key lifecycle kontrolü gerekir.
- `MultiFernet` ilk anahtarla yeni token üretir, listedeki anahtarlarla deşifre eder ve `rotate()` ile eski token’ları yeni anahtara geçirir. Bu nedenle mevcut tek anahtarlı `MAIL_SMTP_ENCRYPTION_KEY` tasarımının sonraki fazda key ring / `secretVersion` ile genişletilmesi önerilir.
- OWASP Secrets Management Cheat Sheet secret yönetiminin merkezileştirme, standardizasyon, erişim kontrolü, audit, rotation ve revocation yaşam döngüsüyle ele alınmasını önerir.
- Mevcut uygulamadaki Fernet mekanizması plaintext DB saklamasını engeller ve public config redaction uygular; ancak anahtar rotation için eski anahtarların kontrollü tutulduğu bir key ring, secret version uyumluluk kontrolü ve rotation audit endpoint’i henüz bulunmamaktadır.
- Resmi kaynaklar: https://cryptography.io/en/latest/fernet/ ve https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html

## MariaDB ve Gmail teslimat doğrulaması

- MariaDB resmi `ALTER TABLE` dokümantasyonu tablo yapısı ve indeks değişikliklerinin DDL lock/online DDL davranışıyla birlikte değerlendirilmesi gerektiğini belirtir. `LOCK=NONE` bazı işlemlerde mümkün olsa da operasyonun desteklemediği durumda hata alınabilir; üretim migration’ı önce staging’de ve düşük trafik penceresinde denenmelidir.
- Mevcut `008_maildesk_outbox_hardening.sql` kolonları INFORMATION_SCHEMA ile kontrol ederek idempotent davranır; ancak `ALTER TABLE` lock etkisi ve indeks oluşturma süresi için büyük üretim tablolarında ayrıca bakım planı gerekir.
- Google Gmail resmi sender guidelines sayfasına göre tüm göndericiler için SPF veya DKIM, bulk göndericiler için SPF, DKIM ve DMARC; ayrıca TLS bağlantısı ve From domain ile SPF/DKIM domain hizalaması teslimat için önemlidir. DMARC raporlarının izlenmesi impersonation ve yanlış yapılandırma tespitine yardım eder.
- Kaynaklar: https://mariadb.com/docs/server/reference/sql-statements/data-definition/alter/alter-table ve https://support.google.com/mail/answer/81126?hl=en

## Sunum diyagram doğrulaması

SMTP control plane diyagramı; Admin Dashboard, config API, validation, Fernet key ring, DB profile, outbox worker, SMTP provider, audit logs ve SPF/DKIM/DMARC health check ilişkilerini okunabilir biçimde gösterir. Outbox lifecycle diyagramı; DRAFT, QUEUED, PROCESSING, RETRY, FAILED ve SENT durumlarını; claim/lease alanlarını ve stuck recovery akışını görünür kılar. Her iki PNG sunum varlığı görsel olarak doğrulandı.
