"""
Admin İşlem Log Servisi
"""

from flask import session, request
from database import get_db_connection


def log_admin_action(islem, aciklama=None):
    """
    Admin işlemlerini Tbl_901_AdminLog tablosuna kaydeder.
    """

    if "user_id" not in session:
        return

    user_id = session.get("user_id")
    adsoyad = session.get("adsoyad")
    yetki = session.get("yetki") or session.get("YetkiKodu")
    ip = request.remote_addr

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO Tbl_901_AdminLog
        (UserID, AdSoyad, YetkiKodu, Islem, Aciklama, IPAdres)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (user_id, adsoyad, yetki, islem, aciklama, ip))

    conn.commit()
    cursor.close()
    conn.close()
