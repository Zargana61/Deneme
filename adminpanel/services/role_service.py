# ==================================================
# ROL YÖNETİMİ SERVİSİ (role_service.py)
# ==================================================
# Bu servis, Tbl_900_Kullanicilar tablosundaki YetkiKodu
# alanından rol bilgilerini çekerek ve yönetmeyi sağlar.
# Roller: Admin, SA (Super Admin), Normal Kullanıcı vb.
# ==================================================

import mysql.connector
from database import get_db_connection

class RoleService:
    """
    Rol yönetimi işlemlerini yapan servis sınıfı.
    Veritabanındaki rol bilgilerini okuma ve yazma işlemlerini gerçekleştirir.
    """
    
    @staticmethod
    def get_all_roles(page=1, per_page=10):
        """
        Tüm rolleri sayfalı şekilde getirir.
        
        Args:
            page (int): Sayfa numarası
            per_page (int): Sayfa başına kayıt sayısı
            
        Returns:
            dict: roles listesi ve toplam sayfa sayısı
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Offset hesapla
            offset = (page - 1) * per_page
            
            # Toplam rol sayısını al
            cursor.execute("SELECT COUNT(DISTINCT YetkiKodu) as total FROM Tbl_900_Kullanicilar")
            total = cursor.fetchone()['total']
            total_pages = (total + per_page - 1) // per_page
            
            # Rolleri getir (YetkiKodu'na göre benzersiz)
            query = """
            SELECT DISTINCT 
                YetkiKodu as RoleCode,
                COUNT(*) as UserCount
            FROM Tbl_900_Kullanicilar
            GROUP BY YetkiKodu
            LIMIT %s OFFSET %s
            """
            cursor.execute(query, (per_page, offset))
            roles = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return {
                'roles': roles,
                'total': total,
                'page': page,
                'total_pages': total_pages
            }
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return {'roles': [], 'total': 0, 'page': page, 'total_pages': 0}
    
    @staticmethod
    def get_role_users(role_code, page=1, per_page=10):
        """
        Belirli bir role ait kullanıcıları getirir.
        
        Args:
            role_code (str): Rol kodu (Admin, SA, vb.)
            page (int): Sayfa numarası
            per_page (int): Sayfa başına kayıt sayısı
            
        Returns:
            dict: Kullanıcılar listesi ve toplam sayfa sayısı
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Offset hesapla
            offset = (page - 1) * per_page
            
            # Toplam kullanıcı sayısını al
            cursor.execute(
                "SELECT COUNT(*) as total FROM Tbl_900_Kullanicilar WHERE YetkiKodu = %s",
                (role_code,)
            )
            total = cursor.fetchone()['total']
            total_pages = (total + per_page - 1) // per_page
            
            # Kullanıcıları getir
            query = """
            SELECT 
                User_Id as KullaniciID,
                KullaniciAdi,
                AdSoyad,
                `e-mail` as Email,
                YetkiKodu,
                Aktifmi,
                KayitTarihi
            FROM Tbl_900_Kullanicilar
            WHERE YetkiKodu = %s
            LIMIT %s OFFSET %s
            """
            cursor.execute(query, (role_code, per_page, offset))
            users = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return {
                'users': users,
                'role_code': role_code,
                'total': total,
                'page': page,
                'total_pages': total_pages
            }
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return {'users': [], 'role_code': role_code, 'total': 0, 'page': page, 'total_pages': 0}

    @staticmethod
    def create_role(role_code):
        """
        Yeni rol oluşturur. Eğer `Tbl_901_Roller` tablosu varsa oraya eklemeye çalışır,
        yoksa işlem başarılı kabul edilir (roller dinamik olarak kullanıcılardan türetiliyor olabilir).
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            try:
                cursor.execute("INSERT INTO Tbl_901_Roller (RolKodu) VALUES (%s)", (role_code,))
                conn.commit()
            except Exception:
                # Tablo yoksa veya duplicate hatası: sessizce devam et
                pass
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return False

    @staticmethod
    def rename_role(old_code, new_code):
        """
        Rol kodunu yeniden adlandırır: hem roller tablosunu (varsa) hem de kullanıcıların YetkiKodu alanını günceller.
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Kullanıcıları güncelle
            cursor.execute("UPDATE Tbl_900_Kullanicilar SET YetkiKodu=%s WHERE YetkiKodu=%s", (new_code, old_code))
            # Roller tablosunu güncelle (varsa)
            try:
                cursor.execute("UPDATE Tbl_901_Roller SET RolKodu=%s WHERE RolKodu=%s", (new_code, old_code))
            except Exception:
                pass
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return False

    @staticmethod
    def delete_role(role_code, target_role='USER'):
        """
        Rolü siler: kullanıcıların rolunu `target_role` olarak günceller ve roller tablosundan silmeye çalışır.
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE Tbl_900_Kullanicilar SET YetkiKodu=%s WHERE YetkiKodu=%s", (target_role, role_code))
            try:
                cursor.execute("DELETE FROM Tbl_901_Roller WHERE RolKodu=%s", (role_code,))
            except Exception:
                pass
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return False

    @staticmethod
    def assign_role_to_users(user_ids, role_code):
        """
        Bir dizi kullanıcıya role atar (toplu işlem).
        """
        if not user_ids:
            return False
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Prepare placeholders
            placeholders = ','.join(['%s'] * len(user_ids))
            query = f"UPDATE Tbl_900_Kullanicilar SET YetkiKodu=%s WHERE User_Id IN ({placeholders})"
            params = [role_code] + list(user_ids)
            cursor.execute(query, tuple(params))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return False

# Servis örneği
role_service = RoleService()
