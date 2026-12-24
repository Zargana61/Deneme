"""Admin-only database backup helpers.

Backups are kept outside the static directory and are never exposed by a
user-controlled path. Restore is intentionally not automated in the web
request because it is a destructive maintenance operation.
"""

from __future__ import annotations

import os
import subprocess
from datetime import datetime
from pathlib import Path

from flask import current_app

from database import DB_CONFIG


class BackupError(RuntimeError):
    """Raised when a database backup cannot be created or accessed."""


def backup_directory() -> Path:
    configured = os.environ.get("PARAZIT_BACKUP_DIR")
    directory = Path(configured) if configured else Path(current_app.instance_path) / "backups"
    directory.mkdir(parents=True, exist_ok=True)
    return directory.resolve()


def _safe_backup_path(filename: str) -> Path:
    name = Path(str(filename or "")).name
    if not name or name != filename or not name.endswith(".sql"):
        raise BackupError("Geçersiz yedek dosyası.")
    path = (backup_directory() / name).resolve()
    if path.parent != backup_directory():
        raise BackupError("Geçersiz yedek yolu.")
    return path


def _format_size(size_bytes: int) -> str:
    value = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{size_bytes} B"


def list_backups() -> list[dict]:
    directory = backup_directory()
    rows = []
    for path in sorted(directory.glob("*.sql"), key=lambda item: item.stat().st_mtime, reverse=True):
        try:
            stat = path.stat()
        except OSError:
            continue
        rows.append(
            {
                "name": path.name,
                "size_bytes": stat.st_size,
                "size": _format_size(stat.st_size),
                "created_at": datetime.fromtimestamp(stat.st_mtime),
                "status": "Başarılı",
            }
        )
    return rows


def create_backup() -> dict:
    password = DB_CONFIG.get("password")
    if not password:
        raise BackupError("Veritabanı parolası yapılandırılmamış.")

    directory = backup_directory()
    filename = f"parazit_erp_full_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
    output_path = _safe_backup_path(filename)

    command = [
        os.environ.get("MYSQLDUMP_BIN", "mysqldump"),
        "--single-transaction",
        "--routines",
        "--triggers",
        "--events",
        "--hex-blob",
        "--default-character-set=utf8mb4",
        "-h",
        str(DB_CONFIG.get("host") or "127.0.0.1"),
        "-P",
        str(os.environ.get("DB_PORT", "3306")),
        "-u",
        str(DB_CONFIG.get("user") or "root"),
        str(DB_CONFIG.get("database") or "parazit_erp"),
    ]
    child_env = os.environ.copy()
    child_env["MYSQL_PWD"] = str(password)

    try:
        with output_path.open("wb") as destination:
            completed = subprocess.run(
                command,
                stdout=destination,
                stderr=subprocess.PIPE,
                env=child_env,
                timeout=int(os.environ.get("BACKUP_TIMEOUT_SECONDS", "600")),
                check=False,
            )
        if completed.returncode != 0:
            output_path.unlink(missing_ok=True)
            detail = completed.stderr.decode("utf-8", errors="replace").strip()
            raise BackupError(detail[:500] or "mysqldump başarısız oldu.")
    except FileNotFoundError as exc:
        output_path.unlink(missing_ok=True)
        raise BackupError("mysqldump programı bulunamadı.") from exc
    except subprocess.TimeoutExpired as exc:
        output_path.unlink(missing_ok=True)
        raise BackupError("Yedekleme zaman aşımına uğradı.") from exc
    except OSError as exc:
        output_path.unlink(missing_ok=True)
        raise BackupError("Yedek dosyası oluşturulamadı.") from exc

    return next(row for row in list_backups() if row["name"] == filename)


def delete_backup(filename: str) -> None:
    path = _safe_backup_path(filename)
    if not path.exists() or not path.is_file():
        raise BackupError("Yedek dosyası bulunamadı.")
    path.unlink()


def get_backup_path(filename: str) -> Path:
    path = _safe_backup_path(filename)
    if not path.exists() or not path.is_file():
        raise BackupError("Yedek dosyası bulunamadı.")
    return path
