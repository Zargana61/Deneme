# Parazit Mail Desk – SMTP Yönetimi Uygulama Teslimi

## Uygulanan kapsam

Parazit Mail Desk için Admin Dashboard SMTP yönetimi artık gerçek profil verisiyle çalışan, secret’ı public response’lara döndürmeyen ve bağlantı testini gerçek ileti gönderiminden ayıran bir yapıya dönüştürüldü. `/admin/system-config` içindeki **E-Posta (SMTP)** sekmesi; profil adı, SMTP host, port, güvenlik modu, kullanıcı adı, yeni parola, gönderen adresi, görünen ad ve Reply-To alanlarını içeriyor.

SMTP parolası `Tbl_900_MailProviderConfig.encryptedSecret` alanında Fernet ile şifrelenir. Şifreleme anahtarı `MAIL_SMTP_ENCRYPTION_KEY` ortam değişkeninden gelir ve veritabanına yazılmaz. Parola formda tekrar gösterilmez; alan boş bırakılırsa mevcut DB secret korunur. DB profili bulunamadığında mevcut `MAIL_*` ortam değişkenleriyle geriye dönük fallback çalışır.

SMTP sağlayıcısı artık `STARTTLS`, `SSL` ve `NONE` modlarını ayırır. Bağlantı testi AUTH dahil bağlantıyı kontrol eder ama e-posta göndermez. Gerçek test e-postası yalnızca admin’in açıkça verdiği test adresine gönderilir. Host doğrulaması URL şemalarını, localhost, loopback, link-local ve özel servis IP hedeflerini reddeder.

Outbox tarafında `PROCESSING` durumlu claim/lease akışı, worker kimliği, claim token, lease başlangıç zamanı, sonraki deneme zamanı ve son deneme zamanı eklendi. Aynı iletinin iki worker tarafından aynı anda alınması normal akışta engellenir. Lease süresi dolan stuck kayıtlar yeniden alınabilir. Retry bekleme süresi 30 saniyeden başlayıp artar ve 1 saatle sınırlıdır; üçüncü başarısız denemede ileti `FAILED` durumuna alınır.

## Yeni dosyalar ve önemli değişiklikler

| Dosya | Değişiklik |
| --- | --- |
| `migrations/007_maildesk_smtp_config.sql` | SMTP profil ve şifreli secret metadata tablosu |
| `migrations/008_maildesk_outbox_hardening.sql` | Outbox claim/lease ve backoff kolonları |
| `adminpanel/services/mail_config_service.py` | DB/ENV config çözümleme, Fernet secret, validation ve test sonucu kaydı |
| `adminpanel/routes.py` | SMTP config GET/POST, bağlantı testi, test e-postası, CSRF, audit ve rate limit |
| `maildesk/email_provider.py` | DB/ENV provider config, STARTTLS/SSL/NONE, test_connection ve Reply-To/HTML destekleri |
| `maildesk/services.py` | Outbox claim/lease, stuck recovery, exponential backoff ve HTML gönderim |
| `adminpanel/templates/adminpanel/system_config.html` | Gerçek SMTP formu ve test kartı |
| `templates/adminpanel/system_config.html` | Flask’ın kullandığı root template ile senkron güncel SMTP ekranı |
| `adminpanel/services/admin_log_service.py` | Oturumdaki `YetkiKodu` değerini audit’e alma |
| `requirements.txt` | `cryptography>=42.0.0` |
| `docs/parazit_mail_desk_setup.md` | Yeni migration, encryption key ve worker kurulum talimatları |
| `tests/test_maildesk_smtp_admin.py` | SMTP, secret redaction, CSRF, UI, migration ve outbox sözleşme testleri |

## Migration ve ortam kurulumu

Migration’lar aşağıdaki sırayla uygulanmalıdır:

```text
002_cari_adres.sql
003_cari_professional.sql
004_cari_quality_workflow.sql
005_parazit_mail_desk.sql
006_maildesk_menu.sql
007_maildesk_smtp_config.sql
008_maildesk_outbox_hardening.sql
```

Üretim ortamında önce Fernet key oluşturulup secret olarak verilmelidir. Anahtar üretim yöntemi güvenli bir operasyon ortamında çalıştırılmalıdır:

```bash
python3 - <<'PY'
from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())
PY
```

Çıktı veritabanına veya kaynak koda yazılmamalı, yalnızca çalışma ortamına aktarılmalıdır:

```bash
export MAIL_SMTP_ENCRYPTION_KEY='üretilen_fernet_key'
```

İsteğe bağlı geriye dönük fallback değişkenleri şunlardır:

```bash
export MAIL_PROVIDER=SMTP
export MAIL_SMTP_HOST=smtp.example.com
export MAIL_SMTP_PORT=587
export MAIL_SMTP_USERNAME=mail@example.com
export MAIL_SMTP_PASSWORD='gizli-parola'
export MAIL_FROM=mail@example.com
export MAIL_SMTP_SECURITY_MODE=STARTTLS
export MAIL_FROM_NAME='Parazit ERP'
export MAIL_REPLY_TO=mail@example.com
```

Admin ekranında DB profili kaydedildiğinde worker etkin DB profilini kullanır. Ortam parolası DB’ye otomatik kopyalanmaz; DB profile geçiş için Admin Dashboard’dan yeni parola girilmelidir.

## Endpoint özeti

| Endpoint | Amaç | Güvenlik |
| --- | --- | --- |
| `GET /admin/api/mail/config` | Maskelenmiş etkin profil | Yalnızca admin/sa |
| `POST /admin/api/mail/config` | Profil ve secret kaydı | Admin/sa, CSRF, audit |
| `POST /admin/api/mail/test-connection` | Bağlantı ve AUTH testi | Admin/sa, CSRF, host validation, 15 saniye rate limit |
| `POST /admin/api/mail/send-test` | Gerçek test e-postası | Admin/sa, CSRF, alıcı validation, 15 saniye rate limit |

## Doğrulama sonucu

Mevcut test paketi yeni testlerle birlikte **88/88 başarılıdır**. Ayrıca Python compileall kontrolü tamamlanmıştır. Yeni testler şifreli secret’ın public config response’unda bulunmadığını, STARTTLS bağlantısının e-posta göndermeden test edildiğini, migration sözleşmesini, admin CSRF davranışını, SMTP UI render’ını ve outbox claim/backoff kod sözleşmesini kontrol eder.

Sandbox içinde MariaDB `127.0.0.1:3306` çalışmadığı için migration’ların gerçek veritabanına uygulanması ve gerçek SMTP bağlantısı bu oturumda yapılmamıştır. Üretim veya yerel kurulumda migration’lar uygulandıktan sonra Admin Dashboard’dan önce **Bağlantıyı Test Et**, ardından istenirse **Test e-postası gönder** işlemi çalıştırılmalıdır.

## Operasyon notu

Outbox işleyicisi tek seferlik şu komutla çalıştırılabilir:

```bash
cd /home/ubuntu/parazit_erp_work
python3 tools/process_maildesk_outbox.py --limit 20
```

Üretimde cron, supervisor veya sürekli worker ile çalıştırılmalıdır. `008_maildesk_outbox_hardening.sql` uygulanmadan yeni worker kodu başlatılmamalıdır.
