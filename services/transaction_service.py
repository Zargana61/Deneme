"""
GLOBAL TRANSACTION DECORATOR

Fonksiyonları otomatik transaction içine alır.
Hata olursa rollback yapar.
"""

from functools import wraps
from database import get_db_connection


def transactional(func):
    """
    Fonksiyonu transaction içine alır.
    """

    @wraps(func)
    def wrapper(*args, **kwargs):

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # Fonksiyona connection ve cursor enjekte edilir
            result = func(conn, cursor, *args, **kwargs)

            conn.commit()
            return result

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            cursor.close()
            conn.close()

    return wrapper
