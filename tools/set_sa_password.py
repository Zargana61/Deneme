#!/usr/bin/env python3
"""Set a SA password without exposing the plaintext password in SQL or shell history."""

import argparse
import getpass
import os
import re
import sys

import mysql.connector
from werkzeug.security import generate_password_hash


PASSWORD_MIN_LENGTH = 16
SPECIAL_RE = re.compile(r"[^A-Za-z0-9]")


def validate_password(password: str) -> list[str]:
    errors = []
    if len(password) < PASSWORD_MIN_LENGTH:
        errors.append(f"Parola en az {PASSWORD_MIN_LENGTH} karakter olmalı.")
    if not re.search(r"[A-Z]", password):
        errors.append("En az bir büyük harf içermeli.")
    if not re.search(r"[a-z]", password):
        errors.append("En az bir küçük harf içermeli.")
    if not re.search(r"[0-9]", password):
        errors.append("En az bir rakam içermeli.")
    if not SPECIAL_RE.search(password):
        errors.append("En az bir özel karakter içermeli.")
    return errors


def db_config():
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "parazit_erp"),
    }


def set_sa_password(username: str, new_password: str) -> int:
    config = db_config()
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT User_Id, KullaniciAdi, YetkiKodu, Aktifmi "
            "FROM Tbl_900_Kullanicilar WHERE KullaniciAdi = %s LIMIT 1",
            (username,),
        )
        user = cursor.fetchone()
        if not user:
            raise RuntimeError(f"Kullanıcı bulunamadı: {username}")
        if not user.get("Aktifmi", 1):
            raise RuntimeError("Kullanıcı pasif durumda; önce hesabı aktifleştirin.")

        password_hash = generate_password_hash(new_password, method="scrypt")
        cursor.execute(
            "UPDATE Tbl_900_Kullanicilar "
            "SET Sifre = %s, YetkiKodu = 'SA', BasarisizGirisSayisi = 0, "
            "KilitBitisTarihi = NULL "
            "WHERE User_Id = %s",
            (password_hash, user["User_Id"]),
        )

        cursor.execute(
            "SELECT COUNT(*) AS adet FROM information_schema.tables "
            "WHERE table_schema = DATABASE() AND table_name = 'Tbl_900_KullaniciRol'"
        )
        has_role_table = cursor.fetchone()["adet"] > 0
        if has_role_table:
            cursor.execute(
                "INSERT INTO Tbl_900_KullaniciRol "
                "(User_Id, RolKodu, BirincilMi, AktifMi) VALUES (%s, 'SA', 1, 1) "
                "ON DUPLICATE KEY UPDATE RolKodu='SA', BirincilMi=1, AktifMi=1",
                (user["User_Id"],),
            )
        conn.commit()
        return int(user["User_Id"])
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="SA hesabı için güvenli parola güncelleme")
    parser.add_argument("--username", default="sa", help="SA yapılacak kullanıcı adı (varsayılan: sa)")
    args = parser.parse_args()

    first = getpass.getpass("Yeni SA parolası: ")
    second = getpass.getpass("Yeni SA parolası (tekrar): ")
    if first != second:
        print("HATA: Parolalar aynı değil.", file=sys.stderr)
        return 2
    errors = validate_password(first)
    if errors:
        print("HATA: Parola güvenlik koşullarını karşılamıyor:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 2

    try:
        user_id = set_sa_password(args.username, first)
    except Exception as exc:
        print(f"HATA: SA parolası güncellenemedi: {exc}", file=sys.stderr)
        return 1

    print(f"Başarılı: User_Id={user_id} hesabı SA rolüne alındı ve parolası güncellendi.")
    print("Parola düz metin olarak kaydedilmedi veya ekrana yazdırılmadı.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
