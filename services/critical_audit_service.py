"""High-risk operation audit and approval records."""

from __future__ import annotations

import json
from datetime import datetime

from flask import request, session

from database import get_db_connection


def _json(value):
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, default=str)


def start_critical_action(
    action_code: str,
    action_name: str,
    *,
    risk_level: str = "YUKSEK",
    target_user_id=None,
    target_type=None,
    target_id=None,
    before=None,
    after=None,
    requester_id=None,
):
    """Create a pending critical audit row before the risky mutation.

    A missing audit table or DB connection is a hard failure: critical changes
    must not proceed without a durable audit trail.
    """
    requester_id = requester_id or session.get("user_id") or session.get("User_Id")
    if not requester_id:
        raise RuntimeError("Kritik işlem için oturum kullanıcısı bulunamadı.")
    conn = get_db_connection()
    if not conn:
        raise RuntimeError("Kritik işlem audit bağlantısı kurulamadı.")
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO Tbl_900_KritikIslemLog
                (IslemKodu, IslemAdi, RiskSeviyesi, Durum,
                 TalepEdenUserID, HedefUserID, HedefTipi, HedefID,
                 EskiDegerlerJSON, YeniDegerlerJSON, IPAdres, SessionID)
            VALUES (%s, %s, %s, 'BEKLIYOR', %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                str(action_code)[:80], str(action_name)[:150], str(risk_level)[:20],
                int(requester_id), target_user_id, str(target_type)[:60] if target_type else None,
                str(target_id)[:100] if target_id is not None else None,
                _json(before), _json(after), request.remote_addr,
                session.get("session_id"),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def finish_critical_action(log_id, status: str, *, approver_id=None, note=None, after=None):
    """Close a pending critical audit row with its immutable outcome."""
    if not log_id:
        raise RuntimeError("Kritik işlem audit kaydı bulunamadı.")
    conn = get_db_connection()
    if not conn:
        raise RuntimeError("Kritik işlem audit bağlantısı kurulamadı.")
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE Tbl_900_KritikIslemLog
            SET Durum=%s,
                OnaylayanUserID=%s,
                OnayNotu=%s,
                YeniDegerlerJSON=COALESCE(%s, YeniDegerlerJSON),
                SonucTarihi=%s
            WHERE KritikLogID=%s
            """,
            (
                str(status)[:20], approver_id, str(note)[:1000] if note else None,
                _json(after), datetime.now(), int(log_id),
            ),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def get_critical_actions(limit=100, offset=0):
    """Read critical audit rows for the SA dashboard."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.*, COALESCE(u.AdSoyad, u.KullaniciAdi, 'Bilinmeyen') AS TalepEdenAdi,
                   COALESCE(a.AdSoyad, a.KullaniciAdi, '-') AS OnaylayanAdi
            FROM Tbl_900_KritikIslemLog c
            LEFT JOIN Tbl_900_Kullanicilar u ON u.User_Id=c.TalepEdenUserID
            LEFT JOIN Tbl_900_Kullanicilar a ON a.User_Id=c.OnaylayanUserID
            ORDER BY c.TalepTarihi DESC, c.KritikLogID DESC
            LIMIT %s OFFSET %s
            """,
            (int(limit), int(offset)),
        )
        return cursor.fetchall()
    except Exception:
        return []
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
