# TCMB Kur Kaynağı Referansı

Entegrasyonda kullanılan resmi günlük kur XML adresi: https://www.tcmb.gov.tr/kurlar/today.xml

TCMB’nin günlük sayfasında hafta sonu, resmi tatil ve yarım iş günlerinde bir önceki iş gününde belirlenen gösterge kurların geçerli olduğu belirtilmektedir: https://www.tcmb.gov.tr/wps/wcm/connect/en/tcmb+en/main+page+site+area/today

XML kaynağında `Currency` düğümleri içinde `CurrencyCode`, `Unit`, `ForexBuying`, `ForexSelling`, `BanknoteBuying`, `BanknoteSelling` ve bazı para birimleri için parite alanları bulunur. Entegrasyon `Unit` değerini dikkate alır; örneğin 100 birim üzerinden açıklanan para birimlerinde kur birim başına normalize edilir. Uygulama işlem anındaki kur tarihi, kur türü, TCMB kur kaydı ve TL karşılığını cari hareketle birlikte saklar.


## 20.08.2026 canlı doğrulaması

20.08.2026 tarihinde resmi `today.xml` yanıtında USD satırı mevcuttur. TCMB XML başlığında `Tarih="20.08.2026"` ve USD düğümünde `CurrencyCode="USD"`, `Unit=1`, `ForexBuying=47.8642`, `ForexSelling=47.9504`, `BanknoteBuying=47.8307` ve `BanknoteSelling=48.0224` değerleri okunmuştur. Projedeki `tools/check_tcmb_source.py` kontrolü de `tcmb_source_ok 2026-08-20 23` sonucuyla USD düğümünün parser tarafından bulunduğunu doğrulamıştır.

Bu nedenle formdaki “USD için TCMB kuru bulunamadı” mesajı, canlı TCMB XML’inde USD olmadığı anlamına gelmez. En olası nedenler `Tbl_126_DovizKur` tablosunun/kolonlarının kurulmaması, senkronizasyon INSERT yetkisinin olmaması veya 010/011 migration’ının menü INSERT aşamasında yarım kalmasıdır. Güncel tek dosyalık migration’da çekirdek cari/döviz tabloları menü adımından önce çalışır; menü kaydı en sona bırakılmıştır.
