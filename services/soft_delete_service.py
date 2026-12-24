"""
ERP Soft Delete Core Servisi
Tüm Tbl_900_ tabloları için merkezi soft delete yönetimi sağlar.
"""

from database import get_db_connection
from flask import current_app


def soft_delete(table_name, id_field, record_id, silme_tarihi_field="SilmeTarihi"):
    """
    Kayıtları fiziksel silmez.
    Aktifmi = 0 yapar.
    İşlem güvenli şekilde commit/rollback içerir.
    """

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        query = f"""
            UPDATE {table_name}
            SET
                Aktifmi = 0,
                {silme_tarihi_field} = NOW()
            WHERE {id_field} = %s
        """

        cursor.execute(query, (record_id,))
        conn.commit()

    except Exception as e:
        conn.rollback()
        current_app.logger.error(f"Soft delete error: {e}")
        raise

    finally:
        cursor.close()
        conn.close()


def restore_record(table_name, id_field, record_id, silme_tarihi_field="SilmeTarihi"):
    """
    Pasif kaydı tekrar aktif yapar.
    """

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        query = f"""
            UPDATE {table_name}
            SET
                Aktifmi = 1,
                {silme_tarihi_field} = NULL
            WHERE {id_field} = %s
        """

        cursor.execute(query, (record_id,))
        conn.commit()

    except Exception as e:
        conn.rollback()
        current_app.logger.error(f"Restore error: {e}")
        raise

    finally:
        cursor.close()
        conn.close()
