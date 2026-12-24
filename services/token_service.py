"""
API TOKEN KONTROL SERVISI
"""

from flask import request, abort
from database import get_db_connection


def token_required(func):

    def wrapper(*args, **kwargs):

        token = request.headers.get("X-API-TOKEN")

        if not token:
            abort(401)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM Tbl_900_ApiToken
            WHERE Token = %s
            AND Aktifmi = 1
        """, (token,))

        result = cursor.fetchone()

        cursor.close()
        conn.close()

        if not result:
            abort(401)

        return func(*args, **kwargs)

    return wrapper
