"""Parazit ERP Help Center içerik kataloğu.

İçerik ilk sürümde kaynak kodla sürümlenir; daha sonra admin editörü ve DB tabanlı
makale yönetimine taşınabilir. Secret veya kişisel veri bu katalogda tutulmaz.
"""

ARTICLES = [
    {
        "slug": "parazit-erp-nasil-calisir",
        "title": "Parazit ERP nasıl çalışır?",
        "category": "Başlangıç",
        "audience": "Tüm kullanıcılar",
        "summary": "Ana kayıtlar, bağlı kayıtlar ve belge geçmişinin birlikte nasıl çalıştığını öğrenin.",
        "body": [
            "Parazit ERP’de cari, stok ve diğer tanımlar ana kayıtları oluşturur. Fatura, sipariş ve Mail Desk kayıtları bu ana kayıtlara bağlanır.",
            "Bir bilgiyi ana kartta değiştirmek güncel işlemlerde yeni değerin kullanılmasını sağlar. Daha önce oluşmuş mali belgeler ise belge anındaki cari bilgilerini snapshot olarak korur.",
        ],
        "points": [
            "Ana kart güncel işletme bilgisidir.",
            "Bağlı kayıtlar ana kartın iş süreçlerindeki kullanımını gösterir.",
            "Audit ve snapshot geçmişin izlenebilirliğini korur.",
        ],
        "related": ["cari-kart", "vergi-ve-belge-snapshot", "firma-kontaklari"],
        "keywords": "ana kayıt bağlı kayıt snapshot audit modül ilişki",
    },
    {
        "slug": "cari-hareketler",
        "title": "Cari Hareketler nasıl kullanılır?",
        "category": "Cari Yönetimi",
        "audience": "Muhasebe ve yönetici",
        "summary": "Fatura, tahsilat, tediye ve diğer cari evrakları tekli veya toplu girişle kaydedin; dövizli hareketlerde kur ve TL karşılığını kontrol edin.",
        "body": [
            "Cari Hareketler, cari kartlara bağlı finansal ve ticari işlemlerin merkezi kayıt ekranıdır. Her kayıt cari karta, belge tarihine, belge türüne, borç/alacak yönüne ve ilgili evrak bilgilerine bağlanır.",
            "Kayıt tamamlandıktan sonra hareket listesi, Detay penceresi ve Ekstre ekranı birlikte kontrol edilmelidir. Böylece belge özeti, cari snapshot’ı, ödeme bilgisi, döviz kuru ve TL karşılığı aynı işlem bağlamında doğrulanır.",
        ],
        "sections": [
            {
                "title": "Başlamadan önce",
                "text": "Yeni kayıt açmadan önce cari kartın aktifliğini, belge tarihini ve hareketin doğru cari karta bağlandığını kontrol edin.",
                "items": [
                    "Cari kart aktif olmalıdır; pasif cari kartlara yeni hareket girilemez.",
                    "Belge ailesi ve belge alt türü birlikte seçilmelidir. Alt tür, raporlama ve bakiye yönünü etkileyebilir.",
                    "Cari kartın varsayılan dövizi USD ise formdaki tutar USD olarak girilir.",
                ],
            },
            {
                "title": "Tekli Giriş",
                "text": "Tekli Giriş, tek bir belgeyi ayrıntılı biçimde işlemek için kullanılır.",
                "items": [
                    "Cari kartı, belge ailesini ve belge alt türünü seçin; tarih, belge numarası, yön, tutar ve vade alanlarını doldurun.",
                    "Fatura seçildiğinde fatura tipi ile ürün/hizmet satırları açılır. Miktar, birim fiyat, iskonto ve KDV bilgilerini girin.",
                    "Tahsilat ve tediye için ödeme kanalı ile banka/kasa bilgilerini; çek ve senet için evrak numarası, vade, banka ve portföy bilgilerini kontrol edin.",
                ],
            },
            {
                "title": "Toplu Giriş",
                "text": "Toplu Giriş, benzer nitelikteki hareketleri satır satır hızlı biçimde kaydetmek için kullanılır.",
                "items": [
                    "Her satırda cari, tarih, belge türü, belge numarası, yön ve tutar alanlarını kontrol edin.",
                    "Bir satır hatalıysa listeyi göndermeden önce uyarıyı düzeltin; toplu kayıt hatalı satırla tamamlanmamalıdır.",
                    "Kayıttan sonra hareket listesi ve Detay penceresinden oluşturulan satırları doğrulayın.",
                ],
            },
            {
                "title": "Döviz ve TL karşılığı",
                "text": "Dövizli hareketlerde yabancı para tutarı işlem tarihindeki kurla TL karşılığına çevrilir.",
                "items": [
                    "USD cari kartta örneğin 1.000,00 USD girilir; sistem işlem tarihindeki TCMB kurunu kullanarak TL karşılığını hesaplar.",
                    "Kur tarihi, kur türü, kur birimi, kullanılan oran ve TL karşılığı hareket üzerinde snapshot olarak saklanır; geçmiş kayıtlar sonraki günlerin kurundan değişmez.",
                    "Kur görünmüyorsa kayıt yapmayın. `python3 tools/sync_tcmb_rates.py` ve `python3 tools/diagnose_doviz.py` ile kurulumu kontrol edin; sistemin 1,0000 TRY ile yanlış kayıt oluşturmasına izin verilmez.",
                ],
            },
            {
                "title": "Kayıt sonrası kontrol",
                "text": "Hareketin doğru işlendiğini yalnızca kayıt mesajıyla değil, bağlı ekranlardan da doğrulayın.",
                "items": [
                    "Detay penceresinde belge özeti, cari snapshot’ı, ödeme/evrak bilgileri, fatura satırları ve kur snapshot’ını inceleyin.",
                    "Ekstrede borç, alacak ve bakiye toplamlarının doğru döneme yansıdığını kontrol edin.",
                    "Geçmiş bir belgeyi düzenlemek veya silmek gerekiyorsa yetkinizi ve değişiklik gerekçesini kontrol edin; geçmiş kayıtları doğrudan silmeyin.",
                ],
            },
        ],
        "points": [
            "Tekli Giriş ayrıntılı belge ve fatura satırları için, Toplu Giriş hızlı çoklu kayıt için kullanılır.",
            "Fatura kaydında ürün/hizmet satırlarını ve satır toplamlarını kaydetmeden önce kontrol edin.",
            "Tahsilat, tediye, çek, senet ve kredi kayıtlarında belgeye özgü ödeme veya evrak alanlarını boş bırakmayın.",
            "USD cari kartta tutarı USD girin; TL karşılığını ve kullanılan TCMB kurunu Detay ekranında doğrulayın.",
            "Kur alınamıyorsa `1,0000 TRY` ile kayıt yapılmaz; önce kur senkronizasyonunu kontrol edin.",
            "Geçmiş hareketin belge anındaki cari bilgilerini görmek için snapshot alanlarını kullanın.",
        ],
        "related": ["cari-kart", "vergi-ve-belge-snapshot", "parazit-erp-nasil-calisir"],
        "keywords": "cari hareketler tekli giriş toplu giriş fatura tahsilat tediye çek senet kredi belge türü döviz USD TCMB kur TL karşılığı bakiye",
    },
    {
        "slug": "cari-kart",
        "title": "Cari Kart nedir?",
        "category": "Cari Yönetimi",
        "audience": "Tüm kullanıcılar",
        "summary": "Müşteri, tedarikçi veya şahıs kaydının kimliğini ve ticari varsayılanlarını tanımlar.",
        "body": [
            "Cari Kart, firma veya şahısla ilgili güncel ana kayıttır. Cari kodu, kayıt türü, adres, vergi ve ticari bilgiler bu kartta yönetilir.",
            "Cari kartta yer alan bilgiler fatura, cari hareket, rapor ve Parazit Mail Desk firma bağlamında kullanılabilir. Bu nedenle bir alanı doldururken yalnızca bugünkü ekranı değil, bağlı işlemleri de düşünmek gerekir.",
        ],
        "points": [
            "Cari Kod benzersiz kimliktir; fatura ve rapor bağlantılarında kullanılır.",
            "Kayıt Türü Firma/Şahıs seçimi, ad alanlarının ve vergi alanlarının davranışını belirler.",
            "Pasif cari geçmişte korunur ancak yeni işlemlerde kullanımı kısıtlanır.",
        ],
        "related": ["adres-ve-varsayilan", "vergi-ve-belge-snapshot", "audit-ve-degisiklik"],
        "keywords": "cari müşteri tedarikçi cari kod kayıt türü pasif",
    },
    {
        "slug": "adres-ve-varsayilan",
        "title": "Adresler ve varsayılan adres mantığı",
        "category": "Cari Yönetimi",
        "audience": "Tüm kullanıcılar",
        "summary": "Genel adres ile fatura, sevkiyat, depo/fabrika ve şube adreslerinin farkını açıklayın.",
        "body": [
            "Genel Adres, cari kartta hızlı görünen ana adres bilgisidir. Aynı adres fatura için de kullanılacaksa “Fatura Adresi olarak kullan” seçeneği işaretlenir ve adres tipi kayıtlarına Fatura Adresi olarak bağlanır.",
            "Adres Tiplerine Göre Adresler bölümündeki her satır, adresin kullanım amacını belirtir. Başlık alanı adresi kullanıcı için ayırt etmeye yarar; örneğin “Merkez”, “Ankara Depo” veya “İstanbul Şube”.",
        ],
        "points": [
            "Adres Tipi iş kuralıdır; Başlık ise kullanıcıya kolaylık sağlayan açıklayıcı isimdir.",
            "Varsayılan adres, aynı tipte birden fazla adres olduğunda otomatik önerilir.",
            "Her adres tipi için en fazla bir varsayılan kayıt tutulmalıdır.",
        ],
        "related": ["cari-kart", "vergi-ve-belge-snapshot"],
        "keywords": "adres fatura sevkiyat depo şube varsayılan genel adres başlık",
    },
    {
        "slug": "vergi-ve-belge-snapshot",
        "title": "Vergi alanları ve belge snapshot’ı",
        "category": "Cari Yönetimi",
        "audience": "Muhasebe ve yönetici",
        "summary": "Vergi statüsü, KDV istisnası ve tevkifat alanlarının neden tutulduğunu açıklayın.",
        "body": [
            "Vergi Mükellefi, Vergi Statüsü, KDV İstisnası ve Tevkifat alanları cariyle ilgili mali yorumun kurulmasını sağlar. İstisna veya tevkifat “Evet” seçildiğinde ilgili kodun doğru girilmesi gerekir.",
            "Belge oluşturulduğu anda cari bilgileri snapshot olarak saklanır. Cari kart daha sonra güncellense bile geçmiş faturanın oluşturulduğu andaki vergi, adres, döviz ve ödeme bilgileri korunur.",
        ],
        "points": [
            "Vergi alanları yalnızca cari listesi için değil, belge anındaki mali görünüm için de kullanılır.",
            "KDV istisnası veya tevkifat aktifse kod alanı doğrulanmalıdır.",
            "Snapshot geçmiş belgenin sonradan değişmesini engelleyen değişmez kayıttır.",
        ],
        "related": ["audit-ve-degisiklik", "cari-kart"],
        "keywords": "vergi mükellefi vergi statüsü kdv istisnası tevkifat snapshot fatura",
    },
    {
        "slug": "audit-ve-degisiklik",
        "title": "Değişiklik geçmişi ve audit",
        "category": "Cari Yönetimi",
        "audience": "Muhasebe ve yönetici",
        "summary": "Cari, adres ve iletişim değişikliklerinin neden geçmişte tutulduğunu öğrenin.",
        "body": [
            "Audit kaydı, kim tarafından hangi alanın ne zaman ve hangi nedenle değiştirildiğini gösterir. Değişiklik Nedeni alanı mali veya operasyonel açıdan önemli güncellemelerin bağlamını korur.",
            "Versiyon kaydı cari kartın dönemsel görünümünü, audit kaydı ise değişikliğin olay bazlı ayrıntısını gösterir. Bu kayıtlar geçmişi silmeden güncel kartı kullanabilmeyi sağlar.",
        ],
        "points": [
            "Vergi, adres ve iletişim değişiklikleri geçmişte izlenebilir olmalıdır.",
            "Audit geçmişi silme veya sonradan değiştirme yerine açıklama ve denetim sağlar.",
            "Eski mali belgeler snapshot ile, kart değişiklikleri audit ile korunur.",
        ],
        "related": ["vergi-ve-belge-snapshot", "cari-workflow"],
        "keywords": "audit log değişiklik geçmişi versiyon neden eski yeni değer denetim",
    },
    {
        "slug": "cari-workflow",
        "title": "Mükerrer cari ve kredi limiti onayı",
        "category": "Cari Yönetimi",
        "audience": "Yönetici ve satış",
        "summary": "Mükerrer cari birleştirme ve risk limiti değişikliği neden doğrudan yapılmaz?",
        "body": [
            "Mükerrer cari birleştirme ve kredi limiti değişikliği geçmiş işlemleri etkileyebileceği için talep ve karar akışıyla yürütülür. Talep nedeni, talep eden kullanıcı, karar veren kullanıcı ve karar notu saklanır.",
            "Bir cari pasif hâle getirildiğinde geçmiş bağlantılar korunur. Birleştirme kararı verilmeden ana kayıt veya bağlı finansal ilişkiler doğrudan silinmemelidir.",
        ],
        "points": [
            "Birleştirme talebi beklemede, onaylandı veya reddedildi olarak izlenir.",
            "Risk limiti ve vade değişikliği onay gerekçesiyle kaydedilir.",
            "İlişkili kayıtları olan cari fiziksel olarak silinmek yerine pasife alınır veya kontrollü birleştirilir.",
        ],
        "related": ["cari-kart", "audit-ve-degisiklik"],
        "keywords": "mükerrer cari birleştirme kredi limiti risk vade onay talep karar",
    },
    {
        "slug": "firma-kontaklari",
        "title": "Firma Kontakları ve yetkili kişiler",
        "category": "Parazit Mail Desk",
        "audience": "Tüm kullanıcılar",
        "summary": "Cari karttaki genel iletişim ile firma yetkilisi kayıtlarının farkını açıklayın.",
        "body": [
            "Firma Kontakları, bir firmadaki belirli kişileri ve görevlerini tutar. Muhasebe, satın alma, yönetim, depo/sevkiyat veya e-fatura gibi roller kişiye bağlanabilir.",
            "Cari karttaki genel iletişim bilgileri firma seviyesindeki ortak kanallardır. Yetkili kişilerin e-posta ve cep telefonu kanalları ise belirli bir kişiye bağlıdır ve Yeni İleti ekranında alıcı olarak seçilebilir.",
        ],
        "points": [
            "Firma seçimi kişiyi doğru cariyle bağlar.",
            "E-posta kanalı mesaj alıcı seçiminde kullanılabilir.",
            "Birincil kanal tüm kayıtlar için tek varsayılan değil, kanal türüne göre öncelikli kayıttır.",
        ],
        "related": ["yeni-ileti", "maildesk-klasorler", "cari-kart"],
        "keywords": "firma kontakları yetkili kişi rol eposta cep telefonu birincil kanal",
    },
    {
        "slug": "yeni-ileti",
        "title": "Yeni İleti nasıl oluşturulur?",
        "category": "Parazit Mail Desk",
        "audience": "Tüm kullanıcılar",
        "summary": "Firma seçimi, TO/CC/BCC, taslak, ek dosya ve gönderim kuyruğu akışını öğrenin.",
        "body": [
            "Yeni İleti oluştururken önce Firma seçilir. Bu seçim, alıcı listesini ilgili cari ve yetkili kişilerle sınırlar; iletiyi firma bağlamına bağlar.",
            "Alıcılar TO, CC veya BCC türüyle eklenir. Taslağı Kaydet ile ileti üzerinde çalışmaya devam edilir; Gönderim Kuyruğuna Al seçildiğinde ileti outbox worker tarafından gönderilmek üzere kuyruğa alınır.",
        ],
        "points": [
            "Firma seçimi, iletiyi doğru cariyle ilişkilendirir.",
            "Gönderim öncesi alıcı adresi, konu, gövde ve ekler kontrol edilmelidir.",
            "Gönderilenler klasörü relay kabulünü gösterir; kesin mailbox teslimatı için bounce/teslimat bilgisi gerekir.",
        ],
        "related": ["firma-kontaklari", "maildesk-klasorler", "maildesk-ek-dosya"],
        "keywords": "yeni ileti taslak alıcı to cc bcc gönderim kuyruğu firma",
    },
    {
        "slug": "maildesk-ek-dosya",
        "title": "Güvenli ek dosya kullanımı",
        "category": "Parazit Mail Desk",
        "audience": "Tüm kullanıcılar",
        "summary": "İzin verilen dosya türü, boyut ve güvenlik kontrolünün neden uygulandığını açıklayın.",
        "body": [
            "Mail Desk güvenli ek akışında izin verilen dosya türleri PDF, PNG, JPG, TXT, CSV ve XLSX ile sınırlıdır. Dosya başına boyut sınırı, depolama anahtarı ve SHA-256 metadata’sı kontrol edilir.",
            "Ek dosya webroot dışında saklanır ve mesaj ekine snapshot bilgisiyle bağlanır. Antivirüs/CDR taraması sonraki güvenlik fazı olarak ayrıca eklenmelidir.",
        ],
        "points": [
            "Dosya uzantısı tek başına güvenlik kanıtı değildir; içerik imzası da kontrol edilir.",
            "SHA-256 aynı dosyanın ve bütünlük bilgisinin izlenmesine yardım eder.",
            "Belge paylaşım izni olmayan alıcıya otomatik gönderim yapılmamalıdır.",
        ],
        "related": ["yeni-ileti", "maildesk-klasorler"],
        "keywords": "ek dosya pdf png jpg csv xlsx boyut sha256 güvenli depolama",
    },
    {
        "slug": "maildesk-klasorler",
        "title": "Taslak, Outbox, Gönderilenler ve Başarısızlar",
        "category": "Parazit Mail Desk",
        "audience": "Tüm kullanıcılar",
        "summary": "Mail Desk klasörlerinin birbirinden farkını ve hangi durumda ne yapılacağını öğrenin.",
        "body": [
            "Taslaklar üzerinde çalışılan iletilerdir. Giden Kutusu, gönderim için kuyruğa alınmış ve worker tarafından işlenmeyi bekleyen iletileri gösterir. Gönderilenler relay kabulünü, Başarısızlar ise retry sınırını aşan veya kalıcı hata alan iletileri gösterir.",
            "Bir iletinin başarısız olması durumunda hata mesajı ve gönderim denemeleri incelenmeli; alıcı adresi, SMTP bağlantısı veya dosya güvenlik durumu düzeltilmeden tekrar kuyruğa alınmamalıdır.",
        ],
        "points": [
            "Outbox worker claim/lease ile aynı iletiyi iki worker’ın aynı anda almasını önlemeye çalışır.",
            "Geçici hatalarda sonraki deneme zamanı uygulanır.",
            "Başarısız ileti operasyonel inceleme gerektirir; sessizce silinmemelidir.",
        ],
        "related": ["yeni-ileti", "smtp-kurulumu"],
        "keywords": "taslak outbox giden kutusu gönderilen başarısız retry worker lease",
    },
    {
        "slug": "smtp-kurulumu",
        "title": "SMTP Admin kurulumu",
        "category": "Yönetici Rehberi",
        "audience": "SA / ADMIN",
        "summary": "SMTP profilini güvenli biçimde kaydetme ve bağlantıyı doğrulama adımlarını açıklayın.",
        "body": [
            "SMTP profilinde host, port, güvenlik modu, kullanıcı adı ve gönderen adresi tanımlanır. Kullanıcı adı girilmişse parola gerekir; parola formda tekrar gösterilmez ve veritabanında Fernet ciphertext olarak saklanır.",
            "Kurulum sırası şöyledir: önce profil kaydedilir, sonra Bağlantıyı Test Et ile relay ve AUTH kontrol edilir, ardından yalnızca yetkili bir test adresine Test E-postası gönderilir. Gerçek outbox gönderimi bu kontrolden sonra açılmalıdır.",
        ],
        "points": [
            "STARTTLS, SSL ve NONE modlarının sağlayıcı gereksinimiyle eşleştiği doğrulanmalıdır.",
            "SMTP bağlantısının başarılı olması, alıcı mailbox teslimatını garanti etmez.",
            "SPF, DKIM, DMARC ve From domain alignment ayrıca izlenmelidir.",
        ],
        "related": ["fernet-secret", "maildesk-klasorler"],
        "keywords": "smtp host port starttls ssl none kullanıcı adı parola test bağlantı",
        "admin_only": True,
    },
    {
        "slug": "fernet-secret",
        "title": "Fernet anahtarı ve secret güvenliği",
        "category": "Yönetici Rehberi",
        "audience": "SA / ADMIN",
        "summary": "Fernet encryption key’in neden DB’ye veya kaynak koda yazılmaması gerektiğini açıklayın.",
        "body": [
            "Fernet anahtarı, DB’de şifreli duran SMTP secret’ı çalışma anında çözmek için kullanılır. Anahtar ortam değişkeni veya secret manager üzerinden sağlanmalı; kaynak koda, migration dosyasına, Help Center içeriğine veya normal DB tablolarına yazılmamalıdır.",
            "Anahtar kaybolursa mevcut ciphertext çözülemez; anahtar ele geçirilirse ciphertext’ler çözülebilir. Bu nedenle sonraki güvenlik fazında MultiFernet key ring, rotation audit’i, re-wrap ve rollback adımları uygulanmalıdır.",
        ],
        "points": [
            "Public config response’unda parola veya ciphertext gösterilmez.",
            "Parolayı değiştirmeden formu kaydetmek mevcut secret’ı korur.",
            "Key rotation, yeni key ile şifreleme ve eski key ile kontrollü deşifre penceresi gerektirir.",
        ],
        "related": ["smtp-kurulumu"],
        "keywords": "fernet encryption key secret rotation key ring password şifre",
        "admin_only": True,
    },
]

FIELD_HELP = {
    "cari.cariTipID": {
        "title": "Cari Tipi",
        "summary": "Cari kaydının müşteri, tedarikçi veya benzeri sınıflandırmasıdır.",
        "why_required": "Kayıt sınıfı bilinmeden cari filtreleri, raporları ve ticari yönlendirmeler doğru çalışmaz.",
        "related": ["cari-kart"],
        "example": "Müşteri, Tedarikçi veya ilgili kurum tanımı.",
    },
    "cari.cariKod": {
        "title": "Cari Kod",
        "summary": "Cariyi ERP içinde benzersiz tanımlayan iş kodudur.",
        "why_required": "Fatura, cari hareket, rapor ve Mail Desk firma bağlantıları bu kodla izlenir.",
        "related": ["cari-kart", "firma-kontaklari"],
        "example": "MUS-000125 veya TED-000089.",
    },
    "cari.genelAdresFaturaMi": {
        "title": "Genel adresi fatura adresi olarak kullan",
        "summary": "Genel adres bilgisini Fatura Adresi tipine de kaydeder.",
        "why_required": "Aynı adres faturalamada kullanılacaksa adresi ikinci kez elle girmeyi önler ve fatura seçiminde kullanılabilir hâle getirir.",
        "related": ["adres-ve-varsayilan"],
        "example": "Merkez adresi faturalama adresinizse işaretleyin.",
    },
    "cari.vergiStatusu": {
        "title": "Vergi Statüsü",
        "summary": "Carinin normal, muaf, istisna veya özel vergi durumunu belirtir.",
        "why_required": "Vergi alanlarının yorumlanmasını ve belge anındaki snapshot bilgisini doğru kurar.",
        "related": ["vergi-ve-belge-snapshot"],
        "example": "Normal, Muaf, İstisna veya Özel Statü.",
    },
    "cari.sonDegisiklikNedeni": {
        "title": "Değişiklik Nedeni",
        "summary": "Cari kartta yapılan önemli güncellemenin gerekçesidir.",
        "why_required": "Audit ve versiyon geçmişinde değişikliğin neden yapıldığını açıklamak için kullanılır.",
        "related": ["audit-ve-degisiklik"],
        "example": "Vergi numarası resmi belgeye göre güncellendi.",
    },
    "maildesk.contact.cariID": {
        "title": "Firma",
        "summary": "Yetkili kişiyi bir cari/firma kaydına bağlar.",
        "why_required": "Firma seçilmezse kişi doğru rehberde görünmez ve e-posta alıcı bağlamı kurulamaz.",
        "related": ["firma-kontaklari"],
        "example": "Yetkilinin çalıştığı cari kartı seçin.",
    },
    "maildesk.compose.recipients": {
        "title": "Alıcılar",
        "summary": "İletinin TO, CC veya BCC alıcılarını belirler.",
        "why_required": "Gönderilecek hedef olmadan ileti kuyruğa alınamaz.",
        "related": ["yeni-ileti", "firma-kontaklari"],
        "example": "Muhasebe yetkilisini TO, yöneticiyi CC olarak ekleyebilirsiniz.",
    },
    "maildesk.smtp.host": {
        "title": "SMTP Host",
        "summary": "E-posta relay sunucusunun hostname bilgisidir.",
        "why_required": "Mail Desk’in hangi sunucuya bağlanacağını belirler; host olmadan bağlantı kurulamaz.",
        "related": ["smtp-kurulumu"],
        "example": "smtp.example.com.",
        "admin_only": True,
    },
    "maildesk.compose.attachments": {
        "title": "Ek Dosyalar",
        "summary": "İletiye güvenlik kontrollerinden geçen dosyaları ekler.",
        "why_required": "Dosya türü, içerik imzası, boyut ve bütünlük kontrolleri ekin güvenli biçimde saklanıp gönderilmesine yardım eder.",
        "related": ["maildesk-ek-dosya", "yeni-ileti"],
        "example": "PDF, PNG, JPG, TXT, CSV veya XLSX; dosya başına 15 MB sınırı.",
    },
    "maildesk.smtp.password": {
        "title": "SMTP Parolası",
        "summary": "SMTP hesabının kimlik doğrulama secret’ıdır.",
        "why_required": "SMTP kullanıcı adı AUTH gerektiriyorsa relay bağlantısı için parola gerekir.",
        "related": ["smtp-kurulumu", "fernet-secret"],
        "example": "Gerçek parolayı Help Center’a veya destek mesajına yazmayın.",
        "admin_only": True,
    },
}


def get_article(slug):
    return next((item for item in ARTICLES if item["slug"] == slug), None)


def categories():
    return sorted({item["category"] for item in ARTICLES})


def search_articles(query="", category=""):
    query = (query or "").strip().lower()
    category = (category or "").strip()
    result = []
    for article in ARTICLES:
        if category and article["category"] != category:
            continue
        haystack = " ".join([
            article["title"], article["category"], article["summary"],
            article.get("keywords", ""), " ".join(article.get("points", [])),
        ]).lower()
        if query and query not in haystack:
            continue
        result.append(article)
    return result
