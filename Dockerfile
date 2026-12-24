FROM python:3.12-slim

# Çalışma dizinini ayarla
WORKDIR /app

# Sistem bağımlılıklarını yükle (Derleme gerektiren kütüphaneler için)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Bağımlılıkları kopyala ve yükle
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Proje kodlarını kopyala
COPY . .

# Flask portunu dışarı aç
EXPOSE 5000

# Uygulamayı başlat
# CMD ["python", "app.py"] #ilk hali aşağıdaki gibi değiştirildi.

#--bind 0.0.0.0:5000: Uygulamanın dış dünyadan (ve Docker portundan) erişilebilir olmasını sağlar.
#--workers 4: Arka planda 4 farklı işlemci çekirdeği gibi çalışarak ERP sistemine aynı anda gelen onlarca isteği kuyruğa sokmadan eşzamanlı işler.
#--app:app: app.py dosyasının içindeki app = Flask(__name__) nesnesini çalıştırır.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "app:app"]
