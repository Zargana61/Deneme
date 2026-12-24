"""
ERP BASE CRUD SERVİSİ
---------------------------------------
Tüm tablolar için standart veri işlemleri sağlar.

Özellikler:
- CREATE
- UPDATE
- SOFT DELETE
- RESTORE
- OTOMATİK AUDIT LOG
- Transaction güvenliği
"""

# --------------------------------------------------
# Gerekli importlar
# --------------------------------------------------

import re

from database import get_db_connection
from services.audit_service import log_audit


_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ORDER_BY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\s+(ASC|DESC))?$", re.IGNORECASE)


def _validate_identifier(value, label="SQL identifier"):
    if not isinstance(value, str) or not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError(f"Geçersiz {label}.")
    return value


def _validate_order_by(value):
    if not isinstance(value, str) or not _ORDER_BY_RE.fullmatch(value.strip()):
        raise ValueError("Geçersiz sıralama ifadesi.")
    return value.strip()


class BaseCRUD:

    def __init__(self, table_name, id_field, silme_tarihi_field=None):
        """
        Base CRUD constructor.

        :param table_name: İşlem yapılacak tablo
        :param id_field: Primary key alanı
        :param silme_tarihi_field: Soft delete tarih alanı (opsiyonel)
        """
        self.table_name = _validate_identifier(table_name, "tablo adı")
        self.id_field = _validate_identifier(id_field, "ID alanı")
        self.silme_tarihi_field = (
            _validate_identifier(silme_tarihi_field, "silme tarihi alanı")
            if silme_tarihi_field else None
        )



    # --------------------------------------------------
    # CREATE
    # --------------------------------------------------
    def create(self, data_dict):
        """
        Yeni kayıt oluşturur.
        data_dict -> {"AlanAdi": "Deger"}
        """

        if not isinstance(data_dict, dict) or not data_dict:
            raise ValueError("Kayıt alanları boş olamaz.")
        columns_list = [_validate_identifier(key, "kolon adı") for key in data_dict.keys()]

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # Alan adlarını ve değer placeholder'larını oluştur
            columns = ", ".join(columns_list)
            placeholders = ", ".join(["%s"] * len(data_dict))
            values = list(data_dict.values())

            query = f"""
                INSERT INTO {self.table_name}
                ({columns})
                VALUES ({placeholders})
            """

            cursor.execute(query, values)
            conn.commit()

            # Yeni oluşan ID'yi al
            new_id = cursor.lastrowid

            # ----------------------------
            # AUDIT LOG
            # ----------------------------
            log_audit(
                tablo_adi=self.table_name,
                islem_tipi="CREATE",
                kayit_id=new_id,
                aciklama="Yeni kayıt oluşturuldu."
            )

            return new_id

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            cursor.close()
            conn.close()

    # --------------------------------------------------
    # UPDATE
    # --------------------------------------------------
    def update(self, record_id, data_dict):
        """
        Kayıt günceller.
        """

        if not isinstance(data_dict, dict) or not data_dict:
            raise ValueError("Güncellenecek alanlar boş olamaz.")
        columns_list = [_validate_identifier(key, "kolon adı") for key in data_dict.keys()]

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            set_clause = ", ".join([f"{key} = %s" for key in columns_list])
            values = list(data_dict.values())
            values.append(record_id)

            query = f"""
                UPDATE {self.table_name}
                SET {set_clause}
                WHERE {self.id_field} = %s
            """

            cursor.execute(query, values)
            conn.commit()

            # ----------------------------
            # AUDIT LOG
            # ----------------------------
            log_audit(
                tablo_adi=self.table_name,
                islem_tipi="UPDATE",
                kayit_id=record_id,
                aciklama="Kayıt güncellendi."
            )

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            cursor.close()
            conn.close()

# --------------------------------------------------
# SOFT DELETE
# --------------------------------------------------
    def soft_delete(self, record_id):
        """
        Kaydı fiziksel silmez.
        Aktifmi = 0 yapar.
        Silme tarihi alanı varsa doldurur.
        """

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            if self.silme_tarihi_field:
                query = f"""
                    UPDATE {self.table_name}
                    SET Aktifmi = 0,
                        {self.silme_tarihi_field} = NOW()
                    WHERE {self.id_field} = %s
                """
            else:
                query = f"""
                    UPDATE {self.table_name}
                    SET Aktifmi = 0
                    WHERE {self.id_field} = %s
                """

            cursor.execute(query, (record_id,))
            conn.commit()

            # AUDIT LOG
            log_audit(
                tablo_adi=self.table_name,
                islem_tipi="SOFT_DELETE",
                kayit_id=record_id,
                aciklama="Kayıt pasife alındı."
            )

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            cursor.close()
            conn.close()



    # --------------------------------------------------
    # LİSTELEME
    # --------------------------------------------------
    def get_all(self, order_by=None):
        """
        Aktif kayıtları listeler (Aktifmi = 1).
        """
        return self._list_by_active(1, order_by)

    def get_passive(self, order_by=None):
        """
        Pasif kayıtları listeler (Aktifmi = 0).
        """
        return self._list_by_active(0, order_by)

    def _list_by_active(self, active_value, order_by=None):
        conn = get_db_connection()
        if not conn:
            return []
        cursor = conn.cursor(dictionary=True)
        try:
            query = f"SELECT * FROM {self.table_name} WHERE Aktifmi = %s"
            if order_by:
                query += f" ORDER BY {_validate_order_by(order_by)}"
            cursor.execute(query, (active_value,))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    # --------------------------------------------------
    # RESTORE
    # --------------------------------------------------
    def restore(self, record_id, silme_tarihi_field=None):
        """
        Pasif kaydı tekrar aktif yapar.
        """

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            if silme_tarihi_field:
                silme_tarihi_field = _validate_identifier(silme_tarihi_field, "silme tarihi alanı")
                query = f"""
                    UPDATE {self.table_name}
                    SET Aktifmi = 1,
                        {silme_tarihi_field} = NULL
                    WHERE {self.id_field} = %s
                """
            else:
                query = f"""
                    UPDATE {self.table_name}
                    SET Aktifmi = 1
                    WHERE {self.id_field} = %s
                """

            cursor.execute(query, (record_id,))
            conn.commit()

            # ----------------------------
            # AUDIT LOG
            # ----------------------------
            log_audit(
                tablo_adi=self.table_name,
                islem_tipi="RESTORE",
                kayit_id=record_id,
                aciklama="Kayıt tekrar aktif edildi."
            )

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            cursor.close()
            conn.close()

    # --------------------------------------------------
    # KULLANICI KILIT ACMA
    # --------------------------------------------------
    def unlock_user(self, record_id):
        """
        Kullanici kilidini manuel olarak acar.
        Basarisiz giris sayisini sifirlar.
        """

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(f"""
            UPDATE {self.table_name}
            SET BasarisizGirisSayisi = 0,
                KilitBitisTarihi = NULL
            WHERE {self.id_field} = %s
        """, (record_id,))

        conn.commit()
        cursor.close()
        conn.close()

        # Audit kaydi
        from services.audit_service import log_audit

        log_audit(
            islem_tipi="UNLOCK",
            tablo_adi=self.table_name,
            kayit_id=record_id,
            aciklama="Kilitli hesap manuel olarak acildi."
        )
