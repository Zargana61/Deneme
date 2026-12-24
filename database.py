# ==================================================
# database.py - DÜZELTİLMİŞ SÜRÜM
# ==================================================
import os
import mysql.connector
from mysql.connector import Error
from mysql.connector import pooling
from config import Config

# Ortam değişkeni varsa onu, yoksa config.py içindeki varsayılanı kullanmasını sağlıyoruz
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', getattr(Config, 'DB_HOST', '127.0.0.1')),
    'user': os.environ.get('DB_USER', getattr(Config, 'DB_USER', 'root')),
    'password': os.environ.get('DB_PASSWORD') or os.environ.get('MYSQL_ROOT_PASSWORD') or getattr(Config, 'DB_PASSWORD', None),
    'database': os.environ.get('DB_NAME', getattr(Config, 'DB_NAME', 'parazit_erp')),
    'charset': 'utf8mb4',
    'collation': 'utf8mb4_unicode_ci',
    'autocommit': False,
}

connection_pool = None

def init_db_pool():
    global connection_pool
    if not DB_CONFIG.get('password'):
        # Bilinen varsayılan parola ile sessizce bağlanmak yerine güvenli şekilde
        # başarısız ol; üretimde DB_PASSWORD veya MYSQL_ROOT_PASSWORD zorunludur.
        connection_pool = None
        return
    if connection_pool is None:
        try:
            connection_pool = pooling.MySQLConnectionPool(
                pool_name='parazit_pool',
                pool_size=int(os.environ.get('DB_POOL_SIZE', 10)),
                pool_reset_session=True,
                **DB_CONFIG
            )
        except Error as e:
            print('Veritabanı havuz oluşturulurken hata oluştu:', e)
            connection_pool = None

def get_db_connection():
    if connection_pool is None:
        init_db_pool()
    if connection_pool is None:
        return None
    try:
        conn = connection_pool.get_connection()
        return conn
    except Error as e:
        print('Veritabanı bağlantı havuz hatası:', e)
        return None
