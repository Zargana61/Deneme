# Parazit ERP Help Center – İlk Uygulama Teslimi

## Uygulanan kapsam

Parazit ERP’ye ilk Help Center sürümü eklenmiştir. Global ERP topbar’ında **Yardım** bağlantısı bulunur. Bu bağlantı oturum açmış kullanıcıları `/help/` ana sayfasına götürür. Ana sayfada arama, kategori filtresi, kullanıcıya açık yardım konuları ve önerilen başlangıç rehberi yer alır.

Help Center içeriği ilk fazda kaynak kodla sürümlenen `helpcenter/content.py` katalogunda tutulur. Bunun avantajı, yardım metninin uygulama sürümüyle birlikte test edilebilmesi ve henüz DB migration’ına ihtiyaç duyulmamasıdır. Daha sonraki fazda yalnızca yetkili editörlerin kullanacağı DB tabanlı makale yönetimi eklenebilir.

## Kullanıcı deneyimi

Makale sayfası her içerikte aynı anlatım düzenini kullanır: konu özeti, iş amacı, “Bilmeniz gerekenler” bölümü ve ilgili yardım konuları. Cari, vergi/snapshot, audit, mükerrer cari/kredi onayı, Firma Kontakları, Yeni İleti, güvenli ek dosya ve Mail Desk klasörleri için ilk içerik paketi hazırdır.

Yönetici içeriği normal kullanıcıdan gizlenir. SMTP kurulumu ve Fernet secret makaleleri yalnızca `admin` veya `sa` oturumlarında listelenir; yönetici makalesi ve admin alan yardım API’si normal kullanıcıya 404 döner.

## Bağlamsal yardım

Global layout’a ortak `contextHelpPanel` eklenmiştir. Cari Kart, Mail Desk ve SMTP Admin ekranlarındaki kritik alanların yanına `?` ikonları eklenmiştir. İkona tıklandığında `/help/api/field/<field_key>` endpoint’i üzerinden şu bilgiler yüklenir:

| Bilgi | Açıklama |
| --- | --- |
| Alan başlığı | Kullanıcının hangi alana yardım istediğini açıklar |
| Kısa tanım | Alanın iş amacını tek cümlede söyler |
| Neden önemli? | Zorunluluk veya iş kuralı nedenini açıklar |
| Örnek | Geçerli değer veya kullanım örneği verir |
| İlgili konular | Kullanıcıyı ayrıntılı yardım makalelerine yönlendirir |

Bu mekanizma, uzun tooltip yerine ekranı terk etmeden açıklama sunar. Panel mobil ekranda alt panel, masaüstünde sağ üst panel olarak görünür.

## İlk bağlanan alanlar

| Ekran | Alanlar |
| --- | --- |
| Cari Kart | Cari Tipi, Cari Kod, Genel Adres/Fatura Adresi, Vergi Statüsü, Değişiklik Nedeni |
| Firma Kontakları | Firma/cari bağlantısı |
| Yeni İleti | Firma, alıcılar, ek dosyaları |
| SMTP Admin | SMTP host ve yeni SMTP parolası |

## Teknik dosyalar

| Dosya | Görevi |
| --- | --- |
| `helpcenter/__init__.py` | Help Center Blueprint |
| `helpcenter/routes.py` | Login koruması, makale, arama ve alan yardım endpoint’leri |
| `helpcenter/content.py` | İlk yardım makaleleri ve field-help sözlüğü |
| `templates/helpcenter/index.html` | Arama/kategori ana sayfası |
| `templates/helpcenter/article.html` | Makale görünümü |
| `static/css/helpcenter.css` | Yardım merkezi ve bağlamsal panel stilleri |
| `static/js/helpcenter.js` | Alan yardım API çağrısı ve panel davranışı |
| `templates/layout.html` | Global topbar, panel ve script bağlantısı |
| `templates/adminpanel/layout_admin_pro.html` | Admin topbar ve panel bağlantısı |
| `tests/test_helpcenter.py` | Route, arama, rol görünürlüğü ve API testleri |

## İçerik genişletme standardı

Yeni bir alan yardımı eklerken `FIELD_HELP` içine `title`, `summary`, `why_required`, `related` ve `example` alanları eklenmelidir. Yeni bir makale eklerken `ARTICLES` listesine benzersiz `slug`, kategori, hedef kitle, özet, gövde, maddeler, ilişkili makaleler ve anahtar kelimeler eklenmelidir.

Help Center’a gerçek kullanıcı veya secret değeri yazılmamalıdır. SMTP, Fernet, parola, audit JSON veya dosya storage bilgileri yalnızca güvenli ve genel ilkeler seviyesinde açıklanmalıdır.

## Test sonucu ve bilinen sınır

Help Center testleri ve mevcut regresyon paketi birlikte **95/95 başarılıdır**. Python compileall kontrolü de tamamlanmıştır. Test ortamında MariaDB `127.0.0.1:3306` çalışmadığı için gerçek DB verisiyle cari ve Mail Desk ekranlarının görsel/işlevsel doğrulaması yapılamamıştır; route ve template smoke testleri DB fallback davranışıyla çalışmıştır.

İlk sürümde içerik kaynak kodla yönetilir. Sonraki profesyonel fazda makale geri bildirimi, sürümleme, kullanım analitiği, yardım makalesi editörü, field-help key’lerinin otomatik doğrulaması ve modül bazlı ilişki grafiği eklenmelidir.
