# Parazit Mail Desk Kurulum ve Entegrasyon Notu

## Çalışma modeli

Yeni İleti ekranındaki **Gönderim Kuyruğuna Al** düğmesi iletinin önce veritabanına yazılmasını sağlar. İleti gerçek e-posta sağlayıcısına gönderilmeden önce `OUTBOX / QUEUED` durumunda tutulur. Sağlayıcı başarılı olursa ileti `SENT / SENT` durumuna taşınır; hata oluşursa ilk iki denemede `OUTBOX / RETRY`, üçüncü başarısız denemede `FAILED / FAILED` olur.

Bu model, kullanıcı HTTP isteğini e-posta sunucusunun cevap süresine bağlamaz. Her deneme `Tbl_109_CariGonderimDenemesi` tablosuna, durum değişikliği `Tbl_111_CariMesajAudit` tablosuna yazılır.

## İlk sağlayıcı: SMTP

Kurumsal SMTP relay veya Microsoft 365 SMTP bilgileri ortam değişkenleri olarak tanımlanabilir:

```bash
export MAIL_PROVIDER=SMTP
export MAIL_SMTP_HOST=smtp.example.com
export MAIL_SMTP_PORT=587
export MAIL_SMTP_USERNAME=mail@example.com
export MAIL_SMTP_PASSWORD='GIZLI_SIFRE'
export MAIL_FROM='mail@example.com'
export MAIL_SMTP_USE_TLS=1
```

Parola kaynak koduna veya migration dosyasına yazılmamalıdır. Üretim ortamında işletim sistemi secret store, container secret veya güvenli yapılandırma kullanılması gerekir.

## Kuyruk işleyicisini çalıştırma

Tek seferlik test için:

```bash
cd /home/ubuntu/parazit_erp_work
python3 tools/process_maildesk_outbox.py --limit 10
```

Üretimde bu işlem, uygulamanın çalıştığı kalıcı sunucuda düşük sıklıklı cron veya sürekli çalışan bir worker ile yürütülmelidir. Aynı iletinin iki worker tarafından eşzamanlı gönderilmemesi için ilerleyen fazda claim/lease alanları ve transaction kilitlemesi eklenmelidir.

## Sağlayıcı seçenekleri

| Seçenek | Ne zaman seçilmeli? | Dikkat edilmesi gereken |
|---|---|---|
| SMTP relay | İlk kurulum, düşük/orta hacim, mevcut kurum e-postası | Teslim/bounce bilgisi sınırlı olabilir |
| Microsoft Graph | Microsoft 365 tenant ve kurumsal Outlook kullanımı | OAuth, `Mail.Send` izinleri ve tenant yönetici onayı gerekir |
| Transactional e-posta sağlayıcısı | Yüksek hacim, retry/bounce/teslimat takibi ihtiyacı | Harici servis hesabı, API anahtarı ve veri aktarımı gerekir |

Provider adaptörü `maildesk/email_provider.py` içindedir. SMTP dışındaki sağlayıcılar aynı `send()` sözleşmesini uygulayan ayrı sınıflar olarak eklenmelidir.

## Dosya ve belge ekleri

Dosya ekleri henüz güvenlik tarama katmanı tamamlanmadan otomatik gönderime açılmamalıdır. Uygulanacak kontrolde allowlist uzantı, gerçek MIME/signature, dosya boyutu, UUID storage key, webroot dışı saklama, yetki, CSRF, antivirüs/sandbox ve gerekirse CDR bulunmalıdır. Büyük belgelerde doğrudan e-posta eki yerine yetkili ve süreli indirme bağlantısı kullanılabilir.

## Firma Kontakları ile cari kart senkronizasyonu

Yeni Firma Kontakları yapısının ana senkronizasyon anahtarı `cariID`dir. `Tbl_104_CariYetkili` üzerindeki her kayıt bir `Tbl_100_Cari` kaydına bağlıdır; `Tbl_105_CariYetkiliIletisim` ise kişiye ait e-posta ve telefon kanallarını taşır. Cari detay ekranı bu kayıtları gösterir ve **Firma Postası** bağlantısı `/maildesk/?cariID=<id>` ile ileti oluşturma bağlamını firmaya taşır.

Mevcut `Tbl_103_Iletisim` kayıtları “cari genel iletişim” olarak korunur. Eski satırlarda kişi adı bulunmadığı için sistem bunları otomatik olarak gerçek yetkililere dönüştürmez; yanlış kişiye isim atamak yerine eski kayıtları ayrı bölümde tutar. Kullanıcı yeni kişi/yetkili bilgilerini Firma Kontakları ekranında açıkça oluşturur. Bu tercih veri kaybını ve yanlış alıcı eşleşmesini önler.

## Menü ve üst bar

`006_maildesk_menu.sql` migration’ı Parazit Mail Desk kaydını mevcut Cari/Firmalar grubunun altına ekler. Üst barda Parazit Mail Desk hızlı bağlantısı bulunur; Çıkış işlemi sol menünün altındaki sabit hesap alanına taşınır. Böylece üst bar, ileride Yeni İleti, arama ve bildirim gibi bağlama duyarlı Mail Desk aksiyonlarına ayrılır.

## Ek dosya akışı

Yeni İleti ekranında PDF, PNG, JPG/JPEG, TXT, CSV ve XLSX ekleri seçilebilir. Her dosya en fazla 15 MB olabilir. Sistem uzantıyı, gerçek içerik imzasını, SHA-256 değerini ve dosya boyutunu kontrol eder; dosyayı web root dışında UUID tabanlı storage key ile saklar. Ek dosya `PASSED` güvenlik durumuna gelmeden gönderime alınamaz.

Ek dosya veritabanında doğrudan mesaj gövdesine gömülmez. `Tbl_110_CariDosya` fiziksel dosya metadata’sını, `Tbl_108_CariMesajEk` ise mesaj bağlantısını taşır. Böylece aynı dosya kontrol edilebilir ve ileride belge snapshot’larına bağlanabilir. Harici antivirüs veya CDR servisi eklenecekse dosya durumu `BEKLEMEDE` ile başlatılıp tarama sonucu `PASSED/REJECTED` olarak güncellenmelidir.

## SMTP Admin Dashboard kurulumu

SMTP yönetimi `/admin/system-config` içindeki **E-Posta (SMTP)** sekmesine eklenmiştir. Host, port, güvenlik modu (`STARTTLS`, `SSL`, `NONE`), kullanıcı adı, gönderen adresi, görünen ad ve Reply-To alanları bu ekrandan yönetilir. Bağlantı testi yalnızca DNS/TCP/TLS/AUTH bağlantısını denetler; gerçek ileti göndermek için ayrı **Test e-postası gönder** işlemi kullanılır.

SMTP profil parolası düz metin olarak saklanmaz. DB profiline yeni bir secret kaydetmeden önce uygulama ortamında Fernet anahtarı tanımlanmalıdır:

```bash
export MAIL_SMTP_ENCRYPTION_KEY='FERNET_BASE64_ANAHTAR'
```

Anahtar veritabanında tutulmamalı, yedeklerin içine yazılmamalı ve üretimde işletim sistemi/container secret mekanizmasıyla yönetilmelidir. Parola alanı boş bırakılırsa mevcut DB secret korunur; ortam değişkenindeki `MAIL_SMTP_PASSWORD` değeri DB’ye otomatik kopyalanmaz.

İlk kurulum sırası aşağıdaki gibidir:

| Sıra | Migration | Amaç |
| ---: | --- | --- |
| 1 | `002_cari_adres.sql` | Cari adres altyapısı |
| 2 | `003_cari_professional.sql` | Cari profesyonel alanları |
| 3 | `004_cari_quality_workflow.sql` | Cari kalite ve onay workflow’u |
| 4 | `005_parazit_mail_desk.sql` | Mail Desk temel tabloları |
| 5 | `006_maildesk_menu.sql` | Menü kaydı |
| 6 | `007_maildesk_smtp_config.sql` | Şifreli SMTP profil metadata’sı |
| 7 | `008_maildesk_outbox_hardening.sql` | Claim/lease ve retry alanları |

## Outbox worker işletimi

Gönderim işleyicisi artık aynı iletinin iki worker tarafından alınmasını önlemek için claim token ve lease kullanır. Lease süresi dolmuş `PROCESSING` kayıtları yeniden alınabilir. Retry aralığı 30 saniyeden başlayarak artar ve en fazla 1 saate kadar çıkar; üçüncü başarısız denemede ileti `FAILED` olur.

Tek seferlik manuel çalışma için:

```bash
cd /home/ubuntu/parazit_erp_work
python3 tools/process_maildesk_outbox.py --limit 10
```

Üretimde bu komut uygulamanın kalıcı sunucusunda cron, supervisor veya ayrı bir sürekli worker ile çalıştırılmalıdır. Örnek cron tanımı her dakika çalışır; gerçek SMTP hacmine göre aralık değiştirilmelidir:

```cron
* * * * * cd /home/ubuntu/parazit_erp_work && /usr/bin/python3 tools/process_maildesk_outbox.py --limit 20 >> /var/log/parazit-maildesk-outbox.log 2>&1
```

Cron veya worker process’i aynı veritabanına erişebilmelidir. `Tbl_106_CariMesaj` migration’ı uygulanmadan yeni claim alanlarını kullanan worker başlatılmamalıdır.

## Güvenlik notu

Admin SMTP kaydetme, bağlantı testi ve test e-postası endpoint’leri yalnızca gerçek `admin` veya `sa` hesabına açıktır, CSRF token ister ve test işlemlerinde kullanıcı bazlı kısa rate limit uygular. Public config response’unda parola veya çözülmüş secret dönmez. SMTP host alanında URL şeması, localhost, loopback ve link-local hedefler reddedilir; kurum içi private SMTP hostları açıkça tanımlı hostname/IP olarak kullanılmalıdır.
