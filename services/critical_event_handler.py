# ==================================================
# services/critical_event_handler.py
# ==================================================
# AMAC   : Tbl_900_Log'dan Kritik log'ları oku ve
#          Tbl_900_CriticalEvent'e event oluştur
# NOT    : Audit işlemi sırasında veya batch olarak çalışır
# ==================================================

from adminpanel.services.critical_event_service import CriticalEventService
from database import get_db_connection
from mysql.connector import Error


def process_critical_logs():
    """
    Kritik log'ları tarayıp CriticalEvent oluşturmayan log'ları işler.
    Batch olarak veya scheduled görev olarak çalışabilir.
    
    Returns:
        dict: {'processed': sayı, 'failed': sayı, 'skipped': sayı}
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return {'processed': 0, 'failed': 0, 'skipped': 0}
        
        cursor = conn.cursor(dictionary=True)
        
        # Kritik=1 ama henüz event oluşturulmamış log'ları bul
        query = """
            SELECT l.LogID, l.ModulAdi, l.IslemTipi
            FROM Tbl_900_Log l
            WHERE l.Kritik = 1
              AND l.LogID NOT IN (SELECT DISTINCT LogID FROM Tbl_900_CriticalEvent)
        """
        cursor.execute(query)
        critical_logs = cursor.fetchall()
        cursor.close()
        
        processed = 0
        failed = 0
        
        for log in critical_logs:
            log_id = log['LogID']
            modul = log['ModulAdi']
            islem = log['IslemTipi']
            
            # Event tipi belirle
            if islem == "Silme":
                event_tipi = "Veri Silme"
            elif islem == "Yetkisiz":
                event_tipi = "Yetkisiz Erişim"
            elif islem == "Hata" or islem == "Başarısız":
                event_tipi = "Hatalı Giriş"
            else:
                event_tipi = "Sistem Hatası"
            
            # Event oluştur
            success = CriticalEventService.create_critical_event_from_log(log_id, event_tipi)
            if success:
                processed += 1
            else:
                failed += 1
        
        return {
            'processed': processed,
            'failed': failed,
            'skipped': max(0, len(critical_logs) - processed - failed)
        }
    
    except Error as e:
        print(f"[CRITICAL_EVENT_HANDLER] HATA: {e}")
        return {'processed': 0, 'failed': 0, 'skipped': 0}
    finally:
        if conn and conn.is_connected():
            conn.close()
