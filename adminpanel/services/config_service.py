# ==================================================
# adminpanel/services/config_service.py
# ==================================================
# AMAC   : Tbl_900_SystemConfig tablosundan sistem
#           konfigürasyonlarını çeker ve yönetir.
# ==================================================

from database import get_db_connection
from mysql.connector import Error

class ConfigService:
    """Sistem konfigürasyonu işlemleri için servis sınıfı."""
    
    @staticmethod
    def get_all_configs():
        """
        Tüm sistem konfigürasyonlarını çeker.
        
        Returns:
            dict: {
                'key': 'value',
                ...
            }
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return {}
            
            cursor = conn.cursor(dictionary=True)
            
            sql = "SELECT `Key`, Value FROM Tbl_900_SystemConfig"
            cursor.execute(sql)
            configs = cursor.fetchall()
            cursor.close()
            
            # Sözlüğe çevir
            config_dict = {}
            for row in configs:
                config_dict[row['Key']] = row['Value']
            
            return config_dict
        
        except Error as e:
            print(f"[CONFIG_SERVICE] SQL HATASI: {e}")
            return {}
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def get_config_list(limit=100, offset=0):
        """
        Sistem konfigürasyonlarını sayfalı olarak çeker.
        
        Args:
            limit: Kaç kayıt çekileceği
            offset: Kaç kayıttan sonra başlanacağı
        
        Returns:
            dict: {
                'configs': [config kayıtları],
                'total': toplam kayıt sayısı
            }
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return {'configs': [], 'total': 0}
            
            cursor = conn.cursor(dictionary=True)
            
            # Toplam sayı
            count_sql = "SELECT COUNT(*) as total FROM Tbl_900_SystemConfig"
            cursor.execute(count_sql)
            total = cursor.fetchone()['total']
            
            # Sayfalı veri
            sql = """
                SELECT ConfigID, `Key`, Value, Aciklama, GuncellemeTarihi
                FROM Tbl_900_SystemConfig
                ORDER BY `Key`
                LIMIT %s OFFSET %s
            """
            cursor.execute(sql, (limit, offset))
            configs = cursor.fetchall()
            cursor.close()
            
            return {'configs': configs, 'total': total}
        
        except Error as e:
            print(f"[CONFIG_SERVICE] LIST HATASI: {e}")
            return {'configs': [], 'total': 0}
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def update_config(config_id, value):
        """
        Sistem konfigürasyonunu günceller.
        
        Args:
            config_id: Konfigürasyon ID'si
            value: Yeni değer
        
        Returns:
            bool: Başarı durumu
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return False
            
            cursor = conn.cursor()
            
            sql = """
                UPDATE Tbl_900_SystemConfig
                SET Value = %s, GuncellemeTarihi = NOW()
                WHERE ConfigID = %s
            """
            cursor.execute(sql, (value, config_id))
            conn.commit()
            cursor.close()
            
            return cursor.rowcount > 0
        
        except Error as e:
            print(f"[CONFIG_SERVICE] UPDATE HATASI: {e}")
            return False
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def get_config_by_key(key):
        """
        Belirli bir konfigürasyonu Key'e göre çeker.
        
        Args:
            key: Konfigürasyon anahtarı
        
        Returns:
            str: Konfigürasyon değeri veya None
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return None
            
            cursor = conn.cursor(dictionary=True)
            
            sql = "SELECT Value FROM Tbl_900_SystemConfig WHERE `Key` = %s LIMIT 1"
            cursor.execute(sql, (key,))
            result = cursor.fetchone()
            cursor.close()
            
            return result['Value'] if result else None
        
        except Error as e:
            print(f"[CONFIG_SERVICE] GET HATASI: {e}")
            return None
        finally:
            if conn and conn.is_connected():
                conn.close()
