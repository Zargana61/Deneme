import hashlib
import os
import uuid
from pathlib import Path


MAX_ATTACHMENT_BYTES = 15 * 1024 * 1024
ALLOWED_EXTENSIONS = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def storage_root():
    root = os.environ.get("PARAZIT_MAIL_STORAGE", "")
    if root:
        path = Path(root).expanduser().resolve()
    else:
        path = (Path(__file__).resolve().parents[1] / "instance" / "maildesk_uploads").resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def _extension(filename):
    return Path(str(filename or "")).suffix.lower()


def _signature_matches(extension, content):
    if extension == ".pdf":
        return content.startswith(b"%PDF-")
    if extension == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in {".jpg", ".jpeg"}:
        return content.startswith(b"\xff\xd8\xff")
    if extension in {".txt", ".csv"}:
        return True
    if extension == ".xlsx":
        return content.startswith(b"PK\x03\x04")
    return False


def validate_upload(file_storage):
    filename = str(getattr(file_storage, "filename", "") or "").strip()
    extension = _extension(filename)
    expected_mime = ALLOWED_EXTENSIONS.get(extension)
    if not filename or not expected_mime:
        return None, "Bu dosya türüne izin verilmiyor. İzin verilen türler: PDF, PNG, JPG, TXT, CSV, XLSX."
    content = file_storage.read(MAX_ATTACHMENT_BYTES + 1)
    file_storage.seek(0)
    if len(content) > MAX_ATTACHMENT_BYTES:
        return None, "Dosya boyutu 15 MB sınırını aşamaz."
    if not _signature_matches(extension, content):
        return None, "Dosya uzantısı ile gerçek içerik imzası eşleşmiyor."
    safe_name = f"{uuid.uuid4().hex}{extension}"
    storage_key = f"maildesk/{safe_name}"
    target = storage_root() / safe_name
    digest = hashlib.sha256(content).hexdigest()
    return {
        "original_name": Path(filename).name[:255],
        "storage_key": storage_key,
        "target": target,
        "mime_type": expected_mime,
        "byte_size": len(content),
        "sha256": digest,
        "content": content,
    }, None


def persist_upload(file_storage):
    metadata, error = validate_upload(file_storage)
    if error:
        return {"success": False, "error": error}
    metadata["target"].write_bytes(metadata["content"])
    metadata.pop("content", None)
    metadata["success"] = True
    return metadata


def read_storage_file(storage_key):
    if not storage_key:
        return None
    root = storage_root()
    candidate = (root.parent / str(storage_key)).resolve()
    if root not in candidate.parents:
        return None
    if not candidate.exists() or not candidate.is_file():
        return None
    return candidate.read_bytes()
