#!/usr/bin/env python3
"""Small seed helper to populate basic textile helper data if missing.
Run: venv/bin/python tools/seed_stok_helpers.py
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from database import get_db_connection

DEFAULT_BEDEN_GRUP = [
    ("BG-STD", "Standart Bedenler"),
    ("BG-KIDS", "Çocuk Bedenleri"),
]

DEFAULT_BEDENLER = [
    ("XS", "XS", "BG-STD", 10),
    ("S", "S", "BG-STD", 20),
    ("M", "M", "BG-STD", 30),
    ("L", "L", "BG-STD", 40),
    ("XL", "XL", "BG-STD", 50),
]

DEFAULT_RENKLER = [
    ("RN-BLK", "Siyah"),
    ("RN-WHT", "Beyaz"),
    ("RN-RED", "Kırmızı"),
]


def _close(cursor, conn):
    if cursor:
        try:
            cursor.close()
        except Exception:
            pass
    if conn:
        try:
            conn.close()
        except Exception:
            pass


def main():
    conn = get_db_connection()
    if not conn:
        print('DB bağlantısı yok; önce DB ayarlarını kontrol edin.')
        return

    cursor = conn.cursor()
    try:
        # Beden grupları
        cursor.execute("SELECT COUNT(1) FROM Tbl_202_BedenGruplari")
        if cursor.fetchone()[0] == 0:
            print('Beden grupları yok, seed ekleniyor...')
            for kod, ad in DEFAULT_BEDEN_GRUP:
                cursor.execute("INSERT INTO Tbl_202_BedenGruplari (BedenGrupKodu, BedenGrupAdi) VALUES (%s,%s)", (kod, ad))
        else:
            print('Beden grupları mevcut, atlanıyor.')

        # Bedenler (var ise kontrol edilecek)
        cursor.execute("SELECT COUNT(1) FROM Tbl_202_Bedenler")
        if cursor.fetchone()[0] == 0:
            print('Bedenler yok, seed ekleniyor...')
            # map group code to id
            cursor.execute("SELECT BedenGrupID, BedenGrupKodu FROM Tbl_202_BedenGruplari")
            grp_map = {r[1]: r[0] for r in cursor.fetchall()}
            for kod, adi, grp_kod, sira in DEFAULT_BEDENLER:
                gid = grp_map.get(grp_kod)
                cursor.execute("INSERT INTO Tbl_202_Bedenler (BedenKodu, BedenAdi, BedenGrupID, SiraNo) VALUES (%s,%s,%s,%s)", (kod, adi, gid, sira))
        else:
            print('Bedenler mevcut, atlanıyor.')

        # Renkler
        cursor.execute("SELECT COUNT(1) FROM Tbl_202_Renkler")
        if cursor.fetchone()[0] == 0:
            print('Renkler yok, seed ekleniyor...')
            for kod, adi in DEFAULT_RENKLER:
                cursor.execute("INSERT INTO Tbl_202_Renkler (RenkKodu, RenkAdi) VALUES (%s,%s)", (kod, adi))
        else:
            print('Renkler mevcut, atlanıyor.')

        conn.commit()
        print('Seed tamamlandi.')
    except Exception as e:
        print('Seed hatası:', e)
        conn.rollback()
    finally:
        _close(cursor, conn)


if __name__ == '__main__':
    main()
