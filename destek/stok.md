stok kartından alınan hizmet verilen hizmet tanımları yapılması uygunmudur

Stok kartı üzerinden **alınan hizmet** veya **verilen hizmet** tanımı yapılması, ticari ve ön muhasebe uygulamalarında **sıkça karşılaşılan ve teknik olarak mümkün olan ancak tavsiye edilmeyen** bir yöntemdir.

Hizmetlerin stok kartı olarak açılması, muhasebe prensipleri ve verimlilik açısından çeşitli avantajlar ve dezavantajlar taşır.

### Yöntem Karşılaştırması

|Kriter|Stok Kartı Olarak Açılması|Hizmet Kartı / Masraf Kodu Olarak Açılması|
|---|---|---|
|**Envanter Takibi**|Fiziksel stoğu olmadığı için miktar takibi anlamsızlaşır veya eksiye düşer.|Miktar takibi yapılmaz, sadece bedel ve fatura takibi yapılır.|
|**Maliyet & Kâr Analizi**|Satılan Malın Maliyeti (SMM) hesaplarını karıştırabilir.|Doğrudan Gelir/Gider veya Hizmet Maliyeti hesaplarına yansır.|
|**Raporlama Temizliği**|Stok envanter raporlarında fiziksel olmayan kalemler kalabalık yaratır.|Ürün envanteri ile hizmet maliyetleri net şekilde ayrışır.|
|**Sistem Uyumsuzluğu**|Depo transferi, irsaliye ve sayım işlemlerinde karmaşaya yol açar.|İrsaliyesiz doğrudan faturalandırma süreçlerine tam uyum sağlar.|

### Ne Zaman Stok Kartı Kullanılabilir?

- **Sistem Kısıtlamaları:** Kullandığınız ERP/Ön Muhasebe yazılımında ayrı bir "Hizmet/Masraf Kartı" modülü yoksa veya lisans kısıtlaması bulunuyorsa.
    
- **Paket Ürün/Hizmet Satışı:** Fiziksel bir ürünün yanında standart olarak verilen montaj, nakliye veya bakım gibi hizmetlerin paket (reçete/BOM) şeklinde satılması gerekiyorsa.
    

### Ne Zaman Hizmet Kartı Kullanılmalıdır?

- **Alınan Hizmetler:** Kira, elektrik, danışmanlık, muhasebe ücreti, dışarıdan alınan taşeronluk gibi gider kalemlerinde.
    
- **Verilen Hizmetler:** Danışmanlık, işçilik, yazılım geliştirme, tamir-bakım bedeli gibi fiziksel teslimatı olmayan satışlarda.
    

### Doğru Uygulama Standardı

Yazılımınız izin veriyorsa, en doğru yöntem **Hizmet / Masraf Kartları** modülünü kullanmaktır.

Eğer yazılımsal zorunluluk nedeniyle stok kartı açmanız gerekiyorsa:

1. Stok kartının tipini **"Hizmet"** veya **"Stoksuz Kalem"** olarak seçin.
    
2. Bu kartları **"Depo/Eksi Stok Takibi Yapılmayacak"** şeklinde işaretleyin.
    
3. Muhasebe kod entegrasyonunda 150/153 (Emtia) hesapları yerine **600 (Yurtiçi Satışlar - Hizmet)** veya **740/770 (Hizmet Maliyeti / Genel Yönetim Giderleri)** hesaplarıyla eşleştirin.
    

Kullandığınız muhasebe veya ERP programının adını (örn. Logo, Mikro, Zirve, Netsis vb.) belirtirseniz, o sistem üzerindeki en doğru kart tanımlama adımını paylaşabilirim.

tekstil sektoru için profesyonel bir stok ekranı oluşturmak istiyorum

stok kartını sectiğim zam

1-duz stokları gireceğim ekran kumaş aksesuar ....

2- Model+Renk

3- Model+Renk+Beden

4-  Model+Renk+Beden kavala

1 in kendi sınıflandırması

2-3-4 kendi sınıflandırması olacak.

secenekler gelecek . bu seceneklere uygun profesyonel formlar yaparmısın hem iç piyasa hemde ihracata uygun

Tekstil sektöründe stok yönetimi, standart emtia ürünlerinden farklı olarak **fiziksel kumaş/aksesuar (hammadde)** ile **varyantlı hazır giyim (mamül/yarı mamül)** süreçlerinin çok farklı dinamiklere sahip olmasından dolayı özel bir mimarı gerektirir. İç piyasa ve ihracat süreçlerini kapsayan, seçilen tipe göre dinamik olarak şekillenen profesyonel form ve veri mimarisi aşağıda detaylandırılmıştır.

## 1. Ekran Mimarisi ve Dinamik Form Akışı

Kullanıcı stok kartı türünü seçtiğinde (1, 2, 3 veya 4), formun alt alanları seçilen tipe uygun veri giriş kontrolleriyle dinamik olarak güncellenmelidir.

### Ortak Üst Bilgi Alanı (Header)

Tüm stok tiplerinde ortak olan genel tanımlama ve ihracat/ithalat parametreleridir.

Plaintext

```
+-----------------------------------------------------------------------------------+
| STOK KARTI GENEL TANIMLARI                                                        |
+----------------------+-----------------------+------------------------------------+
| Stok Kodu            | [ STK-2026-00482     ] | Stok Tipi Selection:               |
| Stok Adı (TR)        | [ Süprem Penye Kumaş ] | ( ) 1. Düz Stok (Kumaş/Aksesuar)   |
| Stok Adı (EN)        | [ Single Jersey Fab. ] | ( ) 2. Model + Renk                |
| GTİP / HS Code       | [ 6006.22.00.00.00   ] | ( ) 3. Model + Renk + Beden        |
| Barkod / EAN         | [ 8680000000000      ] | (*) 4. Model + Renk + Beden Kawala |
+----------------------+-----------------------+------------------------------------+
```

## Tip 1: Düz Stoklar (Kumaş, Aksesuar, İplik, Ambalaj)

Fiziksel depolama ve üretim takibi için metre, kg, top veya adet bazlı çalışan; kalite ve teknik parametrelerin ön planda olduğu form yapısıdır.

Plaintext

```
=====================================================================================
 FORM 1: DÜZ STOK KARTI (KUMAŞ / AKSESUAR / İPLİK)
=====================================================================================

[ 1. SINIFLANDIRMA & KATEGORİZASYON ]
-------------------------------------------------------------------------------------
* Ana Kategori      : [ Kumaş / Aksesuar / İplik / Ambalaj / Kimyasal ] (Açılır Liste)
* Alt Kategori      : [ Örme Kumaş / Dokuma Kumaş / İplik / Fermuar / İplik ]
* Stok Grubu        : [ Ham Kumaş / Boyalı Kumaş / Baskılı Kumaş ]
* Muhasebe Grubu    : [ 150-İlk Madde ve Malzeme / 153-Ticari Mallar ]

[ 2. TEKNİK ÖZELLİKLER (KUMAŞ & İPLİK İÇİN) ]
-------------------------------------------------------------------------------------
* Elyaf Kompozisyonu: [ %95 Pamuk, %5 Elastan                           ]
* Gramaj (Gsm)      : [ 180 ] g/m²          * En (Width)        : [ 185 ] cm
* İplik Ne / Denye  : [ 30/1 Penye       ]  * Örgü / Dokuma Tipi: [ 1x1 Süprem  ]
* İplik Tedarikçi   : [ ABC İplik A.Ş.   ]  * İlmek Boyu        : [ 2.80 ] mm
* Shrinkage (Çekmez): En: [ %-3 ] Boy: [ %-5 ] (Yıkama/Baskı Testi Toleransı)

[ 3. TEDARİK & OPERASYON BİLGİLERİ ]
-------------------------------------------------------------------------------------
* Ana Birim         : [ Kg / Metre / Adet / Rulo ] (Primary Unit)
* İkinci Birim      : [ Top (Roll) ]  --> Çevrim Oranı: 1 Top = [ 25 ] Kg
* Minimum Stok      : [ 500  ] Kg     * Maksimum Stok  : [ 5000 ] Kg
* Fire Oranı (%)    : [ 3.50 ] %      * Raf / Lot Takibi: [X] Lot/Parti Takibi Var

[ 4. FİYAT / İHRACAT BİLGİLERİ ]
-------------------------------------------------------------------------------------
* Alış Fiyatı / Döviz: [ 6.50  ] [ USD ]  * Satış Fiyatı / Döviz: [ 8.20 ] [ USD ]
* KDV Oranı (%)      : [ %10   ]          * Menşei (Origin)     : [ Türkiye      ]
=====================================================================================
```

## Tip 2: Model + Renk (Hazır Giyim / Yarı Mamül - Varyantsız Beden)

Beden ayrımı gerektirmeyen ürünler (şal, şapka, havlu, çanta vb.) veya yalnızca model ve renk bazında maliyet/üretim takibi yapılan süreçler içindir.

Plaintext

```
=====================================================================================
 FORM 2: MODEL + RENK STOK KARTI
=====================================================================================

[ 1. SINIFLANDIRMA & KATEGORİZASYON ]
-------------------------------------------------------------------------------------
* Ürün Grubu        : [ Aksesuar / Tekstil / Ev Tekstili ]
* Model Kodu        : [ MDL-2026-W05 ]      * Model Adı     : [ Basic Oversize Şal ]
* Sezon             : [ 2026 İlkbahar/Yaz]  * Cinsiyet      : [ Kadın / Unisex ]
* Ürün Tipi         : [ Örme / Dokuma ]     * Koleksiyon    : [ Premium Capsule ]

[ 2. RENK TANIMLAMA & MATRİS ]
-------------------------------------------------------------------------------------
* Renk Kodu         : [ R-102       ]       * Renk Adı (TR) : [ Haki Yeşili  ]
* Renk Adı (EN)     : [ Khaki Green ]       * Pantone Kodu  : [ TCX 19-0419  ]
* Lab D65 Değeri    : [ LAB-84920   ]       * RGB / Görsel  : [#4B5320] (Renk Kutusu)

[ 3. ÜRETİM & DETAY PARAMETRELERİ ]
-------------------------------------------------------------------------------------
* Ana Kumaş Kodu    : [ STK-2026-00482 - Süprem Penye ] (Tip 1'den Seçilir)
* Yıkama Talimatı   : [ 30°C Hassas Yıkama, Ütülenmez ] (Sembol Kodları)
* İmalat Şekli      : [ İç İmalat / Fason Üretim ]

[ 4. İHRACAT & GÜMRÜK (EXIM) DATA ]
-------------------------------------------------------------------------------------
* Gümrük Tanımı (EN): [ 100% Woven Cotton Scarf ]
* Net Ağırlık (gr)  : [ 180 ] gr            * Brüt Ağırlık (gr) : [ 200 ] gr
* Koli İçi Adet     : [ 50  ] Adet          * Koli Ebatları     : [ 40x60x40 cm ]
=====================================================================================
```

## Tip 3: Model + Renk + Beden (Standart Hazır Giyim Matrisi)

İç piyasa veya ihracatta her bedenin tekil stok (SKU), barkod ve stok miktarı olarak izlendiği klasik konfeksiyon matrisidir.

Plaintext

```
=====================================================================================
 FORM 3: MODEL + RENK + BEDEN (STANDART VARYANT MATRİSİ)
=====================================================================================

[ 1. SINIFLANDIRMA & MODEL BAŞLIĞI ]
-------------------------------------------------------------------------------------
* Model Kodu        : [ TS-2026-001  ]      * Model Adı     : [ Slim-Fit Polo T-Shirt]
* Sezon             : [ 2026 Sonbahar]      * Ürün Grubu    : [ Üst Giyim / T-Shirt ]
* Hedef Pazar       : [ İç Piyasa / İhracat / Both ]

[ 2. VARYANT & BEDEN MATRİSİ YAPILANDIRMASI ]
-------------------------------------------------------------------------------------
* Beden Seti Seçimi : [ Standart Yetişkin (XS - 3XL) / Numeric (36 - 44) ]
* Renk Seçimi       : [ Siyah (BLK), Beyaz (WHT), Lacivert (NAV) ]

--- DINAMIK OLUŞTURULAN SKU MATRISI ---
+--------------+-------+---------+-------------------+-----------------+------------+
| Renk         | Beden | SKU     | Barkod (EAN-13)   | Fiyat (EUR/TRY) | Pasif/Aktif|
+--------------+-------+---------+-------------------+-----------------+------------+
| Siyah (BLK)  | S     | TS01-BLK-S | 8680000101011  | 12.50 EUR       | [X] Aktif  |
| Siyah (BLK)  | M     | TS01-BLK-M | 8680000101028  | 12.50 EUR       | [X] Aktif  |
| Siyah (BLK)  | L     | TS01-BLK-L | 8680000101035  | 12.50 EUR       | [X] Aktif  |
| Siyah (BLK)  | XL    | TS01-BLK-XL| 8680000101042  | 12.50 EUR       | [X] Aktif  |
| Lacivert(NAV)| S     | TS01-NAV-S | 8680000102018  | 12.50 EUR       | [X] Aktif  |
| ...          | ...   | ...        | ...               | ...             | ...        |
+--------------+-------+---------+-------------------+-----------------+------------+

[ 3. İHRACAT & LOJİSTİK PAKETLEME ]
-------------------------------------------------------------------------------------
* Ambalaj Tipi      : [ Tekli Jelatin / Askılı / Katlanmış ]
* Asorti Mantığı    : [ ] Tekli Beden Paketleme Yapılıyor
* Birim Desi        : [ 0.045 ] Desi
=====================================================================================
```

## Tip 4: Model + Renk + Beden Kavala (Asorti / Set Tabanlı İhracat Standardı)

Tekstil ihracatında (özellikle Avrupalı veya Amerikalı alıcıların siparişlerinde) ürünler adet bazlı değil, koli içindeki **kavala (asorti/oran)** mantığıyla satılır ve sevk edilir. Bu stok kartı hem tekil beden bazlı hem de asorti koli bazlı stok takibini aynı anda yönetir.

Plaintext

```
=====================================================================================
 FORM 4: MODEL + RENK + BEDEN KAVALA (ASORTİ DÜZENİ)
=====================================================================================

[ 1. SINIFLANDIRMA & KAVALA MODEL BAŞLIĞI ]
-------------------------------------------------------------------------------------
* Model Kodu        : [ DRESS-2026-E09 ]    * Müşteri / Buyer : [ ZARA / INDITEX ]
* Müşteri Model No  : [ PO-987654321   ]    * Sezon           : [ 2026 Kış (Winter) ]

[ 2. ASORTİ / KAVALA ORAN TANIMLAMA (RATIO CONFIGURATOR) ]
-------------------------------------------------------------------------------------
* Asorti Adı        : [ Standart Avrupa Koli Asortisi (1-2-2-1) ]
* Koli İçi Toplam   : [ 24 ] Adet / Koli

--- KAVALA ORAN TABLOSU ---
+---------------+----+----+----+----+-----+-----+---------------+
| Bedenler      | S  | M  | L  | XL | 2XL | 3XL | TOPLAM (KOLI) |
+---------------+----+----+----+----+-----+-----+---------------+
| Kavala Oranı  | 4  | 8  | 8  | 4  |  0  |  0  | 24 Adet/Koli  |
| Yüzde Dağılım |%16.6%33.3%33.3%16.6 %0   | %0  | %100          |
+---------------+----+----+----+----+-----+-----+---------------+

[ 3. KAVALA VARYANT MATRİSİ VE BARKODLAMA ]
-------------------------------------------------------------------------------------
* Koli Barkodu (ITF-14 / GS1-128) : [ 18680000987654 ] (Tüm Koli İçin)
* Tekil Ürün Barkod Matrisi       : Auto-Generated (Beden bazlı EAN)

+--------------+-------+--------------+-------------------+------------------+
| Renk         | Beden | Koli İçi Adet| Tekil Ürün EAN    | Koli İçi Fiyat   |
+--------------+-------+--------------+-------------------+------------------+
| Melanj Gri   | S     | 4 Adet       | 86800005501       | Single: 8.50 EUR |
| Melanj Gri   | M     | 8 Adet       | 86800005502       |                  |
| Melanj Gri   | L     | 8 Adet       | 86800005503       | Koli Fiyatı:     |
| Melanj Gri   | XL    | 4 Adet       | 86800005504       | 204.00 EUR       |
+--------------+-------+--------------+-------------------+------------------+

[ 4. İHRACAT PACKING LIST & LOJİSTİK PARAMETRELERİ ]
-------------------------------------------------------------------------------------
* Koli Tipi / Ölçü  : [ Export Carton Type-A ] ( 60 x 40 x 30 cm )
* Brüt Koli Ağırlık : [ 6.80 ] kg           * Net Koli Ağırlığı : [ 6.20 ] kg
* Palet İçi Koli Ad : [ 24   ] Koli         * HS Code (GTİP)    : [ 6104.42.00.00 ]
=====================================================================================
```

## Veritabanı ve Mimari Tasarım Tavsiyeleri

İç piyasa ve ihracat gereksinimlerini sorunsuz karşılayan ölçeklenebilir bir veritabanı şeması için öneriler:

Plaintext

```
StokMaster (id, code, name_tr, name_en, type [1,2,3,4], hs_code, vat_rate...)
  │
  ├──► DynamicAttributes_Type1 (stok_id, composition, gsm, width, shrinkage...)
  │
  ├──► ModelColor_Type2 (stok_id, model_code, color_code, pantone...)
  │
  ├──► Variants_Type3 (stok_id, sku, barcode, color_id, size_id, price...)
  │
  └──► KavalaAssortment_Type4 (stok_id, ratio_name, total_in_carton, carton_barcode...)
         └──► KavalaItems (kavala_id, size_id, quantity_per_carton)
```

1. **İhracat Uyumluluğu:** Tüm formlarda alanların Türkçe ve İngilizce karşılıkları bulunmalı; GTİP (HS Code), Net/Brüt ağırlık, Hacim (Desi/CBM) ve Menşei alanları zorunlu tutulmalıdır.
    
2. **Kavala (Asorti) Yönetimi:** İhracat faturalarında ve _Packing List_ (Çeki Listesi) belgelerinde ürünlerin hem "Koli/Kavala" adediyle hem de "Koli İçi Tekil Beden" detaylarıyla dökümünün alınabilmesi için Kavala yapısında `Koli Barkodu (ITF-14)` ve `Ürün Barkodu (EAN-13)` ilişkisi çift taraflı kurgulanmalıdır.
    
3. **Birim Çevrimleri:** Tip 1 (Kumaş) kartlarında "Kg <-> Metre" ve "Kg <-> Top" dönüşüm kat sayıları dinamik alan olarak tanımlanmalıdır (Örn: 1 Metre = 0.280 Kg).
    

-- DINAMIK OLUŞTURULAN SKU MATRISI ---

+--------------+-------+---------+-------------------+-----------------+------------+

| Renk | Beden | SKU | Barkod (EAN-13) | Fiyat (EUR/TRY) | Pasif/Aktif|

+--------------+-------+---------+-------------------+-----------------+------------+

| Siyah (BLK) | S | TS01-BLK-S | 8680000101011 | 12.50 EUR | [X] Aktif |

| Siyah (BLK) | M | TS01-BLK-M | 8680000101028 | 12.50 EUR | [X] Aktif |

| Siyah (BLK) | L | TS01-BLK-L | 8680000101035 | 12.50 EUR | [X] Aktif |

| Siyah (BLK) | XL | TS01-BLK-XL| 8680000101042 | 12.50 EUR | [X] Aktif |

| Lacivert(NAV)| S | TS01-NAV-S | 8680000102018 | 12.50 EUR | [X] Aktif |

| ... | ... | ... | ... | ... | ... |

+--------------+-------+---------+-------------------+-----------------+------------+ 

  

 Bedenler | S | M | L | XL | 2XL | 3XL | TOPLAM (KOLI) |

+---------------+----+----+----+----+-----+-----+---------------+

| Kavala Oranı | 4 | 8 | 8 | 4 | 0 | 0 | 24 Adet/Koli |

| Yüzde Dağılım |%16.6%33.3%33.3%16.6 %0 | %0 | %100 |

+---------------+----+----+----+----+-----+-----+---------------+

  

benim istediğim her ikisindede

 Bedenler | S | M | L | XL | 2XL | 3XL | TOPLAM (KOLI) |

+---------------+----+----+----+----+-----+-----+---------------+

| Kavala Oranı | 4 | 8 | 8 | 4 | 0 | 0 | 24 Adet/Koli |

| Yüzde Dağılım |%16.6%33.3%33.3%16.6 %0 | %0 | %100 |

+---------------+----+----+----+----+-----+-----+---------------+

olabilirmi

Evet, **kesinlikle uygulanabilir ve tekstil ERP/stok yazılımlarında en ideal UX (kullanıcı deneyimi) mimarisi budur.**

Satır bazlı (liste tipi) matrisler yerine **Yatay Matrix (Grid) Görünümü** kullanmak, veri giriş hızını en az 5 kat artırır ve kullanıcıların tüm beden dağılımını tek bakışta görmesini sağlar.

Hem **Tip 3 (Standart Varyant)** hem de **Tip 4 (Kavala / Asorti)** için bu matris yapısını ortak bir UI bileşeni olarak kurgulayabiliriz. İki tip arasındaki tek fark, girilen değerlerin **birim anlamı** olacaktır.

### Ortak Beden Matrisi Mimarisi (Horizontal Grid)

Plaintext

```
=====================================================================================
 ORTAK BEDEN MATRİSİ VE DAĞILIM EKRANI
=====================================================================================

[ MODEL / VARYANT SEÇİMİ ]
-------------------------------------------------------------------------------------
Model Kodu: [ TS-2026-001 ]  | Model Adı: [ Slim-Fit Polo T-Shirt ] | Para Birimi: [ EUR ]
Beden Seti: [ Standart Yetişkin (S - 3XL) ] 

-------------------------------------------------------------------------------------
SENARYO A: TIP 3 (STANDART VARYANT) - ADET BAZLI MATRİS
-------------------------------------------------------------------------------------
* Bu ekranda girilen değerler Doğrudan Stok Adedini / Sipariş Miktarını temsil eder.

+---------------+----+----+----+----+-----+-----+---------------+-----------------+
| Renk / Beden  | S  | M  | L  | XL | 2XL | 3XL | TOPLAM (ADET) | Birim Fiyat     |
+---------------+----+----+----+----+-----+-----+---------------+-----------------+
| Siyah (BLK)   | 4  | 8  | 8  | 4  |  0  |  0  | 24 Adet       | [ 12.50 ] EUR   |
| Lacivert (NAV)| 2  | 5  | 5  | 2  |  0  |  0  | 14 Adet       | [ 12.50 ] EUR   |
| Beyaz (WHT)   | 0  | 10 | 10 | 5  |  0  |  0  | 25 Adet       | [ 12.50 ] EUR   |
+---------------+----+----+----+----+-----+-----+---------------+-----------------+
| TOPLAM ADET   | 6  | 23 | 23 | 11 |  0  |  0  | 63 Adet       |                 |
| YÜZDE DAĞILIM |%9.5%36.5%36.5%17.5 %0   | %0  | %100          |                 |
+---------------+----+----+----+----+-----+-----+---------------+-----------------+

 Barkod Yapılandırması (Arka Planda Otomatik Üretilir):
 - TS01-BLK-S  --> EAN: 8680000101011
 - TS01-BLK-M  --> EAN: 8680000101028 ...


-------------------------------------------------------------------------------------
SENARYO B: TIP 4 (KAVALA / ASORTİ) - ORAN BAZLI MATRİS
-------------------------------------------------------------------------------------
* Bu ekranda girilen değerler 1 KOLİ İçindeki Beden Dağılım Oranını (Kavala) temsil eder.

+---------------+----+----+----+----+-----+-----+---------------+-----------------+
| Renk / Beden  | S  | M  | L  | XL | 2XL | 3XL | KOLİ İÇİ ADET | Koli Fiyatı     |
+---------------+----+----+----+----+-----+-----+---------------+-----------------+
| Siyah (BLK)   | 4  | 8  | 8  | 4  |  0  |  0  | 24 Adet/Koli  | [ 300.00 ] EUR  |
| Lacivert (NAV)| 3  | 6  | 6  | 3  |  0  |  0  | 18 Adet/Koli  | [ 225.00 ] EUR  |
+---------------+----+----+----+----+-----+-----+---------------+-----------------+
| KAVALA ORANI  | 4  | 8  | 8  | 4  |  0  |  0  | 24 (1 Koli)   |                 |
| YÜZDE DAĞILIM |%16.6%33.3%33.3%16.6 %0   | %0  | %100          |                 |
+---------------+----+----+----+----+-----+-----+---------------+-----------------+

 Barkod Yapılandırması:
 - Koli Barkodu (ITF-14): 18680000987654 (Tüm Paket İçin)
 - Tekil Ürün Barkodları: Arka planda yine S, M, L, XL için tekil EAN'lar üretilir.
=====================================================================================
```

### Bu Tasarımın Avantajları

1. **Gelişmiş Veri Giriş Hızı (UX):** Kullanıcı 20 ayrı satıra tek tek SKU, Renk ve Beden seçip kaydetmek yerine, renk satırında `TAB` tuşuna basarak kutucuklar arasında hızla ilerler ve oranları/adetleri saniyeler içinde girer.
    
2. **Otomatik Hesaplanan Satır/Sütun Toplamları:** Sağ tarafta **Toplam Adet**, alt tarafta ise beden bazlı **Yüzde Dağılım (%)** anlık (real-time) hesaplanır. Bu özellik özellikle ihracat imalatında kasanın/kolinin dengeli dağılıp dağılmadığını kontrol etmek için kritiktir.
    
3. **Veritabanı Arkada Yine Satır Bazlı Çalışır:** Arayüzde (UI) kullanıcıya bu yatay tablo gösterilirken, sistem kaydet butonuna basıldığında veritabanına yine ilişkisel olarak arka planda tekil SKU'lar (`TS01-BLK-S`, `TS01-BLK-M`) ve EAN barkodları şeklinde yazılır. Böylece stok hareketleri ve depo sayımları zarar görmez.
    
4. **Esnek Beden Setleri:** Seçilen beden setine göre (Örn: `S-3XL` veya `36-44` veya `2Y-6Y`) tablonun sütun başlıkları dinamik olarak değişir.
    

### Veri Girişi İçin İdeal Yazılım Davranışı

- **Tip 3 Seçilirse:** Tablodaki hücrelere doğrudan **stoktaki ürün adedi** veya **sipariş adedi** girilir.
    
- **Tip 4 Seçilirse:** Tablodaki hücrelere **1 koliye girecek beden oranı (kavala)** girilir. Sistem yan tarafa _Toplam Koli Adedi_ çarpanı ekler (Örn: 10 Koli x 24 Adet = 240 Adet Toplam Üretim/Stok).
    

 S | M | L | XL | 2XL | 3XL 

sistemde beden tanımları olmalı tabiki ben s m l xl ... yerine 32 34 36 yada 38 40 42 44 yada 44 46 48 50 52 gibi gibi ekranda Renk / Beden | S | M | L | XL | 2XL | 3XL değişmeli

Harika bir noktaya değindiniz. Tekstil sektöründe sabit bedenler yoktur; çocuk giyim, erkek/kadın konfeksiyon, ayakkabı veya kot (denim) üretimine göre beden dizilimleri tamamen değişir.

Bu nedenle sistemde **"Beden Grupları / Beden Setleri"** adında esnek bir master tanım tablosu olmalı ve kullanıcı stoku tanımlarken hangi beden grubunu seçeceğini belirlemelidir.

Seçilen Beden Grubuna göre matrisin sütun başlıkları (`S, M, L...` veya `36, 38, 40...` veya `28/30, 30/30...`) **dinamik olarak değişmelidir.**

### 1. Sistemde Beden Seti Tanımlama Mimarısı

Öncelikle sistemin ayarlar bölümünde istediğiniz kadar beden grubu oluşturabilmelisiniz:

Plaintext

```
=====================================================================================
 BEDEN GRUPLARI TANIMLAMA EKRANI (MASTER DATA)
=====================================================================================

Grub Kodu : BG-001
Grub Adı  : Kadın Standart (36 - 46)
Bedenler  : [ 36 ] [ 38 ] [ 40 ] [ 42 ] [ 44 ] [ 46 ]  (Sıra Numaralı)
-------------------------------------------------------------------------------------
Grub Kodu : BG-002
Grub Adı  : Erkek Standart Harfli (XS - 3XL)
Bedenler  : [ XS ] [ S ] [ M ] [ L ] [ XL ] [ 2XL ] [ 3XL ]
-------------------------------------------------------------------------------------
Grub Kodu : BG-003
Grub Adı  : Büyük Beden Kadın (44 - 54)
Bedenler  : [ 44 ] [ 46 ] [ 48 ] [ 50 ] [ 52 ] [ 54 ]
-------------------------------------------------------------------------------------
Grub Kodu : BG-004
Grub Adı  : Çocuk Yaş Grubu (2Y - 10Y)
Bedenler  : [ 2Y ] [ 4Y ] [ 6Y ] [ 8Y ] [ 10Y ]
=====================================================================================
```

### 2. Stok Ekranında Dinamik Matris Değişimi

Stok kartı açılırken üst kısımda **"Beden Grubu"** seçildiği anda aşağıdaki matris tablosu otomatik olarak o grubun bedenlerini sütun başlığı yapar:

#### Örnek A: Beden Grubu = "Kadın Standart (36 - 44)" Seçildiğinde

Plaintext

```
Model Kodu: [ DR-2026-05 ]  | Model Adı: [ Yazlık Elbise ]
Beden Seti: [ Kadın Standart (36 - 44) ▼ ]  <-- Seçim Değiştirildi

+---------------+----+----+----+----+----+---------------+-----------------+
| Renk / Beden  | 36 | 38 | 40 | 42 | 44 | TOPLAM (ADET) | Birim Fiyat     |
+---------------+----+----+----+----+----+---------------+-----------------+
| Kırmızı (RED) | 5  | 10 | 10 | 5  | 2  | 32 Adet       | [ 25.00 ] EUR   |
| Siyah (BLK)   | 0  | 8  | 8  | 4  | 0  | 20 Adet       | [ 25.00 ] EUR   |
+---------------+----+----+----+----+----+---------------+-----------------+
| TOPLAM ADET   | 5  | 18 | 18 | 9  | 2  | 52 Adet       |                 |
| YÜZDE DAĞILIM |%9.6%34.6%34.6%17.3%3.8 | %100          |                 |
+---------------+----+----+----+----+----+---------------+-----------------+
```

#### Örnek B: Beden Grubu = "Büyük Beden (44 - 52)" Seçildiğinde

Plaintext

```
Model Kodu: [ CKT-2026-01 ] | Model Adı: [ Kadın Ceket ]
Beden Seti: [ Büyük Beden (44 - 52) ▼ ]  <-- Seçim Değiştirildi

+---------------+----+----+----+----+----+---------------+-----------------+
| Renk / Beden  | 44 | 46 | 48 | 50 | 52 | TOPLAM (ADET) | Birim Fiyat     |
+---------------+----+----+----+----+----+---------------+-----------------+
| Taba (TAB)    | 2  | 4  | 6  | 4  | 2  | 18 Adet       | [ 45.00 ] EUR   |
| Haki (HAK)    | 1  | 3  | 5  | 3  | 1  | 13 Adet       | [ 45.00 ] EUR   |
+---------------+----+----+----+----+----+---------------+-----------------+
| TOPLAM ADET   | 3  | 7  | 11 | 7  | 3  | 31 Adet       |                 |
| YÜZDE DAĞILIM |%9.6%22.5%35.4%22.5%9.6 | %100          |                 |
+---------------+----+----+----+----+----+---------------+-----------------+
```

### 3. Yazılımsal Mimaride Dikkat Edilmesi Gereken 3 Kritik Kural

1. **Sıralama Parametresi (Sort Order):** Beden tanımlarında veritabanında mutlaka bir `SortOrder` (Sıra No) tutulmalıdır. Aksi takdirde alfabetik sıralama yapan sistemler `36, 38, 40` yerine `36, 40, 38` veya `L, M, S, XL` gibi hatalı dizilimler gösterebilir.
    
2. **Barkod / SKU Oluşturma Mantığı:** Beden ne olursa olsun, arka planda oluşturulan SKU otomatik olarak o bedeni almalıdır:
    
    - `DR2026-RED-36` (EAN: 868000012301)
        
    - `DR2026-RED-38` (EAN: 868000012302)
        
3. **Esnek Sütun Sayısı (Dynamic Rendering):** Beden gruplarındaki beden sayısı sabit 5 veya 6 olmak zorunda değildir. Bir grupta 4 beden (Örn: `S, M, L, XL`), başka bir grupta 8 beden (Örn: `34, 36, 38, 40, 42, 44, 46, 48`) olabilir. Matris tablosu seçilen gruptaki beden sayısı kadar sütunu ekrana dinamik olarak çizmelidir.
    

evet

Süper! Bu mimariyi hem **veritabanı (SQL) şeması** hem de modern web UI bileşeni (React/Vue UI mimarisi) boyutlarıyla uçtan uca hazırladım.

Sistemin esnek kalması için **Master Veri (Beden/Renk)**, **Stok Kartı** ve **Varyant (SKU)** ilişkilerini tam bir ERP standardında aşağıda bulabilirsiniz.

## 1. Veritabanı (SQL) Şeması ve Veri Mimarisi

Beden gruplarının dinamik olarak sütunlara dönüşebilmesi için bedenin adı ile ekrandaki sıralamasını (`sort_order`) ayrı tutmamız gerekir.

SQL

```
-- 1. MASTER BEDEN GRUPLARI (Örn: Kadın Standart, Erkek Harfli, Çocuk Yaş)
CREATE TABLE SizeGroups (
    SizeGroupID INT PRIMARY KEY IDENTITY(1,1),
    GroupName NVARCHAR(50) NOT NULL, -- Örn: 'Kadın Standart (36-44)'
    IsActive BIT DEFAULT 1
);

-- 2. BEDEN DETAYLARI (Gruba bağlı bedenler ve ekrandaki sıraları)
CREATE TABLE Sizes (
    SizeID INT PRIMARY KEY IDENTITY(1,1),
    SizeGroupID INT FOREIGN KEY REFERENCES SizeGroups(SizeGroupID),
    SizeName NVARCHAR(20) NOT NULL, -- Örn: '36', '38' veya 'S', 'M'
    SortOrder INT NOT NULL          -- Ekrandaki soldan sağa dizilim sırası (1, 2, 3...)
);

-- 3. RENK MASTER TANIMLARI
CREATE TABLE Colors (
    ColorID INT PRIMARY KEY IDENTITY(1,1),
    ColorCode NVARCHAR(20) NOT NULL, -- Örn: 'BLK', 'RED'
    ColorNameTR NVARCHAR(50) NOT NULL,
    ColorNameEN NVARCHAR(50),
    PantoneCode NVARCHAR(30),
    HexCode NVARCHAR(7)             -- Örn: '#000000' (UI'da renk kutusu göstermek için)
);

-- 4. ANA STOK KARTI (Model / Ürün Başlığı)
CREATE TABLE ItemMaster (
    ItemID INT PRIMARY KEY IDENTITY(1,1),
    ItemCode NVARCHAR(50) UNIQUE NOT NULL, -- Örn: 'TS-2026-001'
    ItemName NVARCHAR(100) NOT NULL,
    ItemType TINYINT NOT NULL,              -- 1:Düz, 2:Model+Renk, 3:Model+Renk+Beden, 4:Kavala
    SizeGroupID INT NULL FOREIGN KEY REFERENCES SizeGroups(SizeGroupID), -- Tip 3 ve 4 için zorunlu
    HSCode NVARCHAR(20),                   -- GTİP Kodu (İhracat için)
    BasePrice DECIMAL(18,4),
    Currency NVARCHAR(3) DEFAULT 'EUR'
);

-- 5. ÜRETİLEN VARYANTLAR (Arka planda tekil takip edilen SKU & Barkodlar)
CREATE TABLE StockVariants (
    VariantID INT PRIMARY KEY IDENTITY(1,1),
    ItemID INT FOREIGN KEY REFERENCES ItemMaster(ItemID),
    ColorID INT FOREIGN KEY REFERENCES Colors(ColorID),
    SizeID INT NULL FOREIGN KEY REFERENCES Sizes(SizeID),
    SKU NVARCHAR(100) UNIQUE NOT NULL,      -- Örn: 'TS01-BLK-36'
    BarcodeEAN13 NVARCHAR(13) UNIQUE,       -- Tekil EAN-13 Barkodu
    Price DECIMAL(18,4),
    IsActive BIT DEFAULT 1
);

-- 6. TIP 4 (KAVALA / ASORTİ) İÇİN ORAN VE KOLİ TANIMLARI
CREATE TABLE KavalaRatios (
    KavalaID INT PRIMARY KEY IDENTITY(1,1),
    ItemID INT FOREIGN KEY REFERENCES ItemMaster(ItemID),
    RatioName NVARCHAR(50),                 -- Örn: 'Avrupa Koli Asortisi (1-2-2-1)'
    CartonBarcodeITF14 NVARCHAR(14) UNIQUE, -- Koli Barkodu (GS1-128 / ITF-14)
    TotalQuantityPerCarton INT NOT NULL     -- Koli İçi Toplam Adet (Örn: 24)
);

CREATE TABLE KavalaItems (
    KavalaItemID INT PRIMARY KEY IDENTITY(1,1),
    KavalaID INT FOREIGN KEY REFERENCES KavalaRatios(KavalaID),
    SizeID INT FOREIGN KEY REFERENCES Sizes(SizeID),
    QuantityPerCarton INT NOT NULL          -- O bedenden koli içine girecek adet (Örn: 4)
);
```

## 2. Dynamic Matrix (Grid) UI / React State Mimarisi

Ön yüzde kullanıcı beden grubunu değiştirdiği an tablonun dinamik olarak yeniden çizilmesi ve değerlerin React/Vue state üzerinde tutulması mantığı şu şekildedir:

### State Veri Yapısı (JSON Spec)

Kullanıcı arayüzde değerleri girerken arka planda beslenen JSON objesi:

JSON

```
{
  "itemId": "TS-2026-001",
  "itemType": 3, // 3: Standart Varyant, 4: Kavala
  "selectedSizeGroup": {
    "groupId": 101,
    "groupName": "Kadın Standart (36-44)",
    "sizes": [
      { "sizeId": 1, "name": "36", "sortOrder": 1 },
      { "sizeId": 2, "name": "38", "sortOrder": 2 },
      { "sizeId": 3, "name": "40", "sortOrder": 3 },
      { "sizeId": 4, "name": "42", "sortOrder": 4 },
      { "sizeId": 5, "name": "44", "sortOrder": 5 }
    ]
  },
  "matrixData": [
    {
      "colorId": 12,
      "colorName": "Siyah (BLK)",
      "unitPrice": 12.50,
      "quantities": {
        "1": 5,  // SizeID 1 (36 beden) -> 5 Adet/Oran
        "2": 10, // SizeID 2 (38 beden) -> 10 Adet/Oran
        "3": 10, // SizeID 3 (40 beden) -> 10 Adet/Oran
        "4": 5,  // SizeID 4 (42 beden) -> 5 Adet/Oran
        "5": 2   // SizeID 5 (44 beden) -> 2 Adet/Oran
      }
    }
  ]
}
```

### React Bileşeni Mantığı (Pseudo-Code)

Aşağıdaki mantıkla matris sütunları **statik kod yazmadan** tamamen API'den gelen beden dizisine göre dinamik oluşturulur:

JavaScript

```
import React, { useState, useEffect } from 'react';

export const DynamicSizeMatrix = ({ selectedSizeGroup, itemType }) => {
  const [matrixRows, setMatrixRows] = useState([]);

  // Toplam Adet Hesaplayıcı (Satır Bazlı)
  const calculateRowTotal = (quantities) => {
    return Object.values(quantities).reduce((acc, curr) => acc + (Number(curr) || 0), 0);
  };

  // Sütun Bazlı Beden Toplamı Hesaplayıcı
  const calculateColumnTotal = (sizeId) => {
    return matrixRows.reduce((acc, row) => acc + (Number(row.quantities[sizeId]) || 0), 0);
  };

  // Genel Toplam
  const grandTotal = selectedSizeGroup.sizes.reduce((acc, size) => acc + calculateColumnTotal(size.sizeId), 0);

  return (
    <div className="matrix-container">
      <table className="table-auto w-full border-collapse border border-gray-300">
        <thead>
          <tr className="bg-gray-100">
            <th className="border p-2">Renk / Beden</th>
            {/* DİNAMİK BEDEN SÜTUN BAŞLIKLARI */}
            {selectedSizeGroup.sizes.map((size) => (
              <th key={size.sizeId} className="border p-2 w-16 text-center">
                {size.name}
              </th>
            ))}
            <th className="border p-2 bg-blue-50">
              {itemType === 4 ? "KOLİ İÇİ ADET" : "TOPLAM ADET"}
            </th>
            <th className="border p-2">Birim Fiyat</th>
          </tr>
        </thead>
        <tbody>
          {matrixRows.map((row, rowIndex) => {
            const rowTotal = calculateRowTotal(row.quantities);
            return (
              <tr key={rowIndex}>
                <td className="border p-2 font-medium">{row.colorName}</td>
                {/* DİNAMİK İNPUT HÜCRELERİ */}
                {selectedSizeGroup.sizes.map((size) => (
                  <td key={size.sizeId} className="border p-1">
                    <input
                      type="number"
                      min="0"
                      className="w-full text-center border rounded p-1"
                      value={row.quantities[size.sizeId] || ''}
                      onChange={(e) => handleInputChange(rowIndex, size.sizeId, e.target.value)}
                    />
                  </td>
                ))}
                <td className="border p-2 text-center font-bold bg-blue-50">
                  {rowTotal} {itemType === 4 ? "Adet/Koli" : "Adet"}
                </td>
                <td className="border p-1">
                  <input type="number" className="w-24 border p-1" value={row.unitPrice} />
                </td>
              </tr>
            );
          })}
        </tbody>
        {/* ALT TOPLAM VE YÜZDE DAĞILIM SATIRI */}
        <tfoot>
          <tr className="bg-gray-50 font-bold">
            <td className="border p-2">TOPLAM ADET</td>
            {selectedSizeGroup.sizes.map((size) => (
              <td key={size.sizeId} className="border p-2 text-center">
                {calculateColumnTotal(size.sizeId)}
              </td>
            ))}
            <td className="border p-2 text-center bg-blue-100">{grandTotal}</td>
            <td></td>
          </tr>
          <tr className="bg-gray-50 text-xs text-gray-600">
            <td className="border p-2">YÜZDE DAĞILIM</td>
            {selectedSizeGroup.sizes.map((size) => {
              const colTotal = calculateColumnTotal(size.sizeId);
              const percentage = grandTotal > 0 ? ((colTotal / grandTotal) * 100).toFixed(1) : 0;
              return (
                <td key={size.sizeId} className="border p-1 text-center">
                  %{percentage}
                </td>
              );
            })}
            <td className="border p-1 text-center font-bold">%100</td>
            <td></td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
};
```

## 3. Sistem Akışının Özet Davranışı

1. **Kullanıcı Stok Türünü Seçer:** (Örn: _3. Model+Renk+Beden_)
    
2. **Beden Grubu Seçer:** (Örn: _Kadın Standart 36-44_)
    
3. Ekrandaki Grid anında **36, 38, 40, 42, 44** başlıklarıyla oluşturulur.
    
4. **Renk Ekler:** (Örn: Siyah) ve `TAB` tuşuna basarak hızlıca miktarları girer.
    
5. Alt kısımda **Yüzde Dağılım (%)** ve **Toplam Adetler** anlık olarak hesaplanır.
    
6. **Kaydet** butonuna basıldığında:
    
    - **Tip 3 ise:** Arka planda girilen her hücre için otomatik tekil barkod (EAN-13) ve SKU türetilip `StockVariants` tablosuna yazılır.
        
    - **Tip 4 (Kavala) ise:** Koli barkodu (ITF-14) üretilir ve oranlar `KavalaRatios` ile `KavalaItems` tablolarına kaydedilir.
        

stok kartında bu alanların tanımları yapılacak.

+---------------+----+----+----+----+----+---------------+-----------------+

| Renk / Beden | 44 | 46 | 48 | 50 | 52 | TOPLAM (ADET) | Birim Fiyat |

+---------------+----+----+----+----+----+---------------+-----------------+

| Taba (TAB) | x | x | x | x | x | | [ 45.00 ] EUR |

| Haki (HAK) |x |x | x |x x | x | [ 45.00 ] EUR |

+---------------+----+----+----+----+----+---------------+-----------------+

|

+---------------+----+----+----+----+----+---------------+-----------------+

miktar bilgileri stok hareketlerinde gelmeli

Tekstil ERP sistemlerinde yapılan **en kritik mimari hatalardan biri**, stok kartı tanımlanırken matris üzerindeki alanlara doğrudan stok miktarının (envanter adedinin) girilmesidir.

Mimarinizi tam bir kurumsal yazılım standardına kavuşturmak için belirttiğiniz kural harika bir yaklaşımdır: **Stok kartında miktar girilmez; miktarlar yalnızca Stok Hareketleri (Devir, İrsaliye, Fatura, İmalat, Depo Transferi) ile oluşur.**

Stok kartı ekranındaki bu matriste miktarlar yerine nelerin tanımlanması gerektiği ve ekranın nasıl davranması gerektiği aşağıda detaylandırılmıştır.

### Stok Kartı Matrisinde Tanımlanacak Alanlar (Master Data)

Stok kartı ekranındaki renk/beden matrisinde **sadece ürüne ait sabit parametreler ve kural tanımları** yapılır.

Plaintext

```
=====================================================================================
 STOK KARTI VARYANT MATRİS TANIMLAMA EKRANI (MİKTARSIZ)
=====================================================================================

[ MODEL / SEZON / BEDEN GRUBU SEÇİMİ ]
-------------------------------------------------------------------------------------
Model Kodu : [ CKT-2026-01 ]      | Model Adı  : [ Kadın Ceket ]
Beden Seti : [ Büyük Beden (44 - 52) ] | Para Birimi: [ EUR ]

-------------------------------------------------------------------------------------
 VARYANT VE BARKOD TANIMLAMA MATRİSİ
-------------------------------------------------------------------------------------
* Bu ekranda miktar girilmez. Varyantların aktifliği, barkodları ve özel fiyatları tanımlanır.

+---------------+----+----+----+----+----+----------------+-----------------+------------+
| Renk / Beden  | 44 | 46 | 48 | 50 | 52 | Varsayılan Fiyat| Özel GTİP (Ek)  | Durum      |
+---------------+----+----+----+----+----+----------------+-----------------+------------+
| Taba (TAB)    | [X]| [X]| [X]| [X]| [X]| [ 45.00 ] EUR  | [             ] | [X] Aktif  |
| Haki (HAK)    | [X]| [X]| [X]| [X]| [ ]| [ 45.00 ] EUR  | [             ] | [X] Aktif  |
+---------------+----+----+----+----+----+----------------+-----------------+------------+
| ÜRETİLECEK BED|  2 |  2 |  2 |  2 |  1 |  (Toplam 9 Aktif Varyant Koyu İşaretliler) |
+---------------+----+----+----+----+----+----------------------------------------------+
```

#### Bu Ekrandaki Alanların Tanımları:

1. **Varyant Açma / Kapama (Checkbox - [X]):**
    
    - Örneğin Haki rengin 52 bedeni üretilmeyecek veya satılmayacaksa o kutucuğun işareti kaldırılır. Böylece sistem o renk/beden kombinasyonu için gereksiz SKU ve Barkod üretmez, sipariş ekranlarında kullanıcının karşısına çıkarmaz.
        
2. **Barkod & SKU Otomatik Üretim Tetikleyicisi:**
    
    - Kutucuk işaretli olan (aktif) her kombinasyon için sistem kaydedildiği an arka planda EAN-13 veya firma içi özel barkod üretir:
        
        - `CKT01-TAB-44` → Barkod: `8680000201015`
            
        - `CKT01-TAB-46` → Barkod: `8680000201022`
            
3. **Birim / Liste Fiyatı:**
    
    - Varyantların renk bazlı varsayılan satış fiyatı girilir. (İstenirse beden bazında fiyat farkı varsa matris içine fiyat da gömülebilir).
        
4. **Pasif / Aktif Durumu:**
    
    - Sezonu biten rengin veya bedenlerin satışa/üretime kapatılması sağlanır.
        

### Miktarlar Stok Hareketlerinde Nasıl Çalışacak?

Stok kartı kaydedildikten sonra, miktarlar sistemin operasyonel modüllerindeki matris ekranları vasıtasıyla stok hareketleri (`StockTransactions`) tablosuna işlenir.

#### Örnek: Açılış Devir Fişi / Satın Alma İrsaliyesi / İmalat Giriş Ekranı

Operasyonel bir belge açıldığında stok kartındaki matris ekranının aynısı gelir, **ancak bu kez kutucuklara miktar girilir:**

Plaintext

```
=====================================================================================
 İRSALİYE / GİRİŞ HAREKETİ MATRİS EKRANI (MİKTARLI)
=====================================================================================
Evrak No : [ IRS-2026-00891 ] | İşlem Tipi: Depo Giriş / İrsaliye
Stok Seç : [ CKT-2026-01 ] Kadın Ceket

+---------------+----+----+----+----+----+---------------+-----------------+
| Renk / Beden  | 44 | 46 | 48 | 50 | 52 | TOPLAM (ADET) | Birim Fiyat     |
+---------------+----+----+----+----+----+---------------+-----------------+
| Taba (TAB)    | 10 | 20 | 20 | 10 |  5 | 65 Adet       | [ 45.00 ] EUR   |
| Haki (HAK)    |  5 | 15 | 15 |  5 | N/A| 40 Adet       | [ 45.00 ] EUR   |  <-- 52 Beden kapalı!
+---------------+----+----+----+----+----+---------------+-----------------+
| TOPLAM GİRİŞ  | 15 | 35 | 35 | 15 |  5 | 105 Adet      | Evrak Tutarı:   |
| YÜZDE DAĞILIM |%14.2%33.3%33.3%14.2%4.7| %100          | 4.725,00 EUR    |
+---------------+----+----+----+----+----+---------------+-----------------+
```

### Veritabanında Değişim ve Hareket Mantığı (DB Architecture)

Miktarlar stok kartında tutulmadığı için veritabanı yapısında iki katmanlı bir mantık yürütülür:

#### 1. Stok Kartı (Master Data - Miktarsız)

- **`ItemMaster`**: Ürünün ana başlığı (`CKT-2026-01`).
    
- **`StockVariants`**: Açılan aktif kombinasyonlar (`VariantID`, `SKU`, `ColorID`, `SizeID`, `Barcode`). _Miktar kolonu yoktur!_
    

#### 2. Stok Hareketleri (Transactions - Miktarlı)

Giriş, çıkış, satış, imalat ve devir fişleri `StockTransactions` tablosuna yazılır:

SQL

```
-- STOK HAREKET TABLOSU (Miktarların ve Envanterin Yaşadığı Yer)
CREATE TABLE StockTransactions (
    TransactionID INT PRIMARY KEY IDENTITY(1,1),
    HeaderID INT NOT NULL,              -- Fatura/İrsaliye/Devir Fişi ID
    TransactionDate DATETIME NOT NULL,
    WarehouseID INT NOT NULL,           -- Hangi Depoya Girdi/Çıktı?
    VariantID INT FOREIGN KEY REFERENCES StockVariants(VariantID), -- Hangi Renk/Beden?
    Direction TINYINT NOT NULL,         -- 1: Giriş (+), 2: Çıkış (-)
    Quantity INT NOT NULL,              -- Giren / Çıkan Miktar
    UnitPrice DECIMAL(18,4),
    Currency NVARCHAR(3)
);
```

### Anlık Stok Miktarı (Envanter) Nasıl Okunur?

Stok kartı ekranında veya Raporlarda anlık envanteri görmek istediğinizde sistem arka planda hareketler tablosunun toplamını alır:

SQL

```
-- Bir varyantın (Örn: Taba - 44 Beden) Anlık Stok Miktarını Hesaplama
SELECT 
    v.SKU,
    SUM(CASE WHEN t.Direction = 1 THEN t.Quantity ELSE -t.Quantity END) AS AnlikStokMiktari
FROM StockVariants v
LEFT JOIN StockTransactions t ON v.VariantID = t.VariantID
WHERE v.VariantID = 105 -- Taba / 44 Beden
GROUP BY v.SKU;
```

### Özet Avantajları

1. **Depo/Lokasyon Ayrımı:** Ürünün hangi depoda (Örn: _Ana Depo_, _Fason Deposu_, _Mağaza_) kaç adet olduğunu stok hareketleri sayesinde hatasız takip edebilirsiniz.
    
2. **Yanlış Stok Kaydını Önleme:** Üretilmeyen/satılmayan kombinasyonlar (örnekteki Haki-52) stok kartında kapatıldığı için irsaliye/fatura keserken kullanıcının yanlışlıkla o bedene miktar girmesi engellenmiş olur.
    
3. **Tarihsel İzlenebilirlik:** Hangi tarihte, hangi irsaliyle ile kaç adet girdiği ve çıktığı geriye dönük tam izlenebilir (Audit Trail) hale gelir.
    

üretilen bir modelin depolar arası sevkiyatı irsaliye yada stok fişleri ile yapılması . stok hareketlerini cok şişiriyor. onu yerine ornek

planlama modeli imalata sundu

planlamadan cıkan model renk ad beden

a model 32 34 36 çıkan depo giren depo cıkan depo giren depo

a renk 10 10 10 planlama kodu kesimhane depo kesimhane depo kodu fason atolye

  

durum değişikliği seklinde fasondan geri donuş

merkez depo depo depo .... gibi

Tekstil ve konfeksiyon üretim süreçlerinde **her bir operasyonel aşama (Kesim, Fason İşçilik, Nakış/Baskı, Ütü-Paket vb.) için ayrı ayrı irsaliye veya stok hareket fişi oluşturmak**, veritabanında milyonlarca tekil hareket kaydı (`StockTransactions`) üreterek sistemi aşırı derecede ağırlaştırır.

Bunun yerine endüstriyel tekstil ERP'lerinde uygulanan en profesyonel çözüm **"Durum / Statü Değişikliği (State Transition) ve İş Emri Bazlı Aşama Takibi"** modelidir.

Bu modelde stok kartının hareketleri şişirilmez; ürünün **tek bir iş emri / lot numarası** altında hangi depoda ve hangi üretim aşamasında olduğu **Statü Güncellemesi (Status Update)** ile takip edilir.

### 1. Sistem Mimarisi ve Ekran Tasarımı

Bu yaklaşımda geleneksel "Stok Fişi" ekranı yerine **"Model İş Çizelgesi ve Aşama Transfer Ekranı"** kullanılır.

Plaintext

```
==================================================================================================
 İŞ EMRİ / MODEL AŞAMA VE STATÜ TRANSFER EKRANI
==================================================================================================
İş Emri No : [ IE-2026-0045 ]        | Planlama Kodu : [ PL-2026-901 ]
Model Kodu : [ MDL-2026-A1 ]         | Model Adı     : [ Kadın Ceket ]
Beden Seti : [ Kadın Standart (32-36)]

[ VARYANT BEDEN DAĞILIMI ]
+----------------+----+----+----+---------------+
| Renk / Beden   | 32 | 34 | 36 | TOPLAM (ADET) |
+----------------+----+----+----+---------------+
| Kırmızı (RED)  | 10 | 10 | 10 | 30 Adet       |
+----------------+----+----+----+---------------+

[ STATÜ VE DEPO TRANSFER AKIŞI (DURUM DEĞİŞİKLİĞİ) ]
--------------------------------------------------------------------------------------------------
İşlem Sırası | Kaynak Depo / Durum           | Hedef Depo / Durum          | Transfer Tarihi | İşlem
--------------------------------------------------------------------------------------------------
1. Aşama     | [ PL-DEPO  ] Planlama Depo   --> [ KES-DEPO ] Kesimhane Depo | 01.09.2026 09:00 | [Tamamlandı]
2. Aşama     | [ KES-DEPO ] Kesimhane Depo  --> [ FAS-ATOL ] Fason Atölye   | 01.09.2026 14:30 | [Tamamlandı]
3. Aşama     | [ FAS-ATOL ] Fason Atölye    --> [ MER-DEPO ] Merkez Depo    | Bekliyor...     | [ ONAYLA ]
==================================================================================================
```

### 2. Bu Mantık Arka Planda Nasıl Çalışır?

#### Stok Fişi Yaklaşımı (Eski / Şişiren Yöntem)

Her transferde:

- Depo 1'den 30 adet ÇIKIŞ kaydedilir.
    
- Depo 2'ye 30 adet GİRİŞ kaydedilir.
    
- Beden bazında 3'er adet ayrı hareket oluşturulur (Satır sayısı = Depo Sayısı x Beden Sayısı x Transfer Sayısı).
    

#### Durum / Statü Değişikliği Yaklaşımı (Önerilen Yöntem)

Stok hareketleri tablosu yerine **İş Emri İzleme (Job Tracking)** tablosu kullanılır. Ürünün bedensel adeti sabittir; sadece iş emrinin **`CurrentWarehouseID` (Mevcut Depo)** ve **`CurrentStatus` (Mevcut Durum)** alanları güncellenir (_UPDATE işlemi_).

Plaintext

```
Aşama 1: [Planlama Depo] ----(Durum Değişti)----> [Kesimhane Depo]
Aşama 2: [Kesimhane Depo] ----(Durum Değişti)----> [Fason Atölye]
Aşama 3: [Fason Atölye]   ----(Durum Değişti)----> [Merkez Depo (Mamül)]
```

Ürün nihai olarak **Merkez Depo (Mamül)** statüsüne ulaştığında, sistem istenirse **tek bir toplu stok giriş hareketi** atarak ürünü envantere dahil eder. Ara aşamalar veritabanında ekstra stok hareketi yaratmaz.

### 3. Veritabanı Tablo Tasarımı (SQL Spec)

Veritabanını şişirmemek için iki basit ana tablo yeterlidir:

SQL

```
-- 1. İŞ EMRİ VE MEVCUT DURUM TABLOSU (Her üretim lotu için 1 satır)
CREATE TABLE ProductionOrder (
    OrderNo NVARCHAR(50) PRIMARY KEY,        -- Örn: 'IE-2026-0045'
    ItemCode NVARCHAR(50) NOT NULL,          -- Model Kodu
    ColorCode NVARCHAR(20) NOT NULL,         -- Renk
    CurrentWarehouseID INT NOT NULL,         -- Şu an hangi depoda? (Örn: Fason Atölye Depo ID)
    CurrentStatus TINYINT NOT NULL,          -- 1: Planlama, 2: Kesim, 3: Fason, 4: Merkez Depo
    UpdatedDate DATETIME NOT NULL
);

-- 2. İŞ EMRİ BEDEN DAĞILIMI (Beden adetleri tek bir yerde tutulur)
CREATE TABLE ProductionOrderSizes (
    OrderNo NVARCHAR(50) FOREIGN KEY REFERENCES ProductionOrder(OrderNo),
    SizeName NVARCHAR(20) NOT NULL,          -- '32', '34', '36'
    Quantity INT NOT NULL                    -- 10, 10, 10
);

-- 3. DURUM TARİHÇESİ (Sadece Kim, Ne Zaman, Hangi Depoya Gönderdi Logu)
CREATE TABLE ProductionStatusHistory (
    HistoryID INT PRIMARY KEY IDENTITY(1,1),
    OrderNo NVARCHAR(50),
    FromWarehouseID INT,                     -- Çıkan Depo
    ToWarehouseID INT,                       -- Giren Depo
    TransferDate DATETIME DEFAULT GETDATE(),
    TransferUser NVARCHAR(50)
);
```

### 4. Bu Modelin Sisteminize Sağlayacağı Avantajlar

1. **Yüksek Veritabanı Performansı:** Yüz binlerce satırlık stok hareketi (`StockTransactions`) oluşması engellenir. Veritabanı boyutu küçülür ve sorgular çok daha hızlı çalışır.
    
2. **Tek Tıkla Aşama Değişimi:** Kullanıcı her seferinde irsaliye başlığı, evrak no, birim fiyat vb. doldurmak zorunda kalmaz. Tek bir düğmeye (**"Fasona Gönder"** veya **"Fasondan Kabul Et"**) basarak durumu günceller.
    
3. **Anlık "Nerede?" Takibi (Work-in-Progress / WIP):** Yönetim panelinde tek bir sorgu ile hangi modelin hangi atölyede veya depoda beklediği anlık olarak görünür:
    
    - _Kesimhanedeki Modeller:_ X adet
        
    - _Fasondaki Modeller:_ Y adet
        
    - _Kalite Kontroldeki Modeller:_ Z adet
        
4. **Resmi / Gayri Resmi İrsaliye Ayrımı:** İmalat içi depo transferleri stok hareketlerini bozmaz. Sadece ürün fason atölyeye çıkarken yasal bir zorunluluk varsa sistem **geçici bir sevk irsaliyesi çıktısı** basar ama bu işlem iç stok hesaplarını karmaşıklaştırmaz.