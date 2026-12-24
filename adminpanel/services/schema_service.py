"""Read-only database schema health information for the admin panel."""

from __future__ import annotations

from database import get_db_connection


def get_table_status() -> list[dict]:
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT TABLE_NAME AS table_name,
                   TABLE_ROWS AS row_count,
                   (DATA_LENGTH + INDEX_LENGTH) AS size_bytes,
                   ENGINE AS engine,
                   TABLE_COLLATION AS collation_name
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = DATABASE()
            ORDER BY TABLE_NAME
            """
        )
        rows = cursor.fetchall()
        for row in rows:
            size_bytes = int(row.get("size_bytes") or 0)
            value = float(size_bytes)
            unit = "B"
            for candidate in ("B", "KB", "MB", "GB"):
                unit = candidate
                if value < 1024 or candidate == "GB":
                    break
                value /= 1024
            row["size"] = f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
            row["status"] = "OK" if row.get("engine") else "Kontrol gerekli"
        return rows
    except Exception:
        return []
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
