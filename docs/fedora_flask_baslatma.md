# Fedora’da Parazit ERP’yi Tek Komutla Başlatma

## İlk kullanım

Proje klasöründe başlatma scriptine çalıştırma izni verin:

```bash
cd ~/parazit_erp
chmod +x run_parazit_erp.sh
```

Daha sonra her yeni terminalde yalnızca şu komutu çalıştırın:

```bash
cd ~/parazit_erp
./run_parazit_erp.sh
```

Script sanal ortamı otomatik olarak aktif eder, `parazit-mariadb` container’ı mevcut ve kapalıysa `sudo docker start` ile başlatır, DB bağlantısını kontrol eder ve Flask’ı çalıştırır. MariaDB parolası script dosyasına yazılmaz; ortam değişkeni tanımlı değilse terminalde gizli olarak sorulur.

## İsteğe bağlı ortam değişkenleri

Varsayılan yerel kurulum için ek ayar gerekmez. Farklı değer kullanıyorsanız scripti çalıştırmadan önce tanımlayabilirsiniz:

```bash
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_USER=root
export DB_NAME=parazit_erp
export MARIADB_CONTAINER_NAME=parazit-mariadb
./run_parazit_erp.sh
```

`DB_PASSWORD` tanımlı değilse script sorar. Parolayı dosyaya, Git deposuna veya ZIP arşivine yazmayın.

## Başlatma davranışı

Script Flask’ı `python app.py` ile ve `http://127.0.0.1:5000` adresinde başlatır. Aynı anda ayrıca `flask run` çalıştırmayın; tek Flask süreci yeterlidir. Uygulama çalışırken terminali kapatmayın veya işlemi `Ctrl+C` ile durdurmayın.

## Yedekleme

Fedora ana sisteminde `mariadb` paketi ve `mariadb-dump` kurulu olmalıdır:

```bash
sudo dnf install -y mariadb
mariadb --version
mariadb-dump --version
```

Admin Panel → Sistem Ayarları → Yedekleme → **Şimdi Yedek Al** düğmesi bu istemciyi kullanır. Yedekler `instance/backups` dizinine yazılır. Docker MariaDB container’ı yalnızca sunucuyu çalıştırır; Flask host üzerinde çalışıyorsa yedek istemcisi host üzerinde de bulunmalıdır.
