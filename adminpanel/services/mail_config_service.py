import ipaddress
import os
import re
import socket
from datetime import datetime

from database import get_db_connection
from mysql.connector import Error


ALLOWED_SECURITY_MODES = {"STARTTLS", "SSL", "NONE"}
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,253}[A-Za-z0-9]$")
ENV_KEYS = {
    "providerCode": "MAIL_PROVIDER",
    "host": "MAIL_SMTP_HOST",
    "port": "MAIL_SMTP_PORT",
    "username": "MAIL_SMTP_USERNAME",
    "password": "MAIL_SMTP_PASSWORD",
    "senderAddress": "MAIL_FROM",
    "securityMode": "MAIL_SMTP_SECURITY_MODE",
    "replyTo": "MAIL_REPLY_TO",
    "senderName": "MAIL_FROM_NAME",
}


class MailConfigError(ValueError):
    pass


def _clean(value, limit=None):
    text = str(value or "").strip()
    return text[:limit] if limit else text


def _as_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_error(exc):
    return str(exc)[:500]


def _is_forbidden_ip(address):
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return bool(
        ip.is_loopback
        or ip.is_link_local
        or ip.is_unspecified
        or ip.is_multicast
        or ip.is_reserved
    )


def validate_smtp_host(host):
    host = _clean(host, 255)
    if not host or "://" in host or any(char.isspace() for char in host):
        raise MailConfigError("SMTP host geçerli bir hostname veya IP olmalıdır.")
    if host.lower() in {"localhost", "localhost.localdomain"}:
        raise MailConfigError("SMTP host olarak localhost kullanılamaz.")
    if not HOST_RE.match(host):
        raise MailConfigError("SMTP host biçimi geçersiz.")
    try:
        if _is_forbidden_ip(host):
            raise MailConfigError("Loopback, link-local veya özel servis IP adresleri kullanılamaz.")
    except MailConfigError:
        raise
    return host


def validate_email(value, label):
    value = _clean(value, 320)
    if value and not EMAIL_RE.match(value):
        raise MailConfigError(f"{label} geçerli bir e-posta adresi olmalıdır.")
    return value or None


def normalize_config(payload, existing=None, password=None):
    payload = payload if isinstance(payload, dict) else {}
    existing = existing or {}
    host = _clean(payload.get("host", existing.get("host")), 255)
    if not host:
        raise MailConfigError("SMTP host zorunludur.")
    host = validate_smtp_host(host)

    port = _as_int(payload.get("port", existing.get("port", 587)))
    if port is None or not 1 <= port <= 65535:
        raise MailConfigError("SMTP port 1 ile 65535 arasında olmalıdır.")

    security_mode = _clean(
        payload.get("securityMode", payload.get("security_mode", existing.get("securityMode", "STARTTLS"))),
        20,
    ).upper()
    if security_mode not in ALLOWED_SECURITY_MODES:
        raise MailConfigError("Güvenlik modu STARTTLS, SSL veya NONE olmalıdır.")

    username = _clean(payload.get("username", existing.get("username")), 320) or None
    sender = validate_email(payload.get("senderAddress", payload.get("sender_address", existing.get("senderAddress"))), "Gönderen adresi")
    if not sender:
        sender = username
    if not sender:
        raise MailConfigError("Gönderen adresi veya SMTP kullanıcı adı zorunludur.")

    reply_to = validate_email(payload.get("replyTo", payload.get("reply_to", existing.get("replyTo"))), "Reply-To")
    sender_name = _clean(payload.get("senderName", payload.get("sender_name", existing.get("senderName"))), 255) or None
    profile_name = _clean(payload.get("profilAdi", payload.get("profileName", existing.get("profilAdi", "Varsayılan SMTP"))), 120) or "Varsayılan SMTP"
    provider_code = _clean(payload.get("providerCode", existing.get("providerCode", "SMTP")), 30).upper() or "SMTP"
    if provider_code != "SMTP":
        raise MailConfigError("Bu sürümde yalnızca SMTP sağlayıcısı desteklenmektedir.")

    return {
        "mailConfigID": _as_int(payload.get("mailConfigID", existing.get("mailConfigID"))),
        "providerCode": provider_code,
        "profilAdi": profile_name,
        "host": host,
        "port": port,
        "securityMode": security_mode,
        "username": username,
        "senderAddress": sender,
        "senderName": sender_name,
        "replyTo": reply_to,
        "password": password if password is not None else existing.get("password", ""),
    }


def _fernet():
    key = os.environ.get("MAIL_SMTP_ENCRYPTION_KEY", "").strip()
    if not key:
        raise MailConfigError("MAIL_SMTP_ENCRYPTION_KEY tanımlanmadan DB secret kaydedilemez.")
    try:
        from cryptography.fernet import Fernet
        return Fernet(key.encode("utf-8"))
    except Exception as exc:
        raise MailConfigError("MAIL_SMTP_ENCRYPTION_KEY geçerli bir Fernet anahtarı değil.") from exc


def _encrypt_secret(password):
    if not password:
        return None
    return _fernet().encrypt(password.encode("utf-8")).decode("ascii")


def _decrypt_secret(ciphertext):
    if not ciphertext:
        return ""
    try:
        return _fernet().decrypt(str(ciphertext).encode("ascii")).decode("utf-8")
    except Exception as exc:
        raise MailConfigError("SMTP secret çözülemedi; encryption key değişmiş veya kayıt bozulmuş olabilir.") from exc


def _env_config():
    mode = _clean(os.environ.get("MAIL_SMTP_SECURITY_MODE"), 20).upper()
    if not mode:
        mode = "STARTTLS" if str(os.environ.get("MAIL_SMTP_USE_TLS", "1")).lower() not in {"0", "false", "no"} else "NONE"
    raw = {
        "providerCode": _clean(os.environ.get("MAIL_PROVIDER", "SMTP"), 30).upper() or "SMTP",
        "profilAdi": "Ortam Değişkeni",
        "host": _clean(os.environ.get("MAIL_SMTP_HOST"), 255),
        "port": _as_int(os.environ.get("MAIL_SMTP_PORT", "587"), 587),
        "securityMode": mode,
        "username": _clean(os.environ.get("MAIL_SMTP_USERNAME"), 320) or None,
        "senderAddress": _clean(os.environ.get("MAIL_FROM"), 320) or None,
        "senderName": _clean(os.environ.get("MAIL_FROM_NAME"), 255) or None,
        "replyTo": _clean(os.environ.get("MAIL_REPLY_TO"), 320) or None,
        "password": os.environ.get("MAIL_SMTP_PASSWORD", ""),
        "source": "ENV",
        "mailConfigID": None,
    }
    if not raw["senderAddress"]:
        raw["senderAddress"] = raw["username"]
    return raw


def _row_to_config(row, include_secret=False):
    result = {
        "mailConfigID": row.get("mailConfigID"),
        "providerCode": row.get("providerCode") or "SMTP",
        "profilAdi": row.get("profilAdi") or "Varsayılan SMTP",
        "host": row.get("host") or "",
        "port": int(row.get("port") or 587),
        "securityMode": (row.get("securityMode") or "STARTTLS").upper(),
        "username": row.get("username") or "",
        "senderAddress": row.get("senderAddress") or "",
        "senderName": row.get("senderName") or "",
        "replyTo": row.get("replyTo") or "",
        "active": bool(row.get("aktifMi")),
        "lastTestStatus": row.get("sonTestDurumu"),
        "lastTestAt": row.get("sonTestTarihi"),
        "lastTestMessage": row.get("sonTestMesaji"),
        "secretVersion": int(row.get("secretVersion") or 1),
        "source": "DB",
        "hasSecret": bool(row.get("encryptedSecret")),
    }
    if include_secret:
        result["password"] = _decrypt_secret(row.get("encryptedSecret")) if row.get("encryptedSecret") else ""
    return result


def get_active_row():
    conn = cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT mailConfigID, providerCode, profilAdi, host, port, securityMode,
                   username, senderAddress, senderName, replyTo, encryptedSecret,
                   secretVersion, aktifMi, sonTestDurumu, sonTestTarihi,
                   sonTestMesaji, sonGuncelleyenKullaniciID
            FROM Tbl_900_MailProviderConfig
            WHERE aktifMi=1
            ORDER BY mailConfigID DESC
            LIMIT 1
            """
        )
        return cursor.fetchone()
    except Error:
        return None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_public_config():
    row = get_active_row()
    if row:
        return _row_to_config(row, include_secret=False)
    env = _env_config()
    env["active"] = bool(env.get("host") and env.get("senderAddress"))
    env["hasSecret"] = bool(env.get("password"))
    env.pop("password", None)
    env["lastTestStatus"] = None
    env["lastTestAt"] = None
    env["lastTestMessage"] = "Henüz DB profili oluşturulmadı; ortam değişkeni fallback’i kullanılıyor."
    env["secretVersion"] = None
    return env


def get_effective_config():
    row = get_active_row()
    if row:
        config = _row_to_config(row, include_secret=True)
        config["active"] = bool(config.get("host") and config.get("senderAddress"))
        return config
    env = _env_config()
    env["active"] = bool(env.get("host") and env.get("senderAddress"))
    return env


def build_candidate_config(payload):
    payload = payload if isinstance(payload, dict) else {}
    row = get_active_row() or {}
    supplied_password = payload.get("password")
    password_provided = supplied_password not in (None, "")
    existing = _row_to_config(row, include_secret=not password_provided) if row else _env_config()
    password = str(supplied_password) if password_provided else existing.get("password", "")
    return normalize_config(payload, existing=existing, password=password)


def save_config(payload, user_id):
    payload = payload if isinstance(payload, dict) else {}
    row = get_active_row() or {}
    supplied_password = payload.get("password")
    password_provided = supplied_password not in (None, "")
    existing = _row_to_config(row, include_secret=not password_provided) if row else _env_config()
    password = str(supplied_password) if password_provided else existing.get("password", "")
    config = normalize_config(payload, existing=existing, password=password)

    encrypted_secret = row.get("encryptedSecret") if row else None
    if password_provided:
        encrypted_secret = _encrypt_secret(password)
    elif not encrypted_secret and password:
        # Ortam secret’ı DB’ye otomatik kopyalanmaz; admin yeni parola girmelidir.
        encrypted_secret = None
    if config.get("username") and not encrypted_secret:
        return {
            "success": False,
            "error": "SMTP kullanıcı adı için parola girilmelidir; ortam parolası DB profiline otomatik kopyalanmaz.",
        }

    conn = cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return {"success": False, "error": "Veritabanı bağlantısı kurulamadı."}
        cursor = conn.cursor(dictionary=True)
        cursor.execute("UPDATE Tbl_900_MailProviderConfig SET aktifMi=0 WHERE aktifMi=1")
        if row:
            cursor.execute(
                """
                UPDATE Tbl_900_MailProviderConfig
                SET providerCode=%s, profilAdi=%s, host=%s, port=%s, securityMode=%s,
                    username=%s, senderAddress=%s, senderName=%s, replyTo=%s,
                    encryptedSecret=%s, secretVersion=secretVersion+%s,
                    aktifMi=1, sonGuncelleyenKullaniciID=%s,
                    guncellemeTarihi=CURRENT_TIMESTAMP
                WHERE mailConfigID=%s
                """,
                (
                    config["providerCode"], config["profilAdi"], config["host"], config["port"], config["securityMode"],
                    config["username"], config["senderAddress"], config["senderName"], config["replyTo"],
                    encrypted_secret, 1 if password_provided else 0, _as_int(user_id), row["mailConfigID"],
                ),
            )
            config_id = row["mailConfigID"]
        else:
            cursor.execute(
                """
                INSERT INTO Tbl_900_MailProviderConfig
                    (providerCode, profilAdi, host, port, securityMode, username,
                     senderAddress, senderName, replyTo, encryptedSecret, secretVersion,
                     aktifMi, sonGuncelleyenKullaniciID)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, 1, %s)
                """,
                (
                    config["providerCode"], config["profilAdi"], config["host"], config["port"], config["securityMode"],
                    config["username"], config["senderAddress"], config["senderName"], config["replyTo"],
                    encrypted_secret, _as_int(user_id),
                ),
            )
            config_id = cursor.lastrowid
        conn.commit()
        config["mailConfigID"] = config_id
        config.pop("password", None)
        config["success"] = True
        config["secretUpdated"] = password_provided
        return config
    except (Error, MailConfigError) as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def record_test_result(config_id, success, message):
    config_id = _as_int(config_id)
    if not config_id:
        return
    conn = cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE Tbl_900_MailProviderConfig
            SET sonTestDurumu=%s, sonTestTarihi=CURRENT_TIMESTAMP, sonTestMesaji=%s
            WHERE mailConfigID=%s
            """,
            ("SUCCESS" if success else "FAILED", _clean(message, 500), config_id),
        )
        conn.commit()
    except Error:
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def config_health_message(config):
    if not config.get("host"):
        return "SMTP host tanımlı değil."
    if not config.get("senderAddress"):
        return "Gönderen adresi tanımlı değil."
    if config.get("source") == "DB" and config.get("hasSecret") is False and config.get("username"):
        return "DB SMTP profili kayıtlı ancak secret girilmemiş."
    return "SMTP yapılandırması hazır."
