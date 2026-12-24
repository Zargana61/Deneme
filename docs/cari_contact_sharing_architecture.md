# Cari Yetkili ve Belge Paylaşım Modülü — Mimari Analiz

**Kapsam:** Firma yetkilileri, cep telefonu/e-posta bilgileri, görev ve departman, iletişim izinleri, belge paylaşımı, ekstre gönderimi, dosya ekleri, gönderim geçmişi ve menü yerleşimi.

## Yönetici özeti

Mevcut iletişim modülü şu anda cari ile iletişim tipi ve açıklama değerini eşleştiren faydalı bir temel sunuyor. Ancak yapı, “bu e-posta hangi yetkiliye ait?”, “bu kişi faturaları alabilir mi?”, “ekstre hangi adrese gönderilecek?”, “gönderim yapıldı mı ve hangi belge gönderildi?” sorularını cevaplayacak bir kişi/izin/paylaşım modeli içermiyor.

Bu nedenle mevcut `Tbl_103_Iletisim` tablosunu daha fazla alanla büyütmek yerine iletişimi iki katmana ayırmak daha doğrudur:

> **Cari**, şirket ana kaydıdır. **Cari yetkilisi**, o şirketteki kişidir. **İletişim kanalı**, kişinin e-posta/cep telefonu gibi adresidir. **Paylaşım tercihi**, hangi belge türünün hangi kanala gönderilebileceğini belirler. **Gönderim kaydı**, gerçekleşen paylaşımı değişmez biçimde saklar.

Benim net menü tavsiyem, bu alanı yeni bir ana menü olarak değil, mevcut **Cari** menüsünün altında ayrı bir çalışma ekranı olarak açmaktır. Cari kart içinde hızlı erişim korunmalıdır; ancak çok sayıda firma yetkilisini arama, eksik e-posta kontrolü, gönderim geçmişi ve toplu operasyonlar için bağımsız alt menü gerekir.

## Mevcut yapının sınırı

Mevcut iletişim satırı esas olarak `cariID`, `iletisimTipID`, `iletisimAciklama` ve `varsayilanMi` bilgilerini taşır. Bu model telefon, e-posta veya başka bir değeri cariyle ilişkilendirmeye uygundur; fakat bir kişi varlığını temsil etmez. Aynı firmada satın alma müdürü, muhasebe yetkilisi, genel müdür ve depo sorumlusu olduğunda her kaydın kime ait olduğu ve hangi işlevi üstlendiği belirsiz kalır.

Mevcut `cariID + iletişim tipi` varsayılan kuralı da kişi bazlı değildir. Bir firmada birden fazla e-posta bulunabilir; muhasebe e-postasının varsayılan olması, genel müdürün e-postasının da belge alabilmesini engellememelidir. Bu nedenle gelecek modelinde varsayılanlık “cari genelinde tek kayıt” değil, **yetkili + kanal türü + belge amacı** kapsamında çalışmalıdır.

Ayrıca şu anda e-posta gönderimi, ek dosya, gönderim durumu, başarısızlık nedeni, alıcı onayı ve belge snapshot ilişkisi bulunmamaktadır. Bu eksikleri iletişim modalının içine sıkıştırmak yerine ayrı bir modüler yüzey oluşturmak gerekir.

## Önerilen menü ve ekran kararı

### Cari kart içindeki hızlı erişim

Cari kart detayında veya düzenleme ekranında **Yetkililer ve İletişim** bölümü bulunmalıdır. Bu bölümde firma yetkilileri kompakt satırlar halinde görünür. Her satırda ad-soyad, görev, departman, cep telefonu, e-posta ve aktiflik durumu yer alır. Kullanıcı tek tıklamayla e-posta oluşturabilir, cep telefonu için arama bağlantısını kullanabilir ve yetkilinin belge alma tercihlerini görebilir.

Cari kartın amacı tek firmaya ait bilgiyi hızlıca görmek ve değiştirmektir. Bu nedenle burada tam gönderim geçmişi, tüm firmalarda arama ve toplu gönderim bulunmamalıdır. Cari kart içindeki **Belge Gönder** düğmesi ise ileride doğrudan fatura, ekstre veya seçilen dosya gönderim ekranını açabilir.

### Cari menüsü altında bağımsız ekran

Gönderim ve yetkili yönetimi için mevcut sidebar yapısında `Cari` başlığının altına şu alt menü önerilir:

| Menü | Amaç | İlk fazda gerekli mi? |
|---|---|---:|
| Cari Kartlar | Mevcut cari liste ve kart yönetimi | Evet |
| Cari Yetkililer | Tüm firmaların yetkililerini arama, filtreleme ve yönetme | Evet |
| Belge Paylaşım Geçmişi | Gönderilen belgeleri, alıcıları ve sonuçları izleme | İkinci faz |
| Paylaşım Tanımları | Belge türü, kanal ve varsayılan gönderim tercihleri | İkinci faz |

Bu yapı, ekranı tamamen cari kartın içine gömmekten daha kullanışlıdır. Aynı zamanda yeni bir ana menü açmadığı için sidebar’ı gereksiz büyütmez. Önerilen menü adı **Cari Yetkililer** olmalıdır; “İletişim” adı tek başına telefon rehberi algısı oluşturur ve ilerideki belge paylaşım amacını yeterince anlatmaz.

## Hedef veri modeli

### 1. Yetkili ana tablosu

Mevcut iletişim tablosu korunarak yeni bir `Tbl_104_CariYetkili` tablosu oluşturulmalıdır. Böylece mevcut kayıtların geriye dönük uyumluluğu bozulmaz ve yetkili kişi birinci sınıf bir varlık haline gelir.

| Alan | Açıklama |
|---|---|
| `yetkiliID` | Yetkili kişinin benzersiz kimliği |
| `cariID` | Bağlı firma/cari |
| `ad`, `soyad` | Kişi adı |
| `unvan` | Örneğin Finans Müdürü, Satın Alma Sorumlusu |
| `departman` | Muhasebe, Satın Alma, Depo, Yönetim gibi |
| `yetkiliRolID` | Sistem kodlu rol tanımı |
| `aktifMi` | Eski kişi silinmeden pasifleştirilebilir |
| `notlar` | Operasyonel açıklamalar |
| `olusturanKullaniciID`, `olusturmaTarihi`, `guncellemeTarihi` | Denetim alanları |

Yetkili rol tanımları görünen adla değil, değişmez sistem koduyla tutulmalıdır. Örnek kodlar `FINANCE`, `PURCHASING`, `MANAGEMENT`, `WAREHOUSE`, `EINVOICE`, `CONTRACT` olabilir. Kullanıcı “Muhasebe Yetkilisi” adını değiştirse bile belge paylaşım mantığı bozulmamalıdır.

### 2. Yetkili iletişim kanalları

`Tbl_105_CariYetkiliIletisim` tablosu bir kişinin birden çok kanalını tutmalıdır. Aynı kişinin iki e-posta adresi veya cep ve sabit telefonu olabilir.

| Alan | Açıklama |
|---|---|
| `yetkiliIletisimID`, `yetkiliID` | Kimlik ve sahiplik |
| `kanalTipi` | `EMAIL`, `MOBILE`, `PHONE`, ileride `WHATSAPP` vb. |
| `kanalDegeri` | E-posta veya telefon değeri |
| `etiket` | İş, kişisel, muhasebe, merkez gibi açıklama |
| `birincilMi` | Kişinin bu kanal türündeki birincil adresi |
| `dogrulandiMi`, `dogrulamaTarihi` | E-posta/telefon doğrulama sonucu |
| `aktifMi` | Kullanılabilirlik durumu |
| `olusturma/guncelleme` | Denetim bilgileri |

İletişim kanalı, kişi adıyla birlikte gösterilmelidir. Böylece sekreter “muhasebe e-postası hangisiydi?” sorusunu cari kartta hızlıca cevaplayabilir.

### 3. İletişim ve belge izinleri

Belge gönderimini yalnızca “varsayılan e-posta” ile yönetmek yetersizdir. `Tbl_106_CariPaylasimTercihi` gibi bir tabloda kişi, belge türü ve kanal ilişkisi tutulmalıdır.

Önerilen belge kategorileri `FATURA`, `EKSTRE`, `SIPARIS`, `SEVKIYAT`, `TEKLIF`, `SOZLESME`, `DIGER`dir. Her kayıt için `yetkiliID`, `kanalID`, `belgeKategorisi`, `gonderilebilirMi`, `otomatikMi`, `onayDurumu`, `izinKaynak`, `izinTarihi`, `retTarihi` ve `notlar` alanları bulunabilir.

Bu ayrım operasyonel iletişim ile pazarlama iletişimini karıştırmamak açısından önemlidir. Bir yetkili fatura alabilir, fakat kampanya veya pazarlama mesajı almayabilir. İzin alanları kurumun KVKK ve iletişim politikasına göre ayrıca gözden geçirilmelidir; yazılım tarafında izin kaynağı ve tarihinin saklanması denetlenebilirlik sağlar.

### 4. Gönderim kaydı ve ekler

İleride belge paylaşımı yapılırken gönderim işlemi HTTP isteği içinde doğrudan tamamlanmamalıdır. Önce outbox/gönderim kaydı oluşturulmalı, işlem arka planda gönderilmeli ve sonuç kaydedilmelidir. Önerilen yapılar şöyledir:

| Tablo | Görevi |
|---|---|
| `Tbl_107_CariGonderim` | Konu, kanal, belge türü, cari, oluşturan kullanıcı, durum, deneme sayısı, sağlayıcı mesaj ID’si ve hata bilgisi |
| `Tbl_108_CariGonderimAlici` | To/CC/BCC alıcıları, gönderim anındaki e-posta snapshot’ı ve alıcı sonucu |
| `Tbl_109_CariGonderimEk` | Belge/fatura/ekstre/dosya referansı, dosya adı, MIME tipi, boyut ve hash |
| `Tbl_110_CariDosya` | Yüklenen dosyanın güvenli depolama anahtarı, virüs tarama durumu ve erişim kayıtları |

Alıcı e-postası gönderim anında snapshot olarak saklanmalıdır. Yetkili kartında e-posta sonradan değişse bile geçmişte hangi adrese gönderim yapıldığı kaybolmamalıdır. Aynı şekilde fatura veya ekstre oluşturulduktan sonra değişen cari bilgileri geçmiş gönderim kaydını değiştirmemelidir.

## E-posta ve arka plan gönderim seçenekleri

Gönderim altyapısı için en az iki uygulanabilir yol vardır. Seçim, şirketin mevcut e-posta altyapısına ve teslimat raporu beklentisine göre yapılmalıdır.

| Yaklaşım | Kullanıcı deneyimi | Güçlü taraf | Trade-off | Kurulum karmaşıklığı |
|---|---|---|---|---|
| Kurum SMTP sunucusu | Kullanıcı uygulamadan gönderir; sonuç geçmişte görünür | Mevcut kurumsal posta altyapısı ve düşük vendor bağımlılığı | Teslim edildi/açıldı bilgisi sınırlı olabilir; SMTP ayarı ve güvenlik yönetimi gerekir | Orta |
| Microsoft 365 / Graph | Outlook/Sent Items ile uyumlu gönderim | Kurumsal hesap, gönderilmiş öğeler ve ekli ileti desteği | Tenant/OAuth izinleri, `Mail.Send` yetkisi ve yönetici onayı gerekir | Orta-yüksek |
| Transactional e-posta sağlayıcısı | Kuyruk, retry, bounce ve teslimat olayları daha iyi izlenir | Ölçeklenebilir teslimat ve izleme | Harici hesap, API anahtarı, maliyet ve veri aktarımı gerekir | Orta |

Microsoft Graph `sendMail` isteği ekli iletiyi destekler ve `202 Accepted` cevabı isteğin kabul edildiğini gösterir; bu cevap tek başına alıcının iletiyi teslim aldığı anlamına gelmez. Bu nedenle uygulamada `KABUL_EDILDI`, `GONDERILIYOR`, `GONDERILDI`, `BASARISIZ` ve mümkünse `BOUNCED` gibi durumlar tutulmalıdır.[2] Microsoft Graph ek türlerini dosya, öğe veya bağlantı olarak ayırır; bu da ileride büyük dosyalar için doğrudan ek yerine güvenli bağlantı paylaşımını mümkün kılar.[3]

İlk uygulama için benim tavsiyem, şirketin Microsoft 365 kullanıp kullanmadığı bilinmiyorsa **SMTP/kurumsal relay ile başlayıp sağlayıcı adaptör katmanı bırakmaktır**. Sağlayıcı bilgileri servis koduna gömülmemeli; `EmailProvider` benzeri bir arayüz üzerinden SMTP, Graph veya başka bir sağlayıcı sonradan değiştirilebilmelidir.

Gönderim, kullanıcı HTTP isteğini bekletmeden outbox kaydına alınmalıdır. Küçük kurulumda dakikada birkaç kez çalışan bir arka plan görevi yeterli olabilir; hacim büyüdüğünde kalıcı kuyruk worker’ına geçilir. Uygulama içinde Flask request thread’inde sonsuz arka plan thread’i başlatmak doğru değildir; restart, duplicate send ve hata tekrarları kontrol edilemez.

## Dosya, resim ve belge güvenliği

Belge, resim ve ekstre paylaşımı dosya yüklemeyi beraberinde getireceği için güvenlik bu fazın ilk gününden tasarlanmalıdır. Kullanıcı dosya adını doğrudan diskte kullanmamalı; uygulama tarafından UUID veya güvenli storage key üretilmelidir. Uzantı allowlist’i, gerçek MIME/signature kontrolü, boyut limiti, yetkili kullanıcı kontrolü, webroot dışı depolama ve antivirüs/sandbox taraması birlikte uygulanmalıdır. OWASP, dosya yükleme için bu kontrollerin yanı sıra CSRF koruması, dosya adının yeniden üretilmesi ve uygun durumda CDR temizlemesi önermektedir.[1]

E-posta ile büyük ekleri sürekli taşımak yerine iki gönderim modeli desteklenmelidir. Küçük PDF ve resimler doğrudan eklenebilir; büyük ekstre veya belge arşivleri ise süreli, yetkili ve tek kullanımlık indirme bağlantısıyla paylaşılabilir. Bağlantının cari ve alıcı yetkisiyle kontrol edilmesi, herkese açık URL kullanılmaması gerekir.

## Kullanıcı deneyimi akışları

### Sekreterin cari karttan yapacağı işlem

Sekreter cari detayını açar, **Yetkililer** bölümünde muhasebe veya satın alma yetkilisini görür, e-posta/cep telefonunu seçer ve gerekirse **Belge Gönder** düğmesine basar. Sistem belge türüne göre varsayılan alıcıları getirir; kullanıcı To/CC listesini kontrol eder, konu ve kısa mesajı düzenler, ek belgeyi görür ve gönderimi onaylar. Gönderim tamamlandığında ekranda yalnızca “mail gitti” değil, **gönderim kaydı oluşturuldu / sağlayıcı kabul etti / başarısız** gibi gerçek durum gösterilir.

### Cari Yetkililer menüsünden yapılacak işlem

Kullanıcı tüm carilerde ad, görev, e-posta, telefon, yetki rolü ve eksik bilgi filtreleriyle arama yapar. “E-postası eksik yetkililer”, “fatura alıcısı tanımlanmamış cariler” ve “pasif yetkililer” gibi kalite görünümleri bulunur. Bu ekran, cari kart içinden yapılması zor olan veri kalite ve toplu bakım işlerini çözer.

### Belge ekranından yapılacak işlem

İleride fatura, sipariş veya ekstre detayında **Belgeyi Paylaş** düğmesi bulunmalıdır. Düğme cari yetkililer ekranına yönlendirmek yerine belge bağlamını koruyan bir paylaşım penceresi açar. Burada yalnızca o belge türünü almasına izin verilen yetkililer öncelikli gösterilir.

## Yetki ve denetim modeli

Bu modül için cari yazma yetkisi tek başına yeterli olmayabilir. Önerilen yetkiler `cari_yetkili_okuma`, `cari_yetkili_yazma`, `cari_paylasim_gonderme`, `cari_gonderim_gecmisi_gorme`, `cari_dosya_yukleme` ve `cari_paylasim_ayari_yonetme` şeklinde ayrılmalıdır.

Her yetkili veya kanal değişikliği audit kaydına yazılmalıdır. Gönderim kaydı ise ayrı ve append-only bir geçmiş olarak tutulmalıdır. Alıcı e-postası, konu, belge snapshot ID’si, ek hash’i, gönderen kullanıcı, sağlayıcı ve hata mesajı denetimde gösterilmelidir. Gönderim geçmişinden kayıt silmek yerine iptal/ret açıklaması eklenmelidir.

## Aşamalı uygulama planı

| Faz | İçerik | Sonuç |
|---:|---|---|
| 1 | `Tbl_104_CariYetkili`, `Tbl_105_CariYetkiliIletisim`, rol tanımları; cari detayda Yetkililer bölümü | Sekreter firmadaki kişiyi ve doğru kanalı görür. |
| 2 | `Tbl_106_CariPaylasimTercihi`; belge kategorileri, alıcı izinleri, eksik bilgi kalite ekranı | Hangi yetkilinin hangi belgeyi alacağı netleşir. |
| 3 | `Tbl_107–110` gönderim, alıcı, ek ve dosya tabloları; outbox ve audit | Gönderim geçmişi ve ek güvenliği oluşur. |
| 4 | SMTP/Graph/sağlayıcı adaptörü; retry, bounce ve teslimat durumları | Gerçek e-posta gönderimi güvenli ve izlenebilir olur. |
| 5 | Fatura/ekstre/sipariş ekranlarında Belge Paylaş düğmesi | Belgeler cari yetkililerine bağlamlı gönderilir. |

## Son karar

Bu bölümü yalnızca mevcut iletişim modalına eklemek doğru değildir. Modal, bir cari kart içindeki hızlı kayıt ve düzenleme işini sürdürmelidir; fakat yetkililer ve belge paylaşımı için **Cari menüsü altında “Cari Yetkililer” adlı ayrı bir ekran** açılmalıdır. Yeni bir ana menü başlığı açmaya gerek yoktur; mevcut `Cari` başlığının alt menüsü yeterlidir.

Kesin önerilen yapı şöyledir:

> **Cari → Cari Kartlar** hızlı ana veri yönetimi için; **Cari → Cari Yetkililer** tüm firmaların kişi/kanal/izin yönetimi için; ilerleyen fazda **Cari → Belge Paylaşım Geçmişi** gönderim kayıtları için.

İlk uygulama adımı e-posta göndermek değil, yetkili kişi modelini doğru kurmaktır. Yetkili, iletişim kanalı ve belge paylaşım izni doğru ayrılmadan gönderim düğmesi eklenirse sistem kısa vadede çalışır görünür; ancak yanlış kişiye fatura/ekstre gönderme, eski e-posta adresinin geçmişi bozması ve denetim kaybı riski oluşur.

## Kaynaklar

[1]: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html "OWASP File Upload Cheat Sheet"

[2]: https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0 "Microsoft Graph — Send mail"

[3]: https://learn.microsoft.com/en-us/graph/api/message-post-attachments?view=graph-rest-1.0 "Microsoft Graph — Add attachment"

[4]: https://datatracker.ietf.org/doc/html/rfc2045 "RFC 2045 — MIME Part One"


## Outlook mantığına göre revize edilen ürün tanımı

Kullanıcının son açıklamasıyla hedef, yalnızca “yetkili yönetimi” değil, cari bağlamlı bir **kurumsal iletişim merkezi**dir. Bu merkez Outlook’un ekran ve davranış mantığını örnek alır; ancak şirket içi ERP için gerekli cari, belge ve denetim bağlarını ayrıca taşır.

### Kullanıcının göreceği ana yapı

Sidebar altında yeni bir ana bölüm değil, mevcut **Cari** başlığı altında **Cari İletişim Merkezi** alt menüsü bulunmalıdır. Bu ekran Outlook’taki üç bölümlü düzene benzer:

| Bölge | Outlook karşılığı | Parazit ERP karşılığı |
|---|---|---|
| Sol kolon | Inbox, Drafts, Sent Items, folders | Gelen kutusu entegrasyonu seçilirse Gelen, Taslaklar, Gönderilenler, Başarısızlar, Cari klasörleri |
| Orta kolon | Mesaj listesi | Cari/konu/tarih/durum filtreli konuşma ve mesaj listesi |
| Sağ panel | Reading pane / contact card | Mesaj gövdesi, firma/yetkili kartı, belge snapshot’ı ve ekler |

İlk sürümde dışarıdan gelen e-postaları içeri almak zorunlu değildir. Bu nedenle başlangıç klasörleri **Taslaklar**, **Gönderilenler**, **Başarısızlar** ve **Cari Bazlı Görünüm** olabilir. Kurumsal posta sağlayıcısı bağlantısı daha sonra eklenecekse Gelen kutusu ve yanıt zinciri de aynı modele bağlanır.

### Outlook benzeri temel kullanıcı akışları

Kullanıcı **Yeni İleti** düğmesine bastığında önce cari arar, sonra firma içindeki yetkili kişileri alıcı olarak seçer. To, CC ve BCC alanları; kişi adı, görev, e-posta ve cari adıyla birlikte autocomplete olarak çalışır. Birden fazla yetkilinin e-postası seçilebilir. Konu ve mesaj gövdesi yazılır, dosya veya ERP belgesi eklenir ve ileti gönderilmeden önce alıcı/ek özeti gösterilir.

Kullanıcı mesajı hemen göndermek istemezse ileti **Taslaklar** klasörüne kaydedilir. Taslak; cari, yetkili alıcılar, konu, gövde, ekler ve son düzenleme tarihiyle yeniden açılabilir. Microsoft Graph’ın mesaj modeli de taslağın önce oluşturulup daha sonra gövde, alıcı ve eklerle güncellenmesini; sonrasında gönderilmesini destekler.[5]

Gönderimden sonra ileti **Gönderilenler** klasörüne taşınır. Gönderilen kayıtta hangi cari, hangi yetkili, hangi e-posta adresi, hangi ERP kullanıcısı ve hangi belgelerin kullanıldığı görünür. Outlook’ta gönderilen iletilerin Sent Items altında tutulması ve arama ile bulunması kullanıcı alışkanlığı açısından doğru bir referanstır.[7]

### Cari kart ile iletişim merkezi bağlantısı

Cari kart içindeki iletişim bölümü tamamen kaldırılmamalıdır. Orası, iletişim merkezinin hızlı kişi kartı görünümü olur. Cari kartta şu düğmeler bulunmalıdır:

| Düğme | İşlev |
|---|---|
| Yetkililer | Bu firmaya bağlı kişileri ve görevlerini gösterir |
| Yeni İleti | Cari seçimi hazır şekilde iletişim merkezinde compose ekranını açar |
| Gönderim Geçmişi | Yalnızca bu firmaya ait gönderilen iletileri listeler |
| Belge Gönder | Fatura/ekstre/sipariş bağlamını ileti ekranına taşır |
| Kişi Kartını Aç | Yetkilinin iletişim, izin ve geçmiş bilgilerini gösterir |

Bu sayede kullanıcı cari karttan çıkmadan hızlı işlem yapabilir; kapsamlı posta yönetimi gerektiğinde iletişim merkezine geçer. Outlook People yaklaşımında kişi listesi, arama, kişi kartı ve kişi kartından doğrudan mesaj aksiyonu bulunması bu yerleşim kararını destekleyen iyi bir örnektir.[6]

## Outlook tarzı hedef veri modeli

### Mesaj ve klasör modeli

`Tbl_107_CariMesaj` tablosu iletişim merkezinin ana tablosu olmalıdır. Mesajın `mesajID`, `cariID`, `konusmaID`, `klasor`, `durum`, `gonderenKullaniciID`, `konu`, `govdeHTML`, `govdeText`, `taslakMi`, `olusturmaTarihi`, `guncellemeTarihi`, `gonderimTarihi`, `providerMessageID` ve `hataMesaji` alanları bulunmalıdır. `klasor` için en az `DRAFT`, `SENT`, `FAILED`, `ARCHIVED` değerleri gerekir.

`konusmaID` ayrı bir mantıksal grup kimliğidir. Aynı cari ve aynı konu altında yapılan cevaplar tek konuşma görünümünde toplanabilir. Dış posta kutusu entegrasyonu geldiğinde sağlayıcının `conversationId`, `internetMessageId` ve `inReplyTo` alanları bu yapıya eşlenebilir. Microsoft Graph mesaj kaynağı da alıcı listeleri, konuşma kimliği, ek bilgisi, taslak durumu ve özel metadata alanlarını destekler.[6]

### Alıcı ve yetkili bağlantısı

`Tbl_108_CariMesajAlici` tablosunda `mesajID`, `yetkiliID`, `kanalID`, `aliciTipi`, `gonderimAdresSnapshot`, `gonderimAdSnapshot`, `izinKontrolSonucu` ve `teslimatDurumu` tutulmalıdır. `aliciTipi` `TO`, `CC`, `BCC` değerlerinden birini alır. E-posta adresi sonradan değişse bile gönderim geçmişi alıcının o anki adresini göstermelidir.

Alıcı seçim ekranı doğrudan serbest e-posta yazmaya izin verebilir; fakat cari dışı alıcılar açıkça “harici adres” olarak işaretlenmeli ve gerekirse ikinci bir onay istemelidir. Bu, yanlış firmaya belge gönderme riskini azaltır.

### Ek ve ERP belgesi bağlantısı

`Tbl_109_CariMesajEk` tablosu iki tür ek taşımalıdır: `DOSYA` ve `ERP_BELGE`. ERP belgesi için fatura/sipariş/ekstre kimliği ve mümkünse kesinleşmiş snapshot kimliği tutulur. Böylece kullanıcı “bu e-postaya hangi faturayı ekledik?” sorusunu cevaplayabilir. Fiziksel dosya için storage key, görünen dosya adı, MIME tipi, boyut, SHA-256 hash ve güvenlik tarama durumu tutulur.

## Ekran tasarım kararı

İlk uygulanacak ekran, Outlook’un sadeleştirilmiş üç kolonlu yapısı olmalıdır:

```text
┌──────────────────┬──────────────────────────────┬─────────────────────────────┐
│ Klasörler        │ Mesaj / konuşma listesi      │ Okuma ve kişi paneli         │
│                  │                              │                             │
│ Yeni İleti       │ Firma · Yetkili · Konu        │ Konu                         │
│ Cari             │ Son tarih · Durum             │ Alıcılar                     │
│ Taslaklar        │ Ek simgesi · Cari kodu        │ Mesaj gövdesi                │
│ Gönderilenler    │ Arama / filtre                │ Ekler                        │
│ Başarısızlar     │                              │ Firma/yetkili kartı          │
└──────────────────┴──────────────────────────────┴─────────────────────────────┘
```

Dar ekranlarda üç kolon zorlanmamalıdır. Mobil veya küçük ekran görünümünde önce klasörler, sonra mesaj listesi, sonra mesaj detayı açılır. Kullanıcının aynı anda tüm panelleri görmek zorunda kalmaması erişilebilirlik ve okunabilirlik açısından daha doğrudur.

## İlk sürümde ne yapılmalı, ne ertelenmeli?

| İlk sürümde yapılmalı | Sonraki sürüme bırakılmalı |
|---|---|
| Cari bazlı kişi/yetkili kartı | Dış e-posta gelen kutusunun tam senkronizasyonu |
| To/CC/BCC alıcı seçimi | Gelişmiş Outlook klasörleri ve kurallar |
| Taslak kaydetme | Takvim/toplantı entegrasyonu |
| Gönderilenler ve başarısızlar | Otomatik cevap, imza senkronizasyonu |
| ERP belgesi ve güvenli dosya eki | Büyük ölçekli mail merge |
| Cari/konu/tarih araması | Gelişmiş konuşma algoritması |
| Yetkili ve izin audit’i | Harici kişilerden gelen e-posta importu |

İlk sürümün “tam Outlook” olması gerekmemektedir. Doğru hedef **ERP içindeki cari ve belge bağlamını bilen, Outlook kullanım alışkanlığını taşıyan bir gönderim merkezi**dir. Bu sınır korunmazsa proje e-posta sunucusu, kişi yönetimi, takvim ve ERP belge motorunu aynı anda çözmeye çalışır.

## Sağlayıcı ve çalışma modeli

Gönderim sağlayıcısı değişebilir; iletişim merkezi veri modeli sağlayıcıdan bağımsız kalmalıdır. SMTP ile gönderim, Microsoft Graph veya transactional e-posta sağlayıcısı için ayrı adapter katmanları kullanılmalıdır. Gönderim kaydı önce veritabanında `OUTBOX` olarak oluşturulmalı, arka plan işleyicisi tarafından gönderilmeli ve sağlayıcının cevabı kaydedilmelidir.

Microsoft Graph’ta taslak oluşturma `201 Created` ile sonuçlanır ve taslak varsayılan olarak Drafts klasörüne kaydedilir; daha sonra gönderim ayrı bir işlemle yapılabilir.[5] Doğrudan gönderim ise `202 Accepted` dönebilir; kabul, teslim garantisi değildir. Bu yüzden uygulama arayüzü “Gönderim kuyruğa alındı” ile “Teslim edildi” durumlarını birbirinden ayırmalıdır.[2]

## Revize nihai karar

> **Yeni ana menü:** Hayır.  
> **Cari altında bağımsız ekran:** Evet — `Cari → Cari İletişim Merkezi`.  
> **Cari kart bağlantısı:** Evet — Yetkililer, Yeni İleti, Belge Gönder ve Gönderim Geçmişi hızlı aksiyonları.  
> **İlk teknik hedef:** Kişi/yetkili + iletişim kanalı + taslak/gönderilen mesaj + alıcı snapshot + ERP belgesi eki.

Bu tasarım, kullanıcının zihnindeki Outlook davranışını karşılar; aynı zamanda cari kartın ve ilerideki fatura/ekstre modüllerinin ihtiyaç duyduğu bağları kaybetmez. İletişim modalı yalnızca küçük bakım işlemleri için kalır. Asıl iletişim deneyimi bağımsız, üç panelli **Cari İletişim Merkezi** olur.
