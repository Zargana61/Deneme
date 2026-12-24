# ==================================================
# adminpanel/services/critical_event_service.py
# ==================================================
# AMAC   : Tbl_900_CriticalEvent tablosundan kritik olayları
#           çeker ve SA tarafından işleme alınmasını sağlar.
# ==================================================

from database import get_db_connection
from mysql.connector import Error
from datetime import datetime

class CriticalEventService:
    """Kritik olay işlemleri için servis sınıfı."""
    
    @staticmethod
    def get_critical_events(limit=100, offset=0, filters=None, current_user=None):
        """
        Kritik olayları (Tbl_900_CriticalEvent) sayfalı olarak çeker.
        Kullanıcı rolüne göre görünürlük kontrolü yapar.
        
        Rol Tanımları:
        - SA: Tüm kritik olayları görebilir (YetkiKodu boş veya 'SA')
        - ADMIN: Sadece kendi departmanı ve kendi işlemlerini görebilir
        - Diğer kullanıcılar: Sadece kendi işlemlerini görebilir
        
        Args:
            limit: Kaç kayıt çekileceği
            offset: Kaç kayıttan sonra başlanacağı
            filters: Filtre şartları (dict)
                - incelendi: İncelendi durumu (1/0)
                - event_tipi: Olay tipi
                - tarih_baslangic: Başlangıç tarihi
                - tarih_bitis: Bitiş tarihi
            current_user: Mevcut kullanıcı bilgisi (dict)
                - user_id: Kullanıcı ID'si
                - yetki_kodu: Rol (SA, ADMIN, USER, MANAGER)
                - departman_id: Departman ID'si
        
        Returns:
            dict: {'events': [olay kayıtları], 'total': toplam kayıt sayısı}
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return {'events': [], 'total': 0}
            
            cursor = conn.cursor(dictionary=True)
            
            where_clauses = []
            params = []
            
            # ======================================
            # YETKİ KONTROLÜ (ROL-BAZLI FILTRELEME)
            # ======================================
            if current_user:
                yetki_kodu = current_user.get('yetki_kodu', '')
                user_id = current_user.get('user_id')
                departman_id = current_user.get('departman_id')
                
                # SA veya empt YetkiKodu = tüm olayları görebilir
                if yetki_kodu and yetki_kodu not in ['SA']:
                    # ADMIN: USER rolündeki kullanıcıların işlemleri + kendi işlemleri
                    if yetki_kodu == 'ADMIN':
                        where_clauses.append("""
                            (l.UserID = %s OR 
                             (l.UserID IN (SELECT User_Id FROM Tbl_900_Kullanicilar WHERE YetkiKodu = 'USER')))
                        """)
                        params.append(user_id)
                    else:
                        # Diğer kullanıcılar: Sadece kendi işlemleri
                        where_clauses.append("l.UserID = %s")
                        params.append(user_id)
            
            # ======================================
            # KULLANICI FİLTRELERİ
            # ======================================
            if filters:
                if filters.get('incelendi') is not None:
                    where_clauses.append("SAIncelendi = %s")
                    params.append(filters['incelendi'])
                
                if filters.get('event_tipi'):
                    where_clauses.append("EventTipi = %s")
                    params.append(filters['event_tipi'])
                
                if filters.get('tarih_baslangic'):
                    where_clauses.append("DATE(ce.KayitTarihi) >= %s")
                    params.append(filters['tarih_baslangic'])
                
                if filters.get('tarih_bitis'):
                    where_clauses.append("DATE(ce.KayitTarihi) <= %s")
                    params.append(filters['tarih_bitis'])
            
            where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
            
            # ======================================
            # TOPLAM KAYIT SAYISI
            # ======================================
            count_sql = f"""
                SELECT COUNT(*) as total 
                FROM Tbl_900_CriticalEvent ce
                LEFT JOIN Tbl_900_Log l ON ce.LogID = l.LogID
                WHERE {where_sql}
            """
            cursor.execute(count_sql, params)
            total = cursor.fetchone()['total']
            
            # ======================================
            # SAYFALANMIŞ VERİ
            # ======================================
            sql = f"""
                SELECT 
                    ce.EventID,
                    ce.LogID,
                    ce.EventTipi,
                    ce.SAIncelendi,
                    ce.SAIslem,
                    ce.KayitTarihi,
                    CONCAT(l.ModulAdi, ' - ', l.IslemTipi) as LogBilgisi,
                    COALESCE(k.AdSoyad, 'Bilinmeyen') as KullaniciAdi,
                    l.IP as IPAdresi
                FROM Tbl_900_CriticalEvent ce
                LEFT JOIN Tbl_900_Log l ON ce.LogID = l.LogID
                LEFT JOIN Tbl_900_Kullanicilar k ON l.UserID = k.User_Id
                WHERE {where_sql}
                ORDER BY ce.KayitTarihi DESC
                LIMIT %s OFFSET %s
            """
            params.extend([limit, offset])
            cursor.execute(sql, params)
            events = cursor.fetchall()
            cursor.close()
            
            return {'events': events, 'total': total}
        
        except Error as e:
            print(f"[CRITICAL_EVENT_SERVICE] SQL HATASI: {e}")
            return {'events': [], 'total': 0}
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def mark_event_as_reviewed(event_id, sa_islem=None):
        """
        Kritik olayı incelendi olarak işaretler.
        
        Args:
            event_id: Olay ID'si
            sa_islem: SA'nın yapacağı işlem (not, açıklama vb.)
        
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
                UPDATE Tbl_900_CriticalEvent
                SET SAIncelendi = 1, SAIslem = %s
                WHERE EventID = %s
            """
            cursor.execute(sql, (sa_islem, event_id))
            conn.commit()
            cursor.close()
            
            return cursor.rowcount > 0
        
        except Error as e:
            print(f"[CRITICAL_EVENT_SERVICE] UPDATE HATASI: {e}")
            return False
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def get_unreviewed_count(current_user=None):
        """
        İncelenmemiş kritik olayların sayısını döndürür.
        Kullanıcı rolüne göre görünürlük kontrolü yapar.
        
        Args:
            current_user: Mevcut kullanıcı bilgisi (dict)
                - user_id: Kullanıcı ID'si
                - yetki_kodu: Rol (SA, ADMIN, USER, MANAGER)
                - departman_id: Departman ID'si
        
        Returns:
            int: İncelenmemiş olay sayısı
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return 0
            
            cursor = conn.cursor(dictionary=True)
            
            where_sql = "SAIncelendi = 0"
            params = []
            
            # ======================================
            # YETKİ KONTROLÜ (ROL-BAZLI FILTRELEME)
            # ======================================
            if current_user:
                yetki_kodu = current_user.get('yetki_kodu', '')
                user_id = current_user.get('user_id')
                departman_id = current_user.get('departman_id')
                
                # SA veya empty YetkiKodu = tüm olayları görebilir
                if yetki_kodu and yetki_kodu not in ['SA']:
                    # ADMIN: USER rolündeki kullanıcıların işlemleri + kendi işlemleri
                    if yetki_kodu == 'ADMIN':
                        where_sql += """ AND (
                            l.UserID = %s OR 
                            (l.UserID IN (SELECT User_Id FROM Tbl_900_Kullanicilar WHERE YetkiKodu = 'USER'))
                        )"""
                        params.append(user_id)
                    else:
                        # Diğer kullanıcılar: Sadece kendi işlemleri
                        where_sql += " AND l.UserID = %s"
                        params.append(user_id)
            
            query = f"""
                SELECT COUNT(*) as total 
                FROM Tbl_900_CriticalEvent ce
                LEFT JOIN Tbl_900_Log l ON ce.LogID = l.LogID
                WHERE {where_sql}
            """
            cursor.execute(query, params)
            result = cursor.fetchone()
            cursor.close()
            
            return result['total'] if result else 0
        
        except Error as e:
            print(f"[CRITICAL_EVENT_SERVICE] COUNT HATASI: {e}")
            return 0
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def create_critical_event_from_log(log_id, event_tipi):
        """
        Kritik log kaydından Tbl_900_CriticalEvent'e event oluşturur.
        Aynı LogID'ye sahip event zaten varsa tekrar oluşturmaz.
        
        Args:
            log_id: Tbl_900_Log'daki LogID
            event_tipi: Olay tipi (Hatalı Giriş, Yetkisiz Erişim, Veri Silme, etc.)
        
        Returns:
            bool: Başarı durumu
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return False
            
            cursor = conn.cursor(dictionary=True)
            
            # Kontrolü: Aynı LogID'ye sahip event zaten var mı?
            check_sql = "SELECT EventID FROM Tbl_900_CriticalEvent WHERE LogID = %s"
            cursor.execute(check_sql, (log_id,))
            existing = cursor.fetchone()
            
            if existing:
                # Event zaten var, tekrar oluşturma
                cursor.close()
                return True
            
            # Log kaydının tarih bilgisini al
            log_sql = "SELECT KayitTarihi FROM Tbl_900_Log WHERE LogID = %s"
            cursor.execute(log_sql, (log_id,))
            log_record = cursor.fetchone()
            
            if not log_record:
                cursor.close()
                return False
            
            # Event oluştur
            insert_sql = """
                INSERT INTO Tbl_900_CriticalEvent (LogID, EventTipi, SAIncelendi, KayitTarihi)
                VALUES (%s, %s, 0, %s)
            """
            cursor.execute(insert_sql, (log_id, event_tipi, log_record['KayitTarihi']))
            conn.commit()
            success = cursor.rowcount > 0
            cursor.close()
            
            return success
        
        except Error as e:
            print(f"[CRITICAL_EVENT_SERVICE] CREATE HATASI: {e}")
            return False
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    @staticmethod
    def get_event_details(event_id, current_user=None):
        """
        Belirli bir kritik olayın detaylarını döndürür.
        Kullanıcı rolüne göre görünürlük kontrolü yapar.
        
        Args:
            event_id: Olay ID'si
            current_user: Mevcut kullanıcı bilgisi (dict)
                - user_id: Kullanıcı ID'si
                - yetki_kodu: Rol (SA, ADMIN, USER, MANAGER)
                - departman_id: Departman ID'si
        
        Returns:
            dict: Olay detayları veya None
        """
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                return None
            
            cursor = conn.cursor(dictionary=True)
            
            # ======================================
            # ANA SORGU: OLAY DETAYLARI
            # ======================================
            query = """
                SELECT 
                    ce.EventID,
                    ce.EventTipi,
                    ce.SAIncelendi,
                    ce.SAIslem,
                    ce.KayitTarihi as EventKayitTarihi,
                    l.LogID,
                    l.ModulAdi,
                    l.IslemTipi,
                    l.Basarili,
                    l.Kritik,
                    l.IP,
                    l.SessionID,
                    l.KayitTarihi as LogKayitTarihi,
                    COALESCE(k.AdSoyad, 'Bilinmeyen') as KullaniciAdi,
                    k.User_Id,
                    k.YetkiKodu
                FROM Tbl_900_CriticalEvent ce
                LEFT JOIN Tbl_900_Log l ON ce.LogID = l.LogID
                LEFT JOIN Tbl_900_Kullanicilar k ON l.UserID = k.User_Id
                WHERE ce.EventID = %s
            """
            
            cursor.execute(query, (event_id,))
            event = cursor.fetchone()
            
            if not event:
                cursor.close()
                return None
            
            # ======================================
            # YETKİ KONTROLÜ
            # ======================================
            if current_user:
                yetki_kodu = current_user.get('yetki_kodu', '')
                user_id = current_user.get('user_id')
                
                # SA veya empty YetkiKodu = tüm olayları görebilir
                if yetki_kodu and yetki_kodu not in ['SA']:
                    # ADMIN: USER rolündeki kullanıcıların işlemleri + kendi işlemleri
                    if yetki_kodu == 'ADMIN':
                        if event['YetkiKodu'] != 'USER' and event['User_Id'] != user_id:
                            cursor.close()
                            return None
                    else:
                        # Diğer kullanıcılar: Sadece kendi işlemleri
                        if event['User_Id'] != user_id:
                            cursor.close()
                            return None
            
            cursor.close()
            
            # ======================================
            # VERİ DÖNÜŞÜMÜ
            # ======================================
            return {
                'EventID': event['EventID'],
                'EventTipi': event['EventTipi'],
                'SAIncelendi': bool(event['SAIncelendi']),
                'SAIslem': event['SAIslem'] or '',
                'EventKayitTarihi': event['EventKayitTarihi'].strftime('%d.%m.%Y %H:%M:%S') if event['EventKayitTarihi'] else None,
                'LogID': event['LogID'],
                'ModulAdi': event['ModulAdi'] or '',
                'IslemTipi': event['IslemTipi'] or '',
                'LogBilgisi': f"{event['ModulAdi'] or ''} - {event['IslemTipi'] or ''}",
                'Basarili': bool(event['Basarili']) if event['Basarili'] is not None else None,
                'Kritik': bool(event['Kritik']) if event['Kritik'] is not None else None,
                'IP': event['IP'] or '',
                'SessionID': event['SessionID'] or '',
                'LogKayitTarihi': event['LogKayitTarihi'].strftime('%d.%m.%Y %H:%M:%S') if event['LogKayitTarihi'] else None,
                'KullaniciAdi': event['KullaniciAdi'],
                'UserID': event['User_Id'],
                'YetkiKodu': event['YetkiKodu'] or ''
            }
        
        except Error as e:
            print(f"[CRITICAL_EVENT_SERVICE] DETAIL HATASI: {e}")
            return None
        finally:
            if conn and conn.is_connected():
                conn.close()
