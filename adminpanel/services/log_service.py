# ==================================================
# adminpanel/services/log_service.py
# ==================================================
# AMAC   : Tbl_900_Log ve Tbl_901_AdminLog tablolarından
#           log kayıtlarını çeker ve filtreleme işlemleri yapar.
# ==================================================

from database import get_db_connection
from mysql.connector import Error

class LogService:
    """Log tablosu işlemleri için servis sınıfı."""
    
    @staticmethod
    def get_system_logs(limit=100, offset=0, filters=None, current_user=None):
        """
        Sistem loglarını (Tbl_900_Log) sayfalı olarak çeker.
        Kullanıcı rolüne göre görünürlük kontrolü yapar.
        
        Rol Tanımları:
        - SA: Tüm logları görebilir
        - ADMIN: Sadece kendi departmanı ve kendi işlemlerini görebilir
        - Diğer kullanıcılar: Sadece kendi işlemlerini görebilir
        
        Args:
            limit: Kaç kayıt çekileceği
            offset: Kaç kayıttan sonra başlanacağı
            filters: Filtre şartları (dict)
                - user_id: Kullanıcı ID'si
                - modul: Modül adı
                - islem_tipi: İşlem tipi
                - basarili: Başarı durumu (1/0)
                - kritik: Kritik olay (1/0)
                - tarih_baslangic: Başlangıç tarihi
                - tarih_bitis: Bitiş tarihi
            current_user: Mevcut kullanıcı bilgisi (dict)
                - user_id: Kullanıcı ID'si
                - yetki_kodu: Rol (SA, ADMIN, USER, MANAGER)
                - departman_id: Departman ID'si
        
        Returns:
            dict: {
                'logs': [log kayıtları],
                'total': toplam kayıt sayısı
            }
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return {'logs': [], 'total': 0}
            
            cursor = conn.cursor(dictionary=True)
            
            # Temel sorgu
            where_clauses = []
            params = []
            
            # ======================================
            # YETKİ KONTROLÜ (ROL-BAZLI FILTRELEME)
            # ======================================
            if current_user:
                yetki_kodu = current_user.get('yetki_kodu', '')
                user_id = current_user.get('user_id')
                departman_id = current_user.get('departman_id')
                
                # SA veya empty YetkiKodu = tüm logları görebilir
                if yetki_kodu and yetki_kodu not in ['SA']:
                    # ADMIN: Kendi departmanı + kendi işlemleri
                    if yetki_kodu == 'ADMIN':
                        where_clauses.append("""
                            (UserID = %s OR 
                             (UserID IN (SELECT User_Id FROM Tbl_900_Kullanicilar WHERE DepartmanID = %s)))
                        """)
                        params.extend([user_id, departman_id])
                    else:
                        # Diğer kullanıcılar: Sadece kendi işlemleri
                        where_clauses.append("UserID = %s")
                        params.append(user_id)
            
            # ======================================
            # KULLANICI FİLTRELERİ
            # ======================================
            if filters:
                if filters.get('user_id'):
                    where_clauses.append("UserID = %s")
                    params.append(filters['user_id'])
                
                if filters.get('modul'):
                    where_clauses.append("ModulAdi LIKE %s")
                    params.append(f"%{filters['modul']}%")
                
                if filters.get('islem_tipi'):
                    where_clauses.append("IslemTipi = %s")
                    params.append(filters['islem_tipi'])
                
                if filters.get('basarili') is not None:
                    where_clauses.append("Basarili = %s")
                    params.append(filters['basarili'])
                
                if filters.get('kritik') is not None:
                    where_clauses.append("Kritik = %s")
                    params.append(filters['kritik'])
                
                if filters.get('tarih_baslangic'):
                    where_clauses.append("DATE(KayitTarihi) >= %s")
                    params.append(filters['tarih_baslangic'])
                
                if filters.get('tarih_bitis'):
                    where_clauses.append("DATE(KayitTarihi) <= %s")
                    params.append(filters['tarih_bitis'])
            
            where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
            
            # ======================================
            # TOPLAM KAYIT SAYISI
            # ======================================
            count_sql = f"SELECT COUNT(*) as total FROM Tbl_900_Log WHERE {where_sql}"
            cursor.execute(count_sql, params)
            total = cursor.fetchone()['total']
            
            # ======================================
            # SAYFALANMIŞ VERİ
            # ======================================
            sql = f"""
                SELECT l.LogID, l.UserID, l.DepartmanID, l.ModulAdi, l.IslemTipi, 
                       l.Basarili, l.Kritik, l.KayitTarihi, l.IP, l.SessionID,
                       COALESCE(k.AdSoyad, 'Bilinmeyen') as KullaniciAdi
                FROM Tbl_900_Log l
                LEFT JOIN Tbl_900_Kullanicilar k ON l.UserID = k.User_Id
                WHERE {where_sql}
                ORDER BY l.KayitTarihi DESC
                LIMIT %s OFFSET %s
            """
            params.extend([limit, offset])
            cursor.execute(sql, params)
            logs = cursor.fetchall()
            cursor.close()
            
            return {'logs': logs, 'total': total}
        
        except Error as e:
            print(f"[LOG_SERVICE] SQL HATASI: {e}")
            return {'logs': [], 'total': 0}
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def get_admin_logs(limit=100, offset=0, filters=None):
        """
        Admin loglarını (Tbl_901_AdminLog) sayfalı olarak çeker.
        
        Args:
            limit: Kaç kayıt çekileceği
            offset: Kaç kayıttan sonra başlanacağı
            filters: Filtre şartları (dict)
                - user_id: Kullanıcı ID'si
                - yetki_kodu: Yetki kodu (SA, ADMIN)
                - islem: İşlem
                - tarih_baslangic: Başlangıç tarihi
                - tarih_bitis: Bitiş tarihi
        
        Returns:
            dict: {
                'logs': [log kayıtları],
                'total': toplam kayıt sayısı
            }
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return {'logs': [], 'total': 0}
            
            cursor = conn.cursor(dictionary=True)
            
            where_clauses = []
            params = []
            
            if filters:
                if filters.get('user_id'):
                    where_clauses.append("UserID = %s")
                    params.append(filters['user_id'])
                
                if filters.get('yetki_kodu'):
                    where_clauses.append("YetkiKodu = %s")
                    params.append(filters['yetki_kodu'])
                
                if filters.get('islem'):
                    where_clauses.append("Islem LIKE %s")
                    params.append(f"%{filters['islem']}%")
                
                if filters.get('tarih_baslangic'):
                    where_clauses.append("DATE(Tarih) >= %s")
                    params.append(filters['tarih_baslangic'])
                
                if filters.get('tarih_bitis'):
                    where_clauses.append("DATE(Tarih) <= %s")
                    params.append(filters['tarih_bitis'])
            
            where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
            
            # Toplam sayı
            count_sql = f"SELECT COUNT(*) as total FROM Tbl_901_AdminLog WHERE {where_sql}"
            cursor.execute(count_sql, params)
            total = cursor.fetchone()['total']
            
            # Sayfalı veri
            sql = f"""
                SELECT LogID, UserID, AdSoyad, YetkiKodu, Islem, 
                       Aciklama, IPAdres, Tarih
                FROM Tbl_901_AdminLog
                WHERE {where_sql}
                ORDER BY Tarih DESC
                LIMIT %s OFFSET %s
            """
            params.extend([limit, offset])
            cursor.execute(sql, params)
            logs = cursor.fetchall()
            cursor.close()
            
            return {'logs': logs, 'total': total}
        
        except Error as e:
            print(f"[LOG_SERVICE] ADMIN LOG HATASI: {e}")
            return {'logs': [], 'total': 0}
        finally:
            if conn and conn.is_connected():
                conn.close()
