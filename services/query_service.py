"""
ERP GLOBAL QUERY SERVICE
---------------------------------------
✔ Aktif kayıt filtreleme
✔ Tenant + Departman Row Security
✔ Parametrik güvenli yapı
"""

from flask import session
from database import get_db_connection


# --------------------------------------------------
# 1️⃣ Güvenli Aktif Kayıt Getirici
# --------------------------------------------------
def get_active_records(table_name, allowed_tables):
    """
    Sadece izin verilen tablolar için çalışır.
    SQL injection riskini azaltır.
    """

    if table_name not in allowed_tables:
        raise Exception("Geçersiz tablo adı.")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = f"""
        SELECT *
        FROM {table_name}
        WHERE Aktifmi = 1
    """

    query, params = apply_row_security(query)

    cursor.execute(query, params)
    records = cursor.fetchall()

    cursor.close()
    conn.close()

    return records


# --------------------------------------------------
# 2️⃣ Row Level Security (Tenant + Departman)
# --------------------------------------------------
def apply_row_security(base_query):
    """
    Query'ye Tenant ve Departman filtresi ekler.
    Parametrik güvenli versiyon.
    """

    tenant_id = session.get("tenant_id")
    departman_id = session.get("departman_id")

    params = []

    if tenant_id:
        base_query += " AND TenantID = %s"
        params.append(tenant_id)

    if departman_id:
        base_query += " AND DepartmanID = %s"
        params.append(departman_id)

    return base_query, params
