# ==================================================
# ROL YÖNETİMİ SERVİSİ (role_service.py)
# ==================================================
# Bu servis, Tbl_900_Kullanicilar tablosundaki YetkiKodu
# alanından rol bilgilerini çekerek ve yönetmeyi sağlar.
# Roller: Admin, SA (Super Admin), Normal Kullanıcı vb.
# ==================================================

import mysql.connector
from database import get_db_connection
from services.role_policy import normalize_role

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

            # Sistem rolleri kullanıcı ataması olmasa bile listelenir; eski
            # YetkiKodu değerleri de geriye dönük olarak listede tutulur.
            base_query = """
            SELECT r.RolKodu COLLATE utf8mb4_unicode_ci AS RoleCode, COUNT(u.User_Id) AS UserCount
            FROM Tbl_900_SistemRolu r
            LEFT JOIN Tbl_900_Kullanicilar u
                   ON UPPER(TRIM(u.YetkiKodu)) COLLATE utf8mb4_unicode_ci = r.RolKodu
            WHERE r.AktifMi=1
            GROUP BY r.RolKodu
            UNION ALL
            SELECT UPPER(TRIM(u.YetkiKodu)) COLLATE utf8mb4_unicode_ci AS RoleCode, COUNT(*) AS UserCount
            FROM Tbl_900_Kullanicilar u
            WHERE u.YetkiKodu IS NOT NULL
              AND TRIM(u.YetkiKodu) COLLATE utf8mb4_unicode_ci <> ''
              AND NOT EXISTS (
                  SELECT 1 FROM Tbl_900_SistemRolu r2
                  WHERE r2.RolKodu = UPPER(TRIM(u.YetkiKodu)) COLLATE utf8mb4_unicode_ci
              )
            GROUP BY UPPER(TRIM(u.YetkiKodu)) COLLATE utf8mb4_unicode_ci
            """
            count_query = f"SELECT COUNT(*) AS total FROM ({base_query}) AS all_roles"
            cursor.execute(count_query)
            total_row = cursor.fetchone() or {}
            total = int(total_row.get('total') or 0)

            query = base_query + " ORDER BY RoleCode LIMIT %s OFFSET %s"
            cursor.execute(query, (per_page, offset))
            roles = cursor.fetchall()
            total_pages = max(1, (total + per_page - 1) // per_page) if total else 1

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
    def create_role(role_code, description=None, role_name=None):
        """Özel bir sistem rolünü SA onaylı API üzerinden oluşturur."""
        role_code = normalize_role(role_code)
        if not role_code or role_code in {"SA", "ADMIN"}:
            return False
        role_name = (role_name or role_code.replace('_', ' ').title()).strip() or role_code.replace('_', ' ').title()
        description = (description or '').strip() or 'Özel sistem rolü'
        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                return False
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO Tbl_900_SistemRolu
                    (RolKodu, RolAdi, Aciklama, SistemRolu, KritikYonetici, AktifMi)
                VALUES (%s, %s, %s, 0, 0, 1)
                ON DUPLICATE KEY UPDATE RolAdi=VALUES(RolAdi), Aciklama=VALUES(Aciklama), AktifMi=1
                """,
                (role_code, role_name, description),
            )
            # Eski kurulumda tablo varsa uyumluluk kaydı da korunur.
            try:
                cursor.execute("INSERT INTO Tbl_901_Roller (RolKodu) VALUES (%s)", (role_code,))
            except Exception:
                pass
            conn.commit()
            return True
        except mysql.connector.Error as err:
            if conn:
                conn.rollback()
            print(f"Veritabanı hatası: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def rename_role(old_code, new_code, description=None):
        """SA tarafından verilen özel rol adını tüm rol kaynaklarında günceller."""
        old_code = normalize_role(old_code)
        new_code = normalize_role(new_code)
        if not old_code or not new_code or old_code == "SA" or new_code in {"SA", "ADMIN"}:
            return False
        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                return False
            cursor = conn.cursor()
            cursor.execute("UPDATE Tbl_900_Kullanicilar SET YetkiKodu=%s WHERE UPPER(TRIM(YetkiKodu))=%s", (new_code, old_code))
            update_fields = ["RolKodu=%s"]
            params = [new_code, old_code]
            if description is not None:
                description = (description or '').strip()
                update_fields.append("Aciklama=%s")
                params.insert(1, description)
            cursor.execute(
                f"UPDATE Tbl_900_SistemRolu SET {', '.join(update_fields)} WHERE RolKodu=%s",
                tuple(params),
            )
            cursor.execute("UPDATE Tbl_900_KullaniciRol SET RolKodu=%s WHERE RolKodu=%s", (new_code, old_code))
            try:
                cursor.execute("UPDATE Tbl_901_Roller SET RolKodu=%s WHERE RolKodu=%s", (new_code, old_code))
            except Exception:
                pass
            conn.commit()
            return True
        except mysql.connector.Error as err:
            if conn:
                conn.rollback()
            print(f"Veritabanı hatası: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def delete_role(role_code, target_role='USER'):
        """Özel rolü pasifleştirir; SA/ADMIN sistem rolleri silinemez."""
        role_code = normalize_role(role_code)
        target_role = normalize_role(target_role or 'USER')
        if not role_code or role_code in {"SA", "ADMIN"} or target_role == "SA":
            return False
        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                return False
            cursor = conn.cursor()
            cursor.execute("UPDATE Tbl_900_Kullanicilar SET YetkiKodu=%s WHERE UPPER(TRIM(YetkiKodu))=%s", (target_role, role_code))
            cursor.execute("UPDATE Tbl_900_SistemRolu SET AktifMi=0 WHERE RolKodu=%s", (role_code,))
            try:
                cursor.execute("DELETE FROM Tbl_901_Roller WHERE RolKodu=%s", (role_code,))
            except Exception:
                pass
            conn.commit()
            return True
        except mysql.connector.Error as err:
            if conn:
                conn.rollback()
            print(f"Veritabanı hatası: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def is_valid_role_code(role_code):
        """Rol kodu özel rol veya sistem rolü olarak geçerli mi kontrol eder."""
        role_code = normalize_role(role_code)
        if not role_code or role_code in {"SA", "ADMIN"}:
            return False
        if role_code in {"MANAGER", "USER"}:
            return True
        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                return False
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM Tbl_900_SistemRolu WHERE UPPER(TRIM(RolKodu))=%s AND AktifMi=1 LIMIT 1",
                (role_code,),
            )
            return cursor.fetchone() is not None
        except mysql.connector.Error:
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def assign_role_to_users(user_ids, role_code):
        """Kullanıcıların birincil rolünü günceller ve yeni matrise yazar."""
        role_code = normalize_role(role_code)
        if not user_ids or not RoleService.is_valid_role_code(role_code):
            return False
        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                return False
            cursor = conn.cursor()
            placeholders = ','.join(['%s'] * len(user_ids))
            cursor.execute(
                f"UPDATE Tbl_900_Kullanicilar SET YetkiKodu=%s WHERE User_Id IN ({placeholders})",
                tuple([role_code] + list(user_ids)),
            )
            for user_id in user_ids:
                cursor.execute(
                    """
                    INSERT INTO Tbl_900_KullaniciRol
                        (User_Id, RolKodu, BirincilMi, AktifMi, AtayanUserID)
                    VALUES (%s, %s, 1, 1, NULL)
                    ON DUPLICATE KEY UPDATE BirincilMi=1, AktifMi=1
                    """,
                    (int(user_id), role_code),
                )
            conn.commit()
            return True
        except (mysql.connector.Error, TypeError, ValueError) as err:
            if conn:
                conn.rollback()
            print(f"Veritabanı hatası: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

# Servis örneği
role_service = RoleService()
