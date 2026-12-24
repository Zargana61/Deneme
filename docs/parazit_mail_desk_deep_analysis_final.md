# Parazit Mail Desk – Derin Analiz ve SMTP Admin Dashboard Tavsiyesi

**Hazırlayan:** Manus AI  
**İncelenen sürüm:** Parazit ERP v8 / Mail Desk v6 çalışma dizini  
**Kapsam:** Veri modeli, servis katmanı, kullanıcı deneyimi, güvenlik, SMTP/Outbox, ek dosya güvenliği, admin yapılandırması ve ileri yol haritası.

## Yönetici özeti

Parazit Mail Desk’in mevcut temeli **basit bir e-posta ekranından daha ileri**, fakat henüz tam anlamıyla kurumsal Outlook/Exchange seviyesinde değildir. Cari kart ile `cariID` üzerinden bağlanan firma rehberi, yetkili kişiler, kanal bazlı iletişim, taslak, alıcı snapshot’ı, gönderim kuyruğu, retry kaydı, audit izi ve güvenli dosya metadata’sı doğru yönde kurulmuştur. Bu nedenle yapı, iç kullanıcılarla kontrollü pilot kullanıma uygun bir **MVP+** seviyesindedir.

Bununla birlikte, üretimde “güvenilir ve denetlenebilir kurumsal e-posta sistemi” diyebilmek için üç konu gönderimden önce tamamlanmalıdır: **outbox yarış koşullarının giderilmesi**, **SMTP secret ve admin API güvenliğinin tamamlanması** ve **ek dosyaların gerçek antivirüs/CDR taramasından geçirilmesi**. Şu an 79/79 testin geçmesi iyi bir regresyon tabanıdır; ancak bu sonuç gerçek SMTP ağı, eşzamanlı worker, dosya taraması, bounce takibi ve secret rotation davranışını kanıtlamaz.

**SMTP ayarlarının Admin Dashboard’a eklenmesi mantıklıdır.** Ancak ekranda kullanıcı adı, host, port ve TLS gibi ayarlar yönetilebilirken parola düz metin olarak `Tbl_900_SystemConfig` içine yazılmamalıdır. Tercih sırası; mevcut işletim ortamında secret store veya container secret kullanmak, bu mümkün değilse veritabanında authenticated encryption ile saklayıp şifreleme anahtarını veritabanı dışında tutmaktır. Microsoft 365 kullanan firmalar için kullanıcı adı/parola yerine ilerleyen fazda OAuth/Graph sağlayıcısı eklenmelidir; Microsoft’un resmi dokümanı SMTP için OAuth ve `https://outlook.office.com/SMTP.Send` kapsamını desteklediğini belirtmektedir [2].

## 1. Mevcut olgunluk değerlendirmesi

Aşağıdaki puanlar dış bir sertifikasyon sonucu değil, incelenen kod, migration, servis akışı ve test kapsamına göre hazırlanmış mühendislik değerlendirmesidir. Puanlama 0’ın “yok veya kritik eksik”, 10’un “kurumsal üretim olgunluğu” olduğu bir rubriğe dayanır.

| Alan | Puan | Değerlendirme |
| --- | ---: | --- |
| Veri modeli | 8/10 | Yetkili, kanal, paylaşım tercihi, dosya, mesaj, alıcı snapshot’ı, gönderim denemesi ve audit tabloları iyi bir temel oluşturuyor. Inbound posta, lease/idempotency ve provider olayları henüz yok. |
| Servis katmanı | 7/10 | CRUD, doğrulama, taslak yaşam döngüsü, snapshot ve audit yaklaşımı mevcut. Firma veya kullanıcı seviyesinde satır bazlı yetki ve paylaşım izni enforcement’ı tamamlanmalı. |
| Kullanıcı deneyimi | 6/10 | Firma rehberi, firma detayı ve compose akışı kullanılabilir. Outlook benzeri deneyim için gelen kutusu, okundu/okunmadı, konuşma görünümü, gelişmiş arama ve ek durumu gerekir. |
| Güvenlik | 6/10 | CSRF ve rol koruması Mail Desk mutation endpoint’lerinde, dosya allowlist/signature/SHA-256/webroot dışı storage mevcut. AV/CDR, secret lifecycle, SSRF koruması, admin CSRF ve satır bazlı yetki eksik. |
| Gönderim güvenilirliği | 4/10 | Outbox, üç denemelik retry ve audit var. Kalıcı worker, claim/lease, exponential backoff, idempotency, provider webhook/bounce ve sağlık metriği yok. |
| Operasyon ve izleme | 4/10 | Manuel worker betiği ve temel deneme kayıtları var. Süreklilik, alarm, dashboard, provider health ve stuck-message recovery eklenmeli. |
| Sağlayıcı entegrasyonu | 3/10 | Yalnızca SMTP adaptörü var. SSL/STARTTLS ayrımı, OAuth/Graph ve transactional provider adaptörleri yok. |
| **Genel olgunluk** | **5.5/10** | Kontrollü pilot için iyi temel; tam kurumsal üretim için reliability ve security hardening gerekli. |

## 2. Güçlü taraflar

Mail Desk’in en güçlü kararı, e-posta gönderimini HTTP isteği içinde doğrudan yapmak yerine önce `OUTBOX / QUEUED` durumunda kalıcılaştırmasıdır. Başarılı gönderimde `SENT`, ara hatalarda `RETRY`, son hatada `FAILED` durumlarına geçilmesi ve bunun `Tbl_109_CariGonderimDenemesi` ile `Tbl_111_CariMesajAudit` tablolarına yazılması doğru bir iş akışıdır. Kullanıcının tarayıcı isteği SMTP sunucusunun yanıt süresine bağlanmadığı için bu model, doğrudan `send()` çağrısından daha güvenlidir.

Firma rehberinin cari karttan kopuk ayrı bir kişi listesi olarak değil, `cariID` ile bağlı yetkili ve kanal modeli olarak kurulması da doğrudur. Eski genel iletişim kayıtlarının isim bilgisi yokken otomatik olarak yanlış kişilere dönüştürülmemesi, veri doğruluğu açısından profesyonel bir tercihtir. Yetkili rolü, kanal türü, birincil kanal ve doğrulandı bilgileri ileride paylaşım ve onay politikalarına bağlanabilecek bir temel sunmaktadır.

Ek dosya tasarımında uzantı allowlist’i, içerik imzası, boyut sınırı, SHA-256, UUID storage key ve webroot dışında saklama uygulanması önemli bir başlangıç güvenliği sağlar. `Tbl_110_CariDosya` ile fiziksel dosya metadata’sının, `Tbl_108_CariMesajEk` ile mesaj bağlantısının ayrılması da ileride belge snapshot’ı ve erişim denetimi eklemeyi kolaylaştırır.

## 3. Kritik eksikler ve riskler

### 3.1 Outbox worker eşzamanlı gönderime karşı henüz yeterince dayanıklı değil

`process_maildesk_outbox()` kuyruktaki `QUEUED` ve `RETRY` kayıtlarını seçip gönderiyor; ancak incelemede mesajı bir worker’ın sahiplendiğini belirleyen bir **claim/lease** alanı görülmüyor. İki worker aynı anda çalışırsa aynı mesajın iki kez SMTP sağlayıcısına gönderilmesi mümkündür. Bu risk, yalnızca teorik bir risk değildir; üretimde cron, supervisor, container restart veya iki uygulama instance’ı worker çalıştırdığında ortaya çıkabilir.

Önerilen ek alanlar `islemDurumu`, `claimToken`, `claimBaslangicTarihi`, `workerID`, `nextAttemptAt` ve gerekirse `idempotencyKey` olmalıdır. Worker önce kısa bir transaction içinde kaydı `PROCESSING` durumuna almalı, lease süresi dolmuş stuck kayıtları geri kazanabilmeli ve sağlayıcı çağrısından sonra sonucu atomik biçimde yazmalıdır. Retry aralığı sabit olmamalı; örneğin ilk hata sonrası kısa, sonraki hatalarda artan ve üst sınırı olan **exponential backoff** uygulanmalıdır.

### 3.2 SMTP’ye kabul edilmek, alıcıya teslim edildiği anlamına gelmez

Mevcut SMTP adaptörü `send_message()` çağrısının başarılı olmasını gönderim başarısı olarak kaydediyor. Bu, SMTP sunucusunun mesajı kabul ettiğini gösterebilir; ancak nihai teslim, spam klasörü, mailbox quota, domain rejection veya sonradan oluşan bounce hakkında bilgi vermez. `teslimatDurumu` ve `providerRecipientID` alanları şemada bulunmasına rağmen provider event, bounce parser veya webhook akışı yoktur.

Üretim seviyesinde sağlayıcı yanıtı, SMTP response code, provider message ID, recipient bazlı sonuç, bounce/reject/complaint durumları ve son durum zamanları ayrı izlenmelidir. En azından `DEFERRED`, `BOUNCED`, `REJECTED`, `DELIVERED` ve `COMPLAINT` gibi normalize edilmiş durumlar tanımlanmalıdır.

### 3.3 Gelen kutusu ve konuşma modeli henüz yok

Mevcut model ağırlıklı olarak giden ileti, taslak ve outbox odaklıdır. Outlook benzeri bir merkez için IMAP, Microsoft Graph veya sağlayıcının inbound webhook modeliyle gelen mesajların alınması gerekir. Bunun yanında `internetMessageID`, `In-Reply-To`, `References`, konuşma kodu ve mesaj zinciri kuralları gerçek anlamda kullanılmalıdır.

İlk ürün sürümünde gelen kutusu olmaması kabul edilebilir; fakat modülün adı ve kullanıcı beklentisi “Outlook benzeri” olduğu için bu eksiklik ürün yol haritasında açıkça belirtilmelidir. Aksi halde kullanıcı, giden e-posta ekranını tam bir e-posta istemcisi zannedebilir.

### 3.4 Paylaşım tercihleri şemada var, iş kuralında görünür değil

`Tbl_106_CariPaylasimTercihi`; yetkili, iletişim kanalı, belge kategorisi, gönderilebilirlik, otomatik gönderim ve izin durumu alanlarını taşıyor. Ancak mevcut compose ve queue akışında bu tablonun karar mekanizmasına bağlandığı görünmüyor. Sonuç olarak kullanıcı, paylaşımı yasaklanmış veya henüz onaylanmamış bir kanala belge gönderebilir.

Belge kategorileri örneğin **ekstre**, **fatura**, **irsaliye**, **sözleşme** ve **diğer** olarak tanımlanmalı; alıcı seçildiğinde izin durumu kontrol edilmeli; `BEKLEMEDE` ve `REDDEDİLDİ` kanallarında kullanıcıya açık uyarı gösterilmeli; `otomatikMi=1` olan kurallar yalnızca belirli belge olayları için çalışmalıdır. Bu kural hem arayüzde hem de servis katmanında uygulanmalıdır; yalnızca JavaScript kontrolü yeterli değildir.

### 3.5 Ek dosya güvenliği iyi bir başlangıç, fakat gerçek tarama yok

Allowlist ve signature kontrolü kötü niyetli dosyaların önemli bir bölümünü erken aşamada engelleyebilir; ancak bunlar antivirüs, sandbox veya content disarm and reconstruction yerine geçmez. Özellikle PDF, Office dosyaları ve görsellerin metadata/aktif içerik taşıyabileceği unutulmamalıdır. Mevcut dosya `PASSED` durumuna alınmadan gönderime izin veriyor; gerçek tarama katmanı eklenene kadar bu adlandırma “teknik doğrulama geçti” anlamında kullanılmalı veya durum `VALIDATED` olarak ayrıştırılmalıdır.

Daha güvenli akışta dosya önce `BEKLEMEDE`, sonra tarama sonucu `PASSED` veya `REJECTED` olur. Gönderim kuyruğu `PASSED` olmayan eki reddeder. Büyük dosyalar için doğrudan ek yerine süreli ve yetkili indirme bağlantısı düşünülmelidir; bağlantı kullanılıyorsa erişim logu, expiration, tek kullanımlık token ve cari bazlı yetki gerekir.

### 3.6 Satır bazlı yetkilendirme ve IDOR kontrolü sıkılaştırılmalı

Route’lar rol kontrolüyle korunuyor; fakat mesaj, kişi ve ek dosya işlemlerinin çoğunda yalnızca ID üzerinden kayıt bulunuyor. Kullanıcının genel Mail Desk rolüne sahip olması, her taslağı veya her firmanın yetkilisini değiştirebilmesi anlamına gelmemelidir. Tek şirketli ERP’de bile departman veya kullanıcı sınırı varsa `gonderenKullaniciID`, cari kapsamı, departman ve yönetici override kuralı kontrol edilmelidir.

Özellikle `GET /maildesk/api/messages/<id>`, taslak güncelleme ve ek yükleme endpoint’leri için kaynak kaydının kullanıcı tarafından görülebilir ve değiştirilebilir olduğu ayrıca doğrulanmalıdır. Bu kontrol yapılmadan uygulama yalnızca “endpoint’e rol erişimi var mı” seviyesinde kalır.

### 3.7 Admin SMTP endpoint’leri için CSRF kapsamı genişletilmeli

Mevcut global middleware mutation isteklerinde endpoint’in `cari.` veya `maildesk.` ile başlamasını kontrol ediyor. Admin SMTP kaydetme, secret rotation ve test endpoint’leri `admin.` altında olacağı için mevcut middleware bu istekleri otomatik olarak korumayacaktır. Bu, SMTP ayarları gibi yüksek etkili işlemler için **yayına çıkmadan önce düzeltilmesi gereken P0 güvenlik bulgusudur**.

Çözüm, global korumaya `admin.` mutation endpoint’lerini eklemek veya admin blueprint içinde aynı CSRF doğrulamasını zorunlu kılmaktır. CSRF’ye ek olarak gerçek `admin`/`sa` hesabı kontrolü, audit, rate limit ve yeniden kimlik doğrulama gerektiren hassas işlemler uygulanmalıdır.

### 3.8 SMTP sağlayıcı modeli üretim seçeneklerini henüz ayırmıyor

Mevcut sağlayıcı yalnızca SMTP’yi destekliyor ve `use_tls` boolean’ı STARTTLS ile implicit SSL ayrımını yeterince ifade etmiyor. `STARTTLS`, `SSL/TLS` ve `NONE` ayrı seçenekler olmalıdır. Kimlik doğrulama gerektirmeyen kurum içi relay desteklenebilir; ancak bu seçenek yalnızca güvenilir private network ve açık güvenlik politikası ile kullanılmalıdır.

Microsoft 365 için OAuth akışı ayrıca ele alınmalıdır. Microsoft’un resmi dokümanı uygulama kaydı, token alma ve SMTP AUTH için OAuth ile `https://outlook.office.com/SMTP.Send` kapsamını tanımlar [2]. Microsoft Graph `sendMail` ise JSON veya MIME gönderimi, ek dosyası ve draft modeli sağlar [3]. Bu nedenle Microsoft müşterilerinde parola tabanlı SMTP’yi tek seçenek yapmak uzun vadeli doğru tasarım değildir.

## 4. SMTP ayarlarının Admin Dashboard’a eklenmesi mantıklı mı?

**Evet, mantıklıdır ve yönetim açısından doğru yerdir.** SMTP ayarı sistem genelinde çalışan, parola/secret içeren ve tüm kullanıcıların gönderimini etkileyen bir yapılandırmadır. Bu nedenle normal Mail Desk kullanıcılarının ekranına değil, yalnızca Admin Dashboard’a konulmalıdır. Kullanıcıların kendi gönderici profillerini seçmesi ise daha sonraki, farklı bir yetki ve OAuth projesidir.

Burada “kullanıcı bazlı SMTP kurulumu” ifadesini ikiye ayırmak gerekir. Bir SMTP hesabı için kullanıcı adı/parola girilmesi, admin ekranında yapılacak normal provider kurulumu kapsamındadır. Her ERP kullanıcısının kendi posta hesabıyla göndermesi ise çoklu profil, OAuth token, gönderen yetkisi, domain politikası ve mailbox eşlemesi gerektirir. İlk fazda merkezi bir kurumsal gönderici veya departman relay hesabı daha güvenli ve yönetilebilir olacaktır.

### SMTP yapılandırma seçenekleri

| Yaklaşım | Güçlü yanı | Sınırlaması | Uygun kullanım |
| --- | --- | --- | --- |
| Ortam secret’ı / işletim sistemi secret store | Parola veritabanına girmez; en güçlü ayrım ve rotation modelidir | Parola değişimi admin ekranından değil operasyon kanalından yapılır | Üretim sunucusu ve DevOps erişimi olan kurulumlar |
| Non-secret alanlar DB’de, parola secret store’da | Admin host/port/sender ayarını yönetebilir; parola uygulama dışı kalır | Secret store entegrasyonu gerekir | Tavsiye edilen üretim modeli |
| Parola authenticated encryption ile DB’de, master key ortamda | Tek sunucu kurulumunda kullanıcı deneyimi kolaydır | Master key, backup ve rotation sorumluluğu vardır | Secret store bulunmayan kontrollü kurulumlar |
| Her kullanıcıya ayrı SMTP/OAuth profili | Kişisel gönderen ve mailbox davranışına uygun | Çoklu profil, token lifecycle, yetki ve audit karmaşıktır | İkinci/üçüncü faz kurumsal entegrasyon |

OWASP, secret yönetiminde least privilege, yaşam döngüsü, rotation, revocation, expiration ve ayrıntılı audit metadata’sı önerir [1]. Bu nedenle parola düz metin olarak `Tbl_900_SystemConfig.Value` alanında tutulmamalı, HTTP response’larında dönmemeli ve audit log’a yazılmamalıdır.

## 5. Önerilen Admin SMTP ekranı

Mevcut “E-Posta (SMTP)” sekmesi korunabilir; ancak sabit örnek değerler gerçek yapılandırmaya bağlanmalıdır. Formda sağlayıcı tipi, profil adı, SMTP host, port, güvenlik modu, kullanıcı adı, gönderen adresi, gönderen görünen adı, Reply-To, aktif/pasif durumu ve parola değiştirme alanı bulunmalıdır. Parola alanı her açılışta boş görünmeli; boş bırakılırsa mevcut secret korunmalı; secret’ı kaldırmak ayrı ve açık bir eylem olmalıdır.

Ekranın üst bölümünde “Yapılandırıldı”, “Son bağlantı testi”, “Son test sonucu”, “Etkin sağlayıcı” ve “Worker son çalışma zamanı” gösterilmelidir. Bu bilgiler admin’in yalnızca formu doldurmasını değil, sistemin gerçekten o ayarı kullanıp kullanmadığını anlamasını sağlar.

Önerilen endpoint sözleşmesi aşağıdaki gibi olmalıdır.

| Endpoint | İşlev | Kritik kontrol |
| --- | --- | --- |
| `GET /admin/system-config` | SMTP durumunu ve maskelenmiş non-secret alanları gösterir | Sadece gerçek `admin`/`sa`; secret dönmez |
| `POST /admin/api/mail/config` | Host, port, TLS, sender ve secret referansını kaydeder | CSRF, validation, audit, secret redaction |
| `POST /admin/api/mail/test-connection` | DNS/TCP/TLS/AUTH bağlantısını test eder, ileti göndermez | SSRF koruması, kısa timeout, rate limit |
| `POST /admin/api/mail/send-test` | Admin’in verdiği test adresine gerçek ileti gönderir | Açık kullanıcı onayı, CSRF, rate limit, audit |
| `POST /admin/api/mail/rotate-secret` | Yeni parola veya OAuth credential kaydeder | Yeniden kimlik doğrulama, eski secret revoke, audit |
| `GET /admin/api/mail/health` | Provider ve worker durumunu özetler | Secret ve token redaction |

Bağlantı testi gerçek bir ağ işlemi olduğu için host alanı serbest URL olarak kabul edilmemelidir. Yalnızca hostname/IP formatı, izinli portlar, kısa timeout, güvenli DNS çözümleme ve private network politikasına uygun hedefler kabul edilmelidir. Loopback, link-local ve cloud metadata adresleri varsayılan olarak engellenmelidir. Kurum içi SMTP için istisna gerekiyorsa SA tarafından açıkça tanımlanmalı ve audit edilmelidir.

## 6. Ürün yol haritası

| Öncelik | Faz | Kapsam | Tamamlanma ölçütü |
| --- | --- | --- | --- |
| P0 | Gönderim güvenliği | Claim/lease, `PROCESSING`, stuck recovery, backoff, idempotency, admin CSRF | Aynı mesaj iki worker ile ikinci kez gönderilemez; admin mutation endpoint’leri CSRF’siz çalışmaz |
| P0 | SMTP yönetimi | Etkin config servisi, secret store veya authenticated encryption, bağlantı testi, audit | Admin ekranından yapılan ayar worker tarafından aynı kaynaktan okunur; parola hiçbir response/log/audit içinde görünmez |
| P0 | Ek dosya politikası | `BEKLEMEDE` tarama durumu, AV/CDR entegrasyon noktası, PASSED zorunluluğu | Tarama sonucu olumlu olmayan ek gönderilemez |
| P1 | Paylaşım izinleri | Belge kategorisi bazlı izin UI’ı ve servis enforcement’ı | Yasaklı/BEKLEMEDE alıcıya belge gönderimi servis katmanında reddedilir |
| P1 | Satır bazlı yetki | Firma, departman, kullanıcı ve yönetici override kapsamları | ID değiştirilerek başka firmanın mesajı/kişisi okunamaz veya değiştirilemez |
| P1 | Teslimat görünürlüğü | Recipient status, provider event, bounce/reject, manuel retry | Kullanıcı mesajın kuyrukta mı, SMTP kabulünde mi, bounce mu olduğunu görür |
| P1 | Kullanıcı deneyimi | Okundu/okunmadı, pagination, gelişmiş arama, filtre, konuşma görünümü, ek durumu | Büyük firma ve mesaj listeleri tam sayfa yükleme olmadan yönetilebilir |
| P2 | Gelen kutusu | IMAP veya Graph inbound, thread/header ilişkisi, reply/forward | Gelen mesaj firma ve yetkiliyle eşleştirilerek Mail Desk’te görünür |
| P2 | Sağlayıcı çeşitliliği | Microsoft Graph/OAuth ve transactional provider adaptörleri | SMTP parolası zorunlu olmadan Microsoft 365 gönderimi yapılabilir |
| P2 | Büyük belge paylaşımı | Süreli, yetkili indirme linki, erişim logu, kota | Büyük eklerde e-posta boyutuna bağlı hata azalır |
| P3 | Kurumsal yönetişim | Retention, arşiv, DLP, domain reputation, SPF/DKIM/DMARC izleme | Denetim, veri saklama ve domain teslimat politikaları raporlanabilir |

## 7. Kullanıcı deneyimi için önerilen iş akışı

Kullanıcı önce Firma Kontakları’ndan firmayı seçmeli, firma genel iletişimleri ve yetkili kişileri aynı bağlamda görmelidir. “Yeni İleti” açıldığında cari, yetkili, kanal ve izin durumu otomatik taşınmalıdır. Bir alıcı seçildiğinde sistem kanalın doğrulanma durumunu, paylaşım iznini ve varsa belge kategorisi kısıtını göstermelidir.

Kullanıcı “Taslak Kaydet” ile çalışmasını sürdürebilmeli, “Gönderim Kuyruğuna Al” ile gönderim niyetini kesinleştirmeli, ardından ileti klasöründe durum rozetini görmelidir. `OUTBOX`, `RETRY`, `SENT`, `BOUNCED` ve `FAILED` ayrımı kullanıcıya teknik kodlarla değil, anlaşılır Türkçe durumlarla sunulmalıdır. Başarısız mesajda “Tekrar Dene”, “Alıcıyı Düzenle” ve “Ekleri İncele” aksiyonları olmalıdır.

Gelen kutusu eklenene kadar Mail Desk’in başlık metninde bunun yalnızca giden ileti merkezi olduğu açıkça ifade edilebilir. Gelen kutusu eklendiğinde firma bazlı konuşma görünümü, son ileti tarihi, okunmamış sayaç ve yetkiliye göre filtreleme Outlook benzeri deneyimin çekirdeğini oluşturacaktır.

## 8. Teslimat öncesi kontrol listesi

| Kontrol | Durum | Karar |
| --- | --- | --- |
| 79/79 mevcut test | Başarılı | Korunmalı; integration testlerle genişletilmeli |
| SMTP gerçek bağlantı testi | Eksik | Admin API ile eklenmeli; test ileti gönderiminden ayrılmalı |
| Admin mutation CSRF | Eksik | P0 olarak tamamlanmalı |
| Secret düz metin saklama | Kullanılmamalı | Secret store veya authenticated encryption kullanılmalı |
| STARTTLS/SSL ayrımı | Eksik | `securityMode` ile ayrıştırılmalı |
| Worker kalıcılığı | Eksik | Cron veya sürekli worker ile üretime alınmalı |
| Worker claim/lease | Eksik | Çift gönderimi önlemek için eklenmeli |
| Retry backoff | Eksik | `nextAttemptAt` ve artan bekleme eklenmeli |
| SPF/DKIM/DMARC | Sistem dışı ama gerekli | Gönderici domain operasyon checklist’ine eklenmeli |
| AV/CDR | Eksik | Ek dosya otomatik gönderiminden önce uygulanmalı |
| Gelen kutusu | Eksik | P2 kapsamı olarak planlanmalı |

Google’ın resmi sender guidelines’ı, Gmail’e gönderimde kimlik doğrulama yöntemlerini, TLS kullanımını ve domain hizalamasını teslimat açısından kritik görür; tüm göndericiler için SPF veya DKIM, yüksek hacimli göndericiler için SPF, DKIM ve DMARC gereksinimlerini açıklar [4]. Bu nedenle Mail Desk kurulumu yalnızca Flask ve SMTP alanlarını doldurmakla bitmemeli; gönderen domain DNS ve teslimat operasyonu da kurulum belgesine dahil edilmelidir.

## Son tavsiyem

Parazit Mail Desk’i **bu mimari üzerinden devam ettirmek mantıklıdır**; yeniden başlamak gerekmiyor. Veri modeli ve cari entegrasyonu doğru temeli oluşturmuş durumda. Ancak önce “özellik ekleme” yerine üç hardening adımı tamamlanmalıdır: **güvenilir outbox worker**, **güvenli Admin SMTP ayarları** ve **ek dosya tarama politikası**.

Admin Dashboard SMTP ekranı kesinlikle eklenmelidir; fakat ilk fazda bunu “her kullanıcının kendi e-postası” şeklinde değil, **sistem veya departman seviyesinde etkin bir gönderici profili** şeklinde tasarlamak daha doğrudur. Kullanıcı bazlı kişisel Outlook hesapları, Microsoft 365 OAuth/Graph entegrasyonu ve inbound posta ikinci fazın konusudur. Böylece yönetim kolaylığı sağlanırken secret sızıntısı, çift gönderim, yetkisiz firma erişimi ve teslimatın izlenememesi gibi kritik riskler kontrol altına alınır.

## References

[1]: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html "OWASP Secrets Management Cheat Sheet"

[2]: https://learn.microsoft.com/en-us/exchange/client-developer/legacy-protocols/how-to-authenticate-an-imap-pop-smtp-application-by-using-oauth "Microsoft Learn – Authenticate an IMAP, POP or SMTP connection using OAuth"

[3]: https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0&tabs=http "Microsoft Graph v1.0 – user: sendMail"

[4]: https://support.google.com/mail/answer/81126?hl=en "Google Gmail Help – Email sender guidelines"
