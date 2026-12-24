"""Read-only viewer for data-change audit records."""

from __future__ import annotations

from database import get_db_connection


class DataAuditService:
    @staticmethod
    def get_logs(limit=50, offset=0, filters=None):
        filters = filters or {}
        conn = get_db_connection()
        if not conn:
            return {"logs": [], "total": 0}
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            where = ["1=1"]
            params = []
            if filters.get("user_id"):
                where.append("a.UserID = %s")
                params.append(filters["user_id"])
            if filters.get("table_name"):
                where.append("a.TabloAdi LIKE %s")
                params.append(f"%{filters['table_name']}%")
            if filters.get("operation"):
                where.append("a.IslemTipi = %s")
                params.append(filters["operation"])
            if filters.get("date_from"):
                where.append("DATE(a.KayitTarihi) >= %s")
                params.append(filters["date_from"])
            if filters.get("date_to"):
                where.append("DATE(a.KayitTarihi) <= %s")
                params.append(filters["date_to"])
            where_sql = " AND ".join(where)

            cursor.execute(
                f"SELECT COUNT(*) AS total FROM Tbl_900_AuditLog a WHERE {where_sql}",
                tuple(params),
            )
            total = int((cursor.fetchone() or {}).get("total") or 0)

            cursor.execute(
                f"""
                SELECT a.AuditID, a.TabloAdi, a.KayitID, a.IslemTipi,
                       a.Aciklama, a.UserID, a.DepartmanID, a.IP,
                       a.SessionID, a.KayitTarihi,
                       COALESCE(u.AdSoyad, u.KullaniciAdi, 'Bilinmeyen') AS KullaniciAdi
                FROM Tbl_900_AuditLog a
                LEFT JOIN Tbl_900_Kullanicilar u ON u.User_Id = a.UserID
                WHERE {where_sql}
                ORDER BY a.KayitTarihi DESC, a.AuditID DESC
                LIMIT %s OFFSET %s
                """,
                tuple(params) + (int(limit), int(offset)),
            )
            return {"logs": cursor.fetchall(), "total": total}
        except Exception:
            return {"logs": [], "total": 0}
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
