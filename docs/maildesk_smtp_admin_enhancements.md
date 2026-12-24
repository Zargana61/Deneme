# Parazit Mail Desk SMTP Admin Dashboard – Güvenlik ve Özellik Yol Haritası

## Yönetici özeti

Mevcut tasarım, **ilk üretim seviyesi merkezi SMTP profilini** karşılıyor: parola DB’de plaintext değildir, public config response’unda secret dönmez, admin/SA erişimi ve CSRF kontrolü vardır, bağlantı testi gerçek gönderimden ayrıdır ve outbox claim/lease ile güçlendirilmiştir. Bununla birlikte Fernet anahtarı tek değerli bir ortam değişkeni olarak kullanıldığı için **anahtar rotation, eski anahtarla okuma ve kontrollü geri dönüş** henüz yaşam döngüsü seviyesinde tamamlanmış değildir. Ayrıca bağlantı test rate limit’i process içi bellektedir; çok worker’lı kurulumda merkezi rate limit ve audit korelasyonu gerekir.

Önerilen sonraki aşama, mevcut SMTP formunu büyütmekten çok **SMTP Control Plane** yaklaşımına geçmektir. Bu yaklaşım; secret lifecycle, provider health, gönderim teslimatı, değişiklik geçmişi, emergency disable ve yetki ayrımını tek bir yönetim yüzeyinde toplar.

## Mevcut tasarımın güçlü ve eksik yönleri

| Alan | Mevcut durum | Değerlendirme |
| --- | --- | --- |
| DB secret saklama | Fernet ciphertext, public response redaction | İyi bir defense-in-depth katmanı; uygulama veya key erişimi ele geçirilirse tek başına yeterli değildir |
| Fernet lifecycle | Tek `MAIL_SMTP_ENCRYPTION_KEY`, `secretVersion` metadata’sı | Deşifre key version’a bağlı değil; rotation ve rollback operasyonu eksik |
| Admin erişimi | `admin`/`sa`, CSRF, audit çağrısı | MFA/yeniden kimlik doğrulama ve onay workflow’u eklenmeli |
| SMTP test | Bağlantı testi ve test e-postası ayrı | Doğru ayrım; DNS rebinding ve dağıtık rate limit güçlendirilmeli |
| Outbox | Claim token, lease, retry backoff | Üretim güvenilirliği için iyi temel; provider idempotency ve bounce lifecycle henüz eksik |
| Migration | MariaDB uyumlu, INFORMATION_SCHEMA kontrollü | Idempotent; fakat DDL lock/online DDL ve migration ledger operasyonu eklenmeli |
| Teslimat | SMTP/TLS modları var | SPF, DKIM, DMARC, domain alignment ve bounce görünürlüğü UI’a taşınmalı |

## P0 – üretim öncesi güvenlik iyileştirmeleri

### 1. Fernet key ring ve kontrollü rotation

Şu anki `MAIL_SMTP_ENCRYPTION_KEY` tek aktif anahtardır. Bu model ilk kurulum için basittir; fakat anahtar rotation sırasında eski ciphertext’in nasıl okunacağı ve hangi kayıtların hangi anahtarla yazıldığı belirgin değildir. Fernet resmi dokümantasyonu, `MultiFernet` ile ilk anahtarla yeni token üretmeyi, listedeki anahtarlarla deşifre etmeyi ve `rotate()` ile eski token’ları yeni anahtara taşımayı destekler [1].

Önerilen modelde `secretVersion` yalnızca profil güncelleme sayacı değil, **key version** ile ayrıştırılmalıdır. Üretimde örneğin `MAIL_SMTP_FERNET_KEYS` secret manager üzerinden `v3:key3,v2:key2` biçiminde sağlanabilir. Yeni kayıtlar `v3` ile şifrelenir; okuma v3, v2 ve kontrollü eski anahtarları dener; başarılı okuma eski v2 ile olduysa yazma sırasında v3’e re-wrap yapılır. Eski anahtar, tüm aktif ciphertext’ler döndürüldükten, backup/rollback penceresi kapandıktan ve audit onayı alındıktan sonra kaldırılır.

Bu değişiklik için `Tbl_900_MailProviderConfig` içine `secretKeyVersion`, `secretRotatedAt` ve `secretRotatedByUserID` alanları eklenmeli; rotation sırasında ciphertext, plaintext secret veya key material audit log’a yazılmamalıdır. DB ciphertext’in kopyalanması tek başına secret’ı açmamalıdır; ancak Fernet anahtarı uygulama ortamına erişen bir saldırgan tarafından ele geçirilirse DB ciphertext’i çözülebilir. Bu nedenle üretimde harici secret manager, sınırlı service account ve key erişim audit’i tercih edilmelidir [2].

### 2. Yeniden kimlik doğrulama ve iki kişili onay

SMTP parola değişikliği, test e-postası gönderimi ve provider disable işlemi yüksek etkili aksiyonlardır. Admin oturumu açık olsa dahi parola değişikliğinde yakın zamanda yapılmış ikinci faktör veya yeniden parola doğrulaması istenmelidir. Kurumsal kullanımda kaydetme ve rotation işlemleri için **talep eden yönetici + onaylayan SA** ayrımı uygulanması daha güvenlidir.

### 3. SSRF ve egress kontrolünün derinleştirilmesi

Mevcut hostname validation URL şeması, localhost ve bazı literal IP sınıflarını engeller. Bunun yanında hostname’in DNS çözümünün loopback, link-local, reserved veya beklenmeyen private hedeflere yönelmediği de kontrol edilmelidir. En güvenli yaklaşım, SMTP bağlantılarını yalnızca izin verilen FQDN/port çiftlerine veya network egress allowlist’ine açmaktır. `NONE` modu üretimde varsayılan olarak kapatılmalı ve yalnızca açık bir `MAIL_SMTP_ALLOW_INSECURE=1` operasyon bayrağıyla kullanılmalıdır.

### 4. Dağıtık rate limit ve test e-postası koruması

Şu anki 15 saniyelik test cooldown’u process belleğinde tutulmaktadır. Birden fazla Flask worker veya pod çalıştığında her process kendi limitini uygular. Bu kontrol Redis veya DB tabanlı atomik sayaçla merkezi hâle getirilmeli; ayrıca alıcı adresi için kurum domain allowlist’i, günlük test kotası ve re-auth kontrolü eklenmelidir.

## P1 – Admin Dashboard’ın profesyonel seviyeye çıkarılması

| Özellik | Kullanıcı deneyimi | Güvenlik/operasyon değeri |
| --- | --- | --- |
| SMTP sağlık kartı | Son test zamanı, gecikme, TLS modu, AUTH sonucu ve worker durumu | Sorunu gönderim başlamadan görünür kılar |
| Yapılandırma geçmişi | Kim, neyi, ne zaman değiştirdi; secret alanında yalnızca “değişti” bilgisi | Rollback ve denetim sağlar |
| Güvenli geri alma | Önceki host/port/sender metadata’sına dönme, parola yeniden girme zorunluluğu | Hatalı deployment etkisini azaltır |
| DNS teslimat kontrolü | SPF, DKIM selector ve DMARC kaydı için read-only kontrol | Gmail/kurumsal alıcı teslimat sorunlarını erken gösterir |
| Emergency disable | Tüm SMTP gönderimini tek işlemle durdurma, gerekçe ve audit zorunluluğu | Incident response için kill switch sağlar |
| Outbox operasyon ekranı | QUEUED, PROCESSING, RETRY, FAILED, SENT sayıları ve stuck lease listesi | Worker sorunlarını admin’in görmesini sağlar |
| Retry/DLQ yönetimi | Başarısız iletiyi yeniden kuyruğa alma, kalıcı olarak arşivleme, reason code | Operasyon ekibinin kod müdahalesini azaltır |
| Secret görünürlüğü | Son dört karakter/fingerprint dışında secret gösterilmez | Admin ekranı üzerinden exfiltration riskini azaltır |
| Provider profilleri | Varsayılan profil ve acil durum yedek relay | SMTP kesintisinde kontrollü failover sağlar |
| Sağlık alarmı | Son test başarısız, certificate yaklaşan expiry, retry artışı için uyarı | Proaktif işletim sağlar |

## P1 – teslimat ve e-posta güvenliği

SMTP bağlantısı başarılı olmak, mesajın alıcıya teslim edildiğini kanıtlamaz. Gmail’in resmi sender guidelines’ına göre tüm göndericiler için SPF veya DKIM, bulk göndericiler için SPF, DKIM ve DMARC; ayrıca TLS ve domain alignment önemlidir [3]. Bu nedenle Admin Dashboard’da DNS kontrolü gönderim yapmamalı, yalnızca domain için read-only teşhis sunmalıdır.

Gönderilen her ileti için provider message ID, SMTP response code, accepted/rejected sonucu, bounce kategorisi ve son retry nedeni ayrı izlenmelidir. Böylece `SENT` ile “SMTP sunucusu kabul etti” ve “alıcı mailbox teslim edildi” ayrımı yapılır. Inbound bounce/webhook adaptörü sonraki fazda provider’a özel olarak eklenmelidir.

## P2 – sağlayıcı ve kurumsal ölçek

Microsoft 365 müşterileri için kullanıcı adı/parola tabanlı SMTP yerine OAuth/Graph adaptörü planlanmalıdır. Microsoft Graph `sendMail` JSON veya MIME gönderimini, ek dosyalarını ve draft/Sent Items akışını destekler [4]. Bu fazda `providerCode=GRAPH`, tenant/client metadata’sı ve token secret lifecycle ayrı tasarlanmalıdır; SMTP parolası modelini Graph refresh token’a kopyalamak doğru değildir.

Büyük ek dosyaları doğrudan SMTP’ye bağlamak yerine güvenli süreli indirme linki, virüs taraması tamamlanmış dosya statüsü, indirme audit’i ve paylaşım süresi eklenmelidir. Mevcut `Tbl_106_CariPaylasimTercihi` bu kararın belge türü ve alıcı bazında uygulanacağı temel olabilir.

## Migration güvenliği için önerilen çalışma modeli

| Aşama | Kontrol |
| ---: | --- |
| 1 | DB backup ve restore tatbikatı; migration’ın hedef şema ve engine doğrulaması |
| 2 | Staging’de `007` ve `008` migration’larını iki kez çalıştırma; ikinci çalışmada no-op bekleme |
| 3 | Büyük `Tbl_106_CariMesaj` tablosu için index/ALTER süresi ve lock etkisi ölçümü |
| 4 | Uygulama deploy’undan önce schema preflight: yeni kolonlar ve indeks var mı |
| 5 | Uygulama deploy’u; ardından admin ekranında bağlantı testi ve güvenli test e-postası |
| 6 | Worker deploy’u; önce dry-run veya limit=1 ile kontrollü outbox gönderimi |
| 7 | Rollback planı: uygulama kodu geri alınabilir, fakat secret/key rotation ve DDL için ayrı geri dönüş planı tutulur |

MariaDB resmi dokümantasyonu `ALTER TABLE` işlemlerinde online DDL ve `LOCK` davranışının operasyonel olarak değerlendirilmesi gerektiğini belirtir [5]. Bu nedenle migration idempotent olsa bile “üretimde risksiz” anlamına gelmez; lock süresi, tablo boyutu ve bakım penceresi ayrıca yönetilmelidir.

## Önerilen uygulama sırası

İlk uygulama adımında Fernet key ring ve `secretKeyVersion` modeli tamamlanmalıdır. İkinci adımda re-auth, emergency disable, merkezi rate limit ve SMTP health/outbox kartı eklenmelidir. Üçüncü adımda DNS teslimat teşhisi, yapılandırma geçmişi ve rollback ekranı hazırlanmalıdır. OAuth/Graph, inbound bounce ve güvenli link paylaşımı ise bu temel güvenlik sınırları doğrulandıktan sonra ayrı sağlayıcı fazına alınmalıdır.

> Sonuç: Mevcut tasarım production başlangıcı için iyi bir çekirdektir; ancak **tek anahtar + tek profil + process içi rate limit** modeli uzun vadeli kurumsal işletim için yeterli değildir. En yüksek getirili geliştirme, Fernet key ring/rotation, re-auth/onay, merkezi rate limit, provider health ve outbox operasyon ekranının birlikte uygulanmasıdır.

## Kaynaklar

[1]: https://cryptography.io/en/latest/fernet/ "Cryptography Fernet documentation"
[2]: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html "OWASP Secrets Management Cheat Sheet"
[3]: https://support.google.com/mail/answer/81126?hl=en "Google Email sender guidelines"
[4]: https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0&tabs=http "Microsoft Graph user sendMail"
[5]: https://mariadb.com/docs/server/reference/sql-statements/data-definition/alter/alter-table "MariaDB ALTER TABLE"
