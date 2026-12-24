# ==================================================
# KİLİTLİ HESAPLAR SERVİSİ (locked_accounts_service.py)
# ==================================================
# Bu servis, başarısız giriş denemelerinden dolayı
# kilitli hesapları yönetir. Tbl_900_AktifOturumlar
# tablosundaki kilit bilgilerini işler.
# ==================================================

import mysql.connector
from datetime import datetime, timedelta
from database import get_db_connection

class LockedAccountsService:
    """
    Kilitli hesap yönetimi işlemlerini yapan servis sınıfı.
    Başarısız giriş denemelerine göre hesapları kilitler ve açar.
    """
    
    @staticmethod
    def get_locked_accounts(page=1, per_page=10, current_user=None):
        """
        Kilitli hesapları sayfalı şekilde getirir.
        
        Args:
            page (int): Sayfa numarası
            per_page (int): Sayfa başına kayıt sayısı
            current_user (dict): {'user_id': ..., 'yetki_kodu': ...}
            
        Returns:
            dict: Kilitli hesaplar listesi ve toplam sayfa sayısı
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Offset hesapla
            offset = (page - 1) * per_page

            # Yetki bazlı filtreleme
            where_clause = "Aktifmi = 0"
            params = []
            user_id = None
            yetki_kodu = ''
            if current_user:
                user_id = current_user.get('user_id')
                yetki_kodu = (current_user.get('yetki_kodu') or '').upper()

            if yetki_kodu == 'ADMIN':
                where_clause += " AND (YetkiKodu = 'USER' OR User_Id = %s)"
                params.append(user_id)
            elif yetki_kodu == 'SA':
                # SA tüm kilitli hesapları görür
                pass
            elif user_id:
                # Diğer kullanıcılar sadece kendisini görür (kilitliyse)
                where_clause += " AND User_Id = %s"
                params.append(user_id)
            else:
                # Oturum olmayan veya yetkisiz
                where_clause += " AND 1=0"

            # Toplam kilitli hesap sayısını al
            cursor.execute(f"SELECT COUNT(*) as total FROM Tbl_900_Kullanicilar WHERE {where_clause}", params)
            total = cursor.fetchone()['total']
            total_pages = (total + per_page - 1) // per_page
            
            # Kilitli hesapları getir
            query = f"""
            SELECT 
                User_Id as KullaniciID,
                KullaniciAdi,
                AdSoyad,
                `e-mail` as Email,
                YetkiKodu,
                Aktifmi,
                KayitTarihi,
                KilitBitisTarihi,
                COALESCE(
                    (SELECT MAX(KayitTarihi) FROM Tbl_900_Log 
                     WHERE UserID = Tbl_900_Kullanicilar.User_Id 
                     AND Basarili = 0),
                    NULL
                ) as LastFailedAttempt
            FROM Tbl_900_Kullanicilar
            WHERE {where_clause}
            ORDER BY KayitTarihi DESC
            LIMIT %s OFFSET %s
            """
            select_params = params + [per_page, offset]
            cursor.execute(query, select_params)
            locked_accounts = cursor.fetchall()

            # Yetki bazlı açma izni
            for account in locked_accounts:
                account['can_unlock'] = False
                if yetki_kodu == 'SA':
                    account['can_unlock'] = True
                elif yetki_kodu == 'ADMIN':
                    account['can_unlock'] = (account['YetkiKodu'] == 'USER' or account['KullaniciID'] == user_id)
                elif user_id == account['KullaniciID']:
                    account['can_unlock'] = True
                
                # Kilit süresi dolmuş mu kontrolü
                account['is_expired'] = False
                if account['KilitBitisTarihi']:
                    try:
                        from datetime import datetime
                        bitis_tarihi = datetime.strptime(str(account['KilitBitisTarihi']), '%Y-%m-%d %H:%M:%S')
                        account['is_expired'] = bitis_tarihi < datetime.now()
                    except:
                        pass

            
            cursor.close()
            conn.close()
            
            return {
                'locked_accounts': locked_accounts,
                'total': total,
                'page': page,
                'total_pages': total_pages
            }
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return {'locked_accounts': [], 'total': 0, 'page': page, 'total_pages': 0}
    
    @staticmethod
    def unlock_account(user_id):
        """
        Kilitli bir hesabı açar (Aktifmi = 1 yapar).
        
        Args:
            user_id (int): Açılacak kullanıcı ID'si
            
        Returns:
            dict: İşlem sonucu (success, message)
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Hesabı aktif yap
            query = """
            UPDATE Tbl_900_Kullanicilar 
            SET Aktifmi = 1 
            WHERE User_Id = %s
            """
            cursor.execute(query, (user_id,))
            conn.commit()
            
            cursor.close()
            conn.close()
            
            return {'success': True, 'message': 'Hesap başarıyla açıldı'}
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return {'success': False, 'message': f'Hata: {str(err)}'}
    
    @staticmethod
    def lock_account(user_id, reason=""):
        """
        Bir hesabı kilitler (Aktifmi = 0 yapar).
        
        Args:
            user_id (int): Kilitlenecek kullanıcı ID'si
            reason (str): Kilit nedeni
            
        Returns:
            dict: İşlem sonucu (success, message)
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Hesabı pasif yap
            query = """
            UPDATE Tbl_900_Kullanicilar 
            SET Aktifmi = 0 
            WHERE User_Id = %s
            """
            cursor.execute(query, (user_id,))
            conn.commit()
            
            cursor.close()
            conn.close()
            
            return {'success': True, 'message': 'Hesap başarıyla kilitlendi'}
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return {'success': False, 'message': f'Hata: {str(err)}'}
    
    @staticmethod
    def get_failed_login_attempts(user_id, hours=24):
        """
        Belirli bir kullanıcının son X saatteki başarısız giriş denemelerini getirir.
        
        Args:
            user_id (int): Kullanıcı ID'si
            hours (int): Kaç saatlik geçmiş verisi alınacak
            
        Returns:
            list: Başarısız giriş denemeleri
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Zaman aralığını hesapla
            time_limit = datetime.now() - timedelta(hours=hours)
            
            # Başarısız giriş denemelerini getir
            query = """
            SELECT 
                LogID,
                UserID,
                IslemTipi,
                Basarili,
                KayitTarihi,
                IP
            FROM Tbl_900_Log
            WHERE UserID = %s 
            AND Basarili = 0 
            AND IslemTipi = 'Giriş'
            AND KayitTarihi >= %s
            ORDER BY KayitTarihi DESC
            """
            cursor.execute(query, (user_id, time_limit))
            attempts = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return attempts
        except mysql.connector.Error as err:
            print(f"Veritabanı hatası: {err}")
            return []

# Servis örneği
locked_accounts_service = LockedAccountsService()
