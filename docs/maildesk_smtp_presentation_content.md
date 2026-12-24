## Cover

# Parazit Mail Desk
## SMTP Admin Yönetimi, Fernet Güvenliği ve Üretim Kurulumu

**Teknik değerlendirme ve yol haritası**  
Ağustos 2026

## Slide 1

# Karar: SMTP yönetimi doğru temele oturdu

- Admin Dashboard üzerinden merkezi profil, bağlantı testi ve kontrollü test e-postası çalışıyor.
- Parola veritabanında düz metin değil; Fernet ciphertext olarak tutuluyor.
- Outbox claim/lease yaklaşımı iki worker’ın aynı iletiyi normal akışta göndermesini engelliyor.
- Bir sonraki olgunluk hedefi: **key rotation + re-auth + operasyon görünürlüğü**.

## Slide 2

# SMTP control plane: güvenlik sınırları net

- Admin → CSRF ve yetki kontrolü → config API → doğrulama → encrypted DB profile akışı.
- Worker yalnızca etkin profilin secret’ını çalışma anında çözüyor.
- Public config, host/port/son test gibi metadata döndürür; parola dönmez.
- DNS teslimat kontrolleri ve outbox gözlemi aynı yönetim yüzeyine bağlanmalıdır.

## Slide 3

# Migration 007: SMTP profilini tek kaynakta toplar

- `Tbl_900_MailProviderConfig`; provider, host, port, TLS modu, sender ve test metadata’sını saklar.
- `encryptedSecret` ile parola ayrı tutulur; `secretVersion` gelecekteki rotation için metadata temelidir.
- `aktifMi` merkezi profil seçimini; son test alanları operasyon görünürlüğünü sağlar.
- DB profili yoksa eski `MAIL_*` environment yapısı geriye uyumlu fallback olarak devam eder.

## Slide 4

# Migration 008: outbox’u worker yarışına dayanıklı yapar

- `claimToken`, `claimWorkerID` ve claim başlangıç zamanı ileti sahipliğini kaydeder.
- `nextAttemptAt` ile retry zamanı; `lastAttemptAt` ile gözlemlenebilirlik sağlanır.
- Stuck `PROCESSING` kayıtları lease süresi sonunda kontrollü olarak yeniden alınabilir.
- Idempotent DDL faydalıdır; büyük tabloda ALTER/indeks için staging ve bakım penceresi gerekir. [5]

## Slide 5

# Fernet: parolayı şifreler, yaşam döngüsünü yönetmez

- Fernet authenticated symmetric encryption sağlar; ciphertext değiştirildiğinde deşifre başarısız olur. [1]
- Anahtar `MAIL_SMTP_ENCRYPTION_KEY` ile uygulama ortamında tutulur; DB’ye yazılmaz.
- Token oluşturulma zamanı plaintext metadata olarak görünür; SMTP parolası görünmez. [1]
- Tek key modeli başlangıç için uygundur; kurumsal seviyede key ring ve rotation gerekir.

## Slide 6

# Key rotation: MultiFernet ile güvenli geçiş

- Yeni anahtar ilk sıraya alınır; yeni secret’lar yeni key ile şifrelenir.
- Eski anahtarlar yalnızca kontrollü deşifre/rotation penceresinde tutulur.
- Mevcut ciphertext’ler yeni key ile re-wrap edilir; ardından eski key retire edilir. [1]
- Rotation; talep, onay, test, audit ve rollback adımlarıyla işletilmelidir. [2]

## Slide 7

# Admin Dashboard: formdan control plane’e geçiş

- SMTP sağlık kartı: son test, TLS modu, bağlantı gecikmesi, worker heartbeat ve hata trendi.
- Emergency disable: gerekçeli ve audit’li gönderim kill switch’i.
- Change history: secret içeriği olmadan kim/ne zaman/ne değiştirdi görünürlüğü.
- Re-auth + SA onayı: secret değişimi ve test e-postası için ayrı güvenlik eşiği.

## Slide 8

# SMTP bağlantısı ≠ alıcı teslimatı

- TLS + AUTH başarılı olması SMTP relay’in iletiyi kabul ettiğini gösterir; mailbox teslimatını garanti etmez.
- SPF veya DKIM tüm göndericiler için; SPF + DKIM + DMARC bulk gönderim için kritik kontrollerdir. [3]
- DMARC alignment ve raporlar spoofing/yanlış yapılandırma görünürlüğünü artırır. [3]
- Dashboard’a read-only SPF/DKIM/DMARC health check ve bounce görünürlüğü eklenmelidir.

## Slide 9

# Üretim kurulumu: güvenli sırayla ilerleyin

- Önce staging: migration’ları iki kez çalıştırın, idempotency ve lock etkisini ölçün.
- Üretimde `007` sonra `008` migration’ını uygulayın; schema preflight ile kolon ve indeksleri doğrulayın.
- Fernet key’i secret manager veya işletim sistemi secret store ile tanımlayın; kaynak kod/DB/backup içine koymayın.
- Admin bağlantı testi → tek test e-postası → worker limit=1 → kademeli outbox açılışı sırasını izleyin.

## Slide 10

# Önceliklendirilmiş yol haritası

- **P0:** MultiFernet key ring, re-auth/çift onay, DNS çözümleme + egress allowlist, merkezi rate limit.
- **P1:** Health dashboard, config rollback, emergency disable, DLQ/retry operasyon ekranı.
- **P2:** SPF/DKIM/DMARC teşhisi, OAuth/Graph provider, bounce/webhook lifecycle, güvenli link paylaşımı.
- Sonuç: Mevcut tasarım güvenli çekirdektir; sonraki değer artışı operasyon ve key lifecycle olgunluğundan gelir.

## Slide 11

# Kaynaklar ve kapanış

[1] Cryptography Fernet Documentation  
[2] OWASP Secrets Management Cheat Sheet  
[3] Google Email Sender Guidelines  
[4] Microsoft Graph sendMail Documentation  
[5] MariaDB ALTER TABLE Documentation

**Parazit Mail Desk: güvenli konfigürasyon, izlenebilir gönderim, kontrollü büyüme.**
