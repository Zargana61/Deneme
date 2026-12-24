import os
import secrets

# Konfigürasyon ayarlarını tutan sınıf
class Config:
    # Flask uygulaması için güvenlik anahtarı (session, cookie vb. için)
    # Geliştirme ortamında sabit secret yerine süreç başına rastgele değer kullanılır.
    # Üretimde kalıcı değer mutlaka SECRET_KEY ortam değişkeninden verilmelidir.
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_urlsafe(32)

    # Yerel Docker Veritabanı bağlantı ayarları
    DB_HOST = os.environ.get('DB_HOST', '127.0.0.1')
    DB_USER = os.environ.get('DB_USER', 'root')
    # Veritabanı parolası yalnızca ortam değişkeninden alınır. Bilinen bir
    # varsayılan parola ile üretim veritabanına bağlanılmasına izin verilmez.
    DB_PASSWORD = os.environ.get('DB_PASSWORD') or os.environ.get('MYSQL_ROOT_PASSWORD')
    DB_NAME = os.environ.get('DB_NAME', 'parazit_erp')

    # Geliştirme/üretim ortamı ayarları (Yerel test için DEBUG varsayılan olarak 1 yapıldı)
    DEBUG = os.environ.get('FLASK_DEBUG', '0') == '1'
    ENV = os.environ.get('FLASK_ENV', 'production')

    # Ollama AI ayarları (EKLENDİ)
    OLLAMA_HOST = os.environ.get('OLLAMA_HOST', 'http://localhost:11434')
    OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL', 'qwen2.5-coder:7b')

    # AI asistanı varsayılan olarak kapalı gelir; gerektiğinde
    # ENABLE_AI_ASSISTANT=1 ortam değişkeniyle açılır.
    ENABLE_AI_ASSISTANT = os.environ.get('ENABLE_AI_ASSISTANT', '0').strip().lower() in {'1', 'true', 'yes', 'on'}


# Config sınıfından bağımsız olarak doğrudan import edilebilmesi için SECRET_KEY değişkeni
SECRET_KEY = Config.SECRET_KEY
