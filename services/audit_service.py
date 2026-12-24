"""
ERP GENEL AUDIT SERVICE
Tüm veri değişikliklerini loglar.
"""

from flask import session, request
from database import get_db_connection


def log_audit(
    tablo_adi,
    islem_tipi,
    kayit_id=None,
    aciklama=None,
    modul=None  # sadece sistem içinde kullanılır, DB’ye yazılmaz
):
    conn = get_db_connection()
    if not conn:
        print("AUDIT LOG: veritabanı bağlantısı kurulamadı, log atlanıyor")
        return

    cursor = conn.cursor()

    try:
        # Modül bilgisi açıklamaya prefix olarak eklenir
        if modul:
            aciklama_full = f"[{modul}] {aciklama}" if aciklama else f"[{modul}]"
        else:
            aciklama_full = aciklama

        query = """
            INSERT INTO Tbl_900_AuditLog
            (
                TabloAdi,
                KayitID,
                IslemTipi,
                Aciklama,
                UserID,
                DepartmanID,
                IP,
                SessionID
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        cursor.execute(query, (
            tablo_adi,
            kayit_id,
            islem_tipi,
            aciklama_full,
            session.get("user_id"),
            session.get("departman_id"),
            request.remote_addr,
            session.get("session_id")
        ))

        conn.commit()

    except Exception as e:
        conn.rollback()
        print("AUDIT LOG HATA:", e)
        raise

    finally:
        cursor.close()
        conn.close()
