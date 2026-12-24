# ==================================================
# adminpanel/services/permission_service.py
# ==================================================
# AMAC   : Tbl_900_PermissionMatrix ve Tbl_900_YetkiMatrix
#           tablolarından yetki verilerini çeker ve yönetir.
# ==================================================

from database import get_db_connection
from mysql.connector import Error

class PermissionService:
    """Yetki matrisi işlemleri için servis sınıfı."""
    
    @staticmethod
    def get_permission_matrix(limit=100, offset=0):
        """
        Yetki matrisini (Tbl_900_PermissionMatrix) sayfalı olarak çeker.
        
        Args:
            limit: Kaç kayıt çekileceği
            offset: Kaç kayıttan sonra başlanacağı
        
        Returns:
            dict: {
                'permissions': [yetki kayıtları],
                'total': toplam kayıt sayısı
            }
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return {'permissions': [], 'total': 0}
            
            cursor = conn.cursor(dictionary=True)
            
            # Toplam sayı
            count_sql = "SELECT COUNT(*) as total FROM Tbl_900_PermissionMatrix"
            cursor.execute(count_sql)
            total = cursor.fetchone()['total']
            
            # Sayfalı veri
            sql = """
                SELECT PermissionID, DepartmanID, ModulAdi, 
                       Goruntule, Ekle, Guncelle, Sil, Export, Rapor, 
                       KayitTarihi, GuncellemeTarihi
                FROM Tbl_900_PermissionMatrix
                ORDER BY DepartmanID, ModulAdi
                LIMIT %s OFFSET %s
            """
            cursor.execute(sql, (limit, offset))
            permissions = cursor.fetchall()
            cursor.close()
            
            return {'permissions': permissions, 'total': total}
        
        except Error as e:
            print(f"[PERMISSION_SERVICE] SQL HATASI: {e}")
            return {'permissions': [], 'total': 0}
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def update_permission(permission_id, goruntule, ekle, guncelle, sil, export, rapor):
        """
        Yetki kaydını günceller.
        
        Args:
            permission_id: Yetki ID'si
            goruntule: Görüntüleme yetkisi (1/0)
            ekle: Ekleme yetkisi (1/0)
            guncelle: Güncelleme yetkisi (1/0)
            sil: Silme yetkisi (1/0)
            export: Export yetkisi (1/0)
            rapor: Rapor yetkisi (1/0)
        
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
                UPDATE Tbl_900_PermissionMatrix
                SET Goruntule = %s, Ekle = %s, Guncelle = %s, 
                    Sil = %s, Export = %s, Rapor = %s,
                    GuncellemeTarihi = NOW()
                WHERE PermissionID = %s
            """
            cursor.execute(sql, (goruntule, ekle, guncelle, sil, export, rapor, permission_id))
            conn.commit()
            cursor.close()
            
            return cursor.rowcount > 0
        
        except Error as e:
            print(f"[PERMISSION_SERVICE] UPDATE HATASI: {e}")
            return False
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def get_yetki_matrix(limit=100, offset=0):
        """
        Yetki matrisini (Tbl_900_YetkiMatrix) sayfalı olarak çeker.
        
        Args:
            limit: Kaç kayıt çekileceği
            offset: Kaç kayıttan sonra başlanacağı
        
        Returns:
            dict: {
                'yetkiler': [yetki kayıtları],
                'total': toplam kayıt sayısı
            }
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return {'yetkiler': [], 'total': 0}
            
            cursor = conn.cursor(dictionary=True)
            
            # Toplam sayı
            count_sql = "SELECT COUNT(*) as total FROM Tbl_900_YetkiMatrix"
            cursor.execute(count_sql)
            total = cursor.fetchone()['total']
            
            # Sayfalı veri
            sql = """
                SELECT YetkiID, RolKodu, ModulAdi, IslemTipi
                FROM Tbl_900_YetkiMatrix
                ORDER BY RolKodu, ModulAdi, IslemTipi
                LIMIT %s OFFSET %s
            """
            cursor.execute(sql, (limit, offset))
            yetkiler = cursor.fetchall()
            cursor.close()
            
            return {'yetkiler': yetkiler, 'total': total}
        
        except Error as e:
            print(f"[PERMISSION_SERVICE] YETKI MATRIX HATASI: {e}")
            return {'yetkiler': [], 'total': 0}
        finally:
            if conn and conn.is_connected():
                conn.close()
