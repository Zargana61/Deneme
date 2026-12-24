# Parazit ERP – Kapsamlı Help Center Tasarım Raporu

## 1. Yönetici özeti

Parazit ERP için yalnızca “Sık Sorulan Sorular” sayfası oluşturmak yeterli olmayacaktır. Kullanıcının bir alanı doldururken aynı anda şu dört soruya cevap alması gerekir: **Bu alan ne için var? Neden zorunlu? Hangi kayıt veya modül buna bağlı? Yanlış girersem ne olur?**

Bu nedenle önerim, Help Center’ı tek bir menü altında toplanan uzun bir doküman yerine üç katmanlı bir yapı olarak kurmaktır:

| Katman | Kullanıcı deneyimi | Amaç |
| --- | --- | --- |
| **Yardım Merkezi** | Top bar’daki “Yardım” menüsü ve aranabilir ana sayfa | Modülleri, iş akışlarını ve kavramları öğretmek |
| **Bağlamsal yardım** | Her bölüm veya alan yanında `?` / bilgi ikonu | Kullanıcı ekranı terk etmeden alanı açıklamak |
| **İşlem sonucu yardımı** | Hata, uyarı ve başarı mesajının yanında “Neden?” bağlantısı | Kullanıcının hatayı düzeltmesini sağlamak |

Bu yaklaşımda Help Center, teknik ekibin yazdığı bir kullanım kılavuzu olmaktan çıkar; **uygulamanın iş kurallarını kullanıcıya açıklayan ikinci bir arayüz katmanı** hâline gelir.

## 2. Ana bilgi mimarisi

Top bar’da **Yardım** menüsü bulunmalı ve aşağıdaki girişleri içermelidir:

1. **Başlangıç Rehberi:** Parazit ERP’de cari, stok, fatura, sipariş ve Mail Desk ilişkisini anlatır.
2. **Modüller:** Cari Yönetimi, Parazit Mail Desk, Admin Dashboard, Stok, Fatura, Sipariş, Üretim ve Raporlar.
3. **Kavram Sözlüğü:** Cari, cari kod, snapshot, audit, varsayılan iletişim, alıcı snapshot’ı, outbox, pasif cari ve workflow gibi terimleri açıklar.
4. **İş Akışları:** Yeni cari açma, cari pasife alma, cari birleştirme talebi, kredi limiti onayı, firma yetkilisi ekleme, e-posta gönderme ve SMTP kurulumu.
5. **Hata ve Uyarılar:** Kullanıcıların karşılaşabileceği HTTP 400/403/404/409/500 ve iş kuralı mesajlarını kullanıcı dilinde çözer.
6. **Yönetici Rehberi:** Migration, SMTP, Fernet anahtarı, outbox worker, audit ve yedekleme bilgilerini yalnızca yetkili kullanıcılara gösterir.
7. **Sürüm Notları:** Hangi Help Center maddesinin hangi uygulama sürümünde güncellendiğini gösterir.

### Önerilen menü yerleşimi

| Konum | Öneri |
| --- | --- |
| Global top bar | `? Yardım` veya `Yardım Merkezi` bağlantısı |
| Sayfa başlığı | Başlığın sağında `Bu ekranı anlat` düğmesi |
| Alan label’ı | Yalnızca iş kuralı veya zorunluluk varsa küçük bilgi ikonu |
| Modal başlığı | Modalın sağ üstünde `Bu pencere ne işe yarar?` bağlantısı |
| Hata mesajı | Mesajın yanında `Neden bu hatayı aldım?` bağlantısı |

## 3. Her yardım maddesi için standart içerik şablonu

Bir yardım maddesi aynı formatta yazılmalı; böylece kullanıcı her ekranda aynı anlatım düzenini görmelidir.

> **Bu alan ne için?** Alanın iş amacını tek cümlede açıklar.  
> **Neden zorunlu?** Alanın boş bırakılamamasının iş veya veri bütünlüğü nedenini açıklar.  
> **Neye bağlı?** İlişkili tablo, ekran, rapor, workflow veya belge davranışını kullanıcı diliyle söyler.  
> **Nasıl doldurmalı?** Geçerli değer, format ve kısa örnek verir.  
> **Dikkat:** Yanlış değer girildiğinde oluşacak sonucu veya geri dönüşü zor davranışı açıklar.

Yönetici alanlarında buna iki bölüm daha eklenmelidir: **Yetki** ve **Geri alma/rotasyon**. Parola, Fernet anahtarı veya DB secret hiçbir yardım ekranında gerçek değer olarak gösterilmemelidir.

## 4. Cari Kart için ilk alan yardım sözlüğü

| Alan | Kullanıcıya verilecek açıklama | Bağlantısı / sonucu | Zorunluluk |
| --- | --- | --- | --- |
| Cari Tipi | Cari kaydının müşteri, tedarikçi veya benzeri sınıflandırmasını belirler. | Cari listesi filtreleri, raporlar ve sonraki ticari akışlar bu tanımı kullanır. Yanındaki `...` düğmesi tanım tablosunu açar. | Zorunlu; kaydın sınıfı bilinmeden cari doğru yönlendirilemez. |
| Cari Kod | Cariyi ERP içinde benzersiz tanımlayan iş kodudur. | Fatura, cari hareket, rapor, Mail Desk firma rehberi ve aramalarda kullanılır. | Zorunlu ve benzersiz olmalıdır. |
| Kayıt Türü | Kaydın firma mı şahıs mı olduğunu belirtir. | Firma adı ile ad-soyad alanlarının hangisinin kullanılacağını ve vergi kimliği alanlarının davranışını etkiler. | Zorunlu; koşullu alanların doğru açılması için gereklidir. |
| Firma Adı | Firma türündeki carinin resmi/ticari adıdır. | Cari listesi, fatura, firma rehberi ve Mail Desk firma bağlamında görünür. | Kayıt türü Firma ise zorunlu. |
| Ad / Soyad | Şahıs türündeki carinin kimlik adıdır. | Cari listesi, belge ve firma rehberinde görünen addır. | Kayıt türü Şahıs ise zorunlu. |
| Genel Adres | Cari için hızlı kullanılan ana adres bilgisidir. | `Genel Adres fatura adresi olarak kullan` işaretlenirse adres tipi bölümüne Fatura Adresi olarak da kaydedilir. | Genellikle isteğe bağlı; adresi olmayan cari açılabilir, ancak fatura/teslimat süreçlerinde eksik bilgi uyarısı verilmelidir. |
| Adres Tipi | Adresin kullanım amacını belirtir: Fatura, Sevkiyat, Depo/Fabrika veya Şube. | Fatura, sevkiyat ve diğer belge akışlarının hangi adresi kullanacağını belirler. | Adres satırı ekleniyorsa zorunlu. |
| Adres Başlığı | Kullanıcının adresi ayırt etmesi için verdiği kısa isimdir; örneğin “Merkez”, “İstanbul Depo”. | Aynı tipte birden çok adres varsa seçim ve okunabilirlik sağlar. | Teknik olarak isteğe bağlı olabilir; birden fazla aynı tip adres olduğunda önerilen alandır. |
| Varsayılan Adres | Aynı adres tipi içindeki öncelikli adresi belirtir. | Fatura veya sevkiyat ekranı otomatik adres seçerken bu kaydı önerir. | Her tip için en fazla bir varsayılan olmalıdır. |
| Vergi Mükellefi | Carinin vergi mükellefi olup olmadığını belirtir. | Vergi statüsü, belge ve rapor doğrulamalarında kullanılır. | İlk kayıt için varsayılan değer olabilir; özel durumlarda kullanıcı doğrulamalıdır. |
| Vergi Statüsü | Normal, Muaf, İstisna veya Özel Statü gibi vergi durumunu belirtir. | KDV/tevkifat alanlarının yorumlanmasına ve belge snapshot’ına yansır. | Her cari için iş anlamı taşıdığı için boş bırakılmaması önerilir; mevcut formda varsayılanı Normal’dir. |
| KDV İstisnası / Kodu | Carinin KDV istisnası kapsamını ve varsa yasal kodunu belirtir. | Fatura anındaki cari snapshot’ına alınır; geçmiş belge üzerindeki bilgi sonradan değişmez. | İstisna “Evet” ise kodu zorunlu hâle getiren koşullu doğrulama önerilir. |
| Tevkifat / Kodu | Tevkifat uygulanıp uygulanmadığını ve varsa kodunu belirtir. | Fatura hesaplama ve belge snapshot’ı için referans sağlar. | Tevkifat “Evet” ise kodu zorunlu hâle getiren koşullu doğrulama önerilir. |
| Değişiklik Nedeni | Vergi, adres veya ticari bilgi neden güncellendiğini açıklar. | Cari versiyon ve audit log’a yazılır; denetimde değişikliğin gerekçesi görülür. | Her değişiklikte zorunlu yapılması önerilir; özellikle vergi ve mali alanlarda. |
| Risk Limiti | Carinin açık hesapta ulaşabileceği ticari risk sınırıdır. | Kredi limiti onay workflow’una ve ileride fatura kontrolüne bağlanır. | İlk cari kaydında zorunlu olmayabilir; artırma/değiştirme talebinde gerekçe ve onay gerekir. |
| Vade Günü | Cari için varsayılan ödeme vadesini gün olarak belirtir. | Sipariş/fatura varsayılanlarına katkı sağlar; belge üzerinde uygulanabilir ticari değer olarak snapshot’lanmalıdır. | Zorunlu olmayan, 0 değeri “peşin/vade yok” anlamına gelen alandır. |
| Döviz | Ticari işlemlerde kullanılacak varsayılan para birimidir. | Fatura, cari hareket ve raporlarda varsayılan para birimi önerilir. | Varsayılan TRY olabilir; yabancı para carilerde doğrulanmalıdır. |
| Ödeme Tipi / Şekli | Ödeme zamanlaması ve yöntemini tanımlar. | Ticari belge ve tahsilat süreçlerinde kullanıcıya varsayılan öneri verir. `...` düğmesi tanımları yönetir. | Çoğu cari için zorunlu olması önerilir; belirsiz ticari koşul varsa “Tanımsız” tanımı kullanılabilir. |
| Plasiyer | Cariyle ilgilenen satış/personel sorumlusunu belirtir. | Satış, raporlama ve iş dağıtımında kullanılabilir. | İş modeline göre isteğe bağlı. |
| Açıklama | Serbest kullanıcı notudur. | Operasyonel bilgi sağlar; mali karar veya resmi geçmiş yerine geçmez. | İsteğe bağlı. |

## 5. Cari ilişkilerini kullanıcıya nasıl göstermeliyiz?

Kullanıcı bir cari alanının yalnızca tablodaki bir kolon olmadığını görmelidir. Cari detay sayfasında **“Bu bilgi nerede kullanılıyor?”** bölümü bulunmalıdır.

| Cari kaydı | Bağlı kayıt veya modül | Kullanıcıya açıklama |
| --- | --- | --- |
| `Tbl_100_Cari` | Cari ana kartı | Carinin güncel kimlik ve ticari ana kaydıdır. |
| `Tbl_101_CariAdres` | Adres satırları | Aynı carinin farklı amaçlara ait adresleridir. |
| `Tbl_103_Iletisim` | Genel iletişim | Firma genel telefon/e-posta gibi iletişim kanallarıdır. |
| `Tbl_100_CariYetkili` | Firma Kontakları | Firmadaki belirli kişinin rol ve görev bilgisidir. |
| `Tbl_105_CariYetkiliIletisim` | Yetkili kanalları | Kişinin e-posta, cep telefonu veya diğer kanal değerleridir. |
| `Tbl_100_CariVersiyon` | Versiyon geçmişi | Cari kartın dönemsel değişiklik görünümüdür. |
| `Tbl_100_CariDegisiklikLog` | Audit | Kim, neyi, ne zaman, hangi nedenle değiştirdi sorusunun kaydıdır. |
| `Tbl_900_CariBelgeSnapshot` | Fatura/belge geçmişi | Belge oluşturulduğu andaki cari bilgilerinin değişmez kopyasıdır. |

Bu anlatım özellikle “Cari kartta adresi değiştirirsem eski faturadaki adres de değişir mi?” sorusunu cevaplamalıdır: **Hayır; belge snapshot’ı geçmiş belgedeki değeri korumak için vardır.**

## 6. Parazit Mail Desk için yardım sözlüğü

| Kavram | Kullanıcıya verilecek açıklama |
| --- | --- |
| Firma Kontakları | Cari kartındaki genel iletişimlerden farklı olarak, firma içindeki yetkili kişileri ve onların kanallarını yönetir. |
| Yetkili kişi | Belirli bir firmada muhasebe, satın alma, yönetim, depo veya e-fatura gibi bir rolle ilişkilendirilmiş kişidir. |
| İletişim kanalı | Yetkili kişiye ulaşılacak e-posta, cep telefonu veya başka iletişim değeridir. Aynı kişi birden fazla kanala sahip olabilir. |
| Birincil kanal | Aynı kanal türü içindeki öncelikli e-posta veya telefon değeridir. “Her kaydın tek bir genel varsayılanı” değil, kanal türüne göre varsayılandır. |
| Doğrulandı mı? | Kanalın teyit edildiğini belirtir. İleride otomatik e-posta doğrulama ve teslimat güveni için kullanılmalıdır. |
| Paylaşım tercihi | Belirli bir belge kategorisinin belirli bir yetkili kanalına gönderilip gönderilemeyeceğini ve otomatik gönderim kararını tutar. |
| Taslak | Henüz gönderim kuyruğuna alınmamış, üzerinde çalışılan iletidir. |
| Giden Kutusu / Outbox | Gönderim için kuyruğa alınmış, worker tarafından işlenmeyi bekleyen iletidir. |
| Gönderilenler | SMTP sağlayıcısının kabul ettiği ve uygulamanın gönderim kaydını tamamladığı iletilerdir. Bu, alıcının mailbox’a kesin teslim edildiği anlamına gelmez. |
| Başarısızlar | Retry sınırını aşmış veya kalıcı hata almış iletilerdir. Hata nedeni ve denemeler incelenmelidir. |
| Alıcı snapshot’ı | Gönderim anındaki alıcı adresi ve adının kopyasıdır; yetkili kişi sonradan değişse bile geçmiş gönderim kime yapıldı bilgisi korunur. |
| Güvenli ek | İzin verilen dosya türü, boyutu, içerik imzası ve SHA-256 metadata’sı kontrol edilmiş dosyadır. |
| SMTP profili | Mail Desk’in hangi relay’e, hangi TLS modu ve gönderen bilgisiyle bağlanacağını belirleyen yönetici ayarlarıdır. |

## 7. SMTP Admin Dashboard yardım sözlüğü

| Alan | “Neden giriyorum?” açıklaması |
| --- | --- |
| Profil Adı | Birden fazla relay veya yedek profil geldiğinde profili ayırt etmek için kullanılır. |
| SMTP Host | E-postanın gönderileceği relay sunucusunun hostname bilgisidir. Bağlantı için zorunludur. |
| Port | SMTP servisinin dinlediği ağ portudur; STARTTLS için çoğunlukla 587, SSL için sağlayıcıya göre farklı olabilir. Host tek başına yeterli olmadığı için zorunludur. |
| Güvenlik Modu | Bağlantının STARTTLS, SSL veya NONE olarak nasıl kurulacağını belirtir. Üretimde şifrelenmemiş NONE modu özel olarak sınırlandırılmalıdır. |
| Kullanıcı Adı | SMTP relay’in AUTH hesabıdır. Sağlayıcı kimlik doğrulama istiyorsa parolayla birlikte gerekir. |
| Yeni Parola | SMTP hesabının secret’ıdır. Kaydedildiğinde formda geri gösterilmez; DB’de Fernet ciphertext olarak tutulur. Boş bırakılması mevcut parolayı korur. |
| Gönderen Adresi | E-postanın From adresidir. Teslimat ve domain alignment açısından doğrulanmalıdır. |
| Görünen Ad | Alıcı ekranında görünen firma/uygulama adıdır; kimlik doğrulama yerine geçmez. |
| Reply-To | Alıcının yanıtlarının yönleneceği adrestir; boşsa gönderen adresi kullanılabilir. |
| Bağlantıyı Test Et | Host, port, TLS ve AUTH bağlantısını denetler; tek başına gerçek e-posta göndermez. |
| Test E-postası | Yetkili kullanıcının belirlediği adrese gerçek bir test iletisi gönderir; rate limit ve audit uygulanmalıdır. |
| Fernet Encryption Key | DB’deki SMTP ciphertext’i çözmek için uygulama ortamında tutulan anahtardır. Kaynak koda, DB’ye veya Help Center’a yazılmaz. |

## 8. Help Center teknik tasarımı için tavsiyem

İlk sürümde yardım içeriğini doğrudan veritabanına koymak yerine **kaynak kodla sürümlenen Markdown/YAML içerik paketi** olarak başlatmak daha güvenlidir. Bunun nedeni, yardım metinlerinin uygulama sürümüyle birlikte değişmesi ve migration gerektirmeden test edilebilmesidir. İçerik oturduktan sonra, yalnızca yetkili editörlerin güncelleyebileceği bir yönetim ekranı ve `help_article` tablosu eklenebilir.

Önerilen başlangıç yapısı şöyledir:

```text
helpcenter/
├── __init__.py
├── routes.py
├── content/
│   ├── glossary.md
│   ├── workflows.md
│   ├── cari/
│   ├── maildesk/
│   └── admin/
├── manifest.yaml
└── templates/helpcenter/
    ├── index.html
    ├── article.html
    └── _context_panel.html
```

Her alan veya düğme HTML üzerinde `data-help-key="cari.cariKod"` gibi bir anahtarla yardım içeriğine bağlanmalıdır. Böylece label metni değişse bile yardım bağlantısı bozulmaz. Yardım API’si yalnızca public kullanıcı yardımını döndürmeli; SMTP secret, audit JSON içeriği veya yönetici operasyon bilgilerini normal kullanıcıya göstermemelidir.

## 9. Uygulanacak ekran davranışı

Kullanıcı Cari Kart ekranında `Cari Kod` alanının yanındaki `?` simgesine bastığında sağdan küçük bir panel açılmalıdır. Panel şu bölümleri göstermelidir:

1. **Kısa açıklama:** “Cariyi ERP içinde benzersiz tanımlayan iş kodudur.”
2. **Zorunluluk:** “Zorunludur; fatura, rapor ve Mail Desk firma bağlantısı bu kodu kullanır.”
3. **Örnek:** “MUS-000125 veya TED-000089.”
4. **Bağlı ekranlar:** “Cari listesi, Cari Detay, Fatura, Mail Desk Firma Kontakları.”
5. **İlgili konu:** “Cari kodu değiştirilir mi?” makalesine bağlantı.

Bu panel modalı kapatmadan açılmalı, formdaki girilmiş değerleri korumalı ve mobilde alt panel olarak görünmelidir. Uzun tooltip’ler yerine bu panel kullanılmalıdır; tooltip yalnızca tek cümlelik tanım için uygundur.

## 10. Yardım içeriği için rol bazlı görünürlük

| Rol | Görmesi gereken yardım |
| --- | --- |
| Normal kullanıcı | Cari, Firma Kontakları, mesaj oluşturma, taslak/gönderim, hata çözümü |
| Muhasebe kullanıcısı | Vergi statüsü, KDV istisnası, tevkifat, belge snapshot ve audit açıklamaları |
| Satış kullanıcısı | Risk limiti, vade, plasiyer, cari pasiflik ve kredi onayı |
| Yönetici | Mükerrer cari, kredi limiti onayı, audit ve raporlama |
| SA/ADMIN | SMTP, Fernet, migration, outbox worker, emergency disable ve secret rotation |

İçeriği role göre gizlemek yerine mümkün olan yerlerde “Bu konu yalnızca yöneticiler içindir” uyarısı gösterilebilir; fakat secret ve güvenlik operasyonlarının ayrıntısı yetkisiz kullanıcıya hiç gönderilmemelidir.

## 11. Öncelikli uygulama yol haritası

| Faz | İçerik | Sonuç |
| --- | --- | --- |
| **P0** | Global Yardım menüsü, aranabilir makale listesi, cari ve Mail Desk alan yardım sözlüğü, context panel | Kullanıcı temel alanların nedenini öğrenir |
| **P1** | Hata açıklamaları, ilişki haritası, workflow rehberleri, role-based içerik, yardım geri bildirimi | Kullanıcı sorununu kendi başına çözebilir |
| **P2** | Help article admin editörü, sürümleme, kullanım analitiği, “bu makale hangi ekranda kullanılıyor?” raporu | Help Center yaşayan bir ürün dokümanına dönüşür |

## Son tavsiye

Help Center’ı projenin en sonuna bırakmayalım. Cari Kart ve Parazit Mail Desk tamamlanmışken en doğru başlangıç noktası bu iki modülün **alan sözlüğü + ilişki haritası + workflow rehberi** üçlüsüdür. Ardından aynı şablon Stok, Fatura, Sipariş ve Üretim modüllerine uygulanabilir.

Özellikle iki kuralı koruyalım: Birincisi, yardım metni teknik tablo adını kullanıcıya zorunlu olmadıkça göstermemeli; teknik tablo ve kolon bilgisi yönetici/teknik rehberde kalmalıdır. İkincisi, her zorunlu alanın yanında yalnızca “zorunlu” yazmamalı, **hangi iş kararını koruduğunu** açıklamalıyız. Kullanıcı “Cari Kod neden zorunlu?” sorusunun cevabını aynı ekranda görmelidir.
