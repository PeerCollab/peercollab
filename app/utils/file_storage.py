import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOAD_DIR = BASE_DIR / "uploads" / "project_files"

MAX_FILE_SIZE = 10 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024

BLOCKED_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".com", ".msi", ".scr", ".pif", ".sh", ".bash",
    ".ps1", ".vbs", ".vbe", ".jar", ".dll", ".apk", ".reg", ".lnk", ".hta",
    ".cpl", ".wsf",
}

PREVIEW_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}


def clean_filename(filename: str | None) -> str:
    """Keep only the file name (no folders) and make sure it fits the database column."""
    name = Path((filename or "").replace("\\", "/")).name.strip()
    name = "".join(ch for ch in name if ch.isprintable())
    if not name:
        name = "file"
    if len(name) > 255:
        stem, dot, ext = name.rpartition(".")
        name = (stem[: 250 - len(ext)] + dot + ext) if dot and len(ext) < 10 else name[:255]
    return name


def get_extension(filename: str) -> str:
    return Path(filename).suffix.lower()


def safe_extension(filename: str) -> str:
    """The extension used on disk: letters and digits only, or none at all."""
    ext = get_extension(filename)
    return ext if re.fullmatch(r"\.[a-z0-9]{1,10}", ext) else ""


def check_extension(filename: str) -> None:
    if get_extension(filename) in BLOCKED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="File type not supported.")


def stored_path(storage_uuid: str, original_filename: str) -> Path:
    return UPLOAD_DIR / f"{storage_uuid}{safe_extension(original_filename)}"


def save_upload(upload: UploadFile, original_filename: str) -> tuple[str, int]:
    """Write the upload to disk under a new UUID name. Returns (uuid, size in bytes)."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    storage_uuid = str(uuid.uuid4())
    path = stored_path(storage_uuid, original_filename)

    size = 0
    try:
        with open(path, "wb") as out:
            while True:
                chunk = upload.file.read(CHUNK_SIZE)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    raise HTTPException(status_code=413, detail="File size exceeds the allowed limit.")
                out.write(chunk)
        if size == 0:
            raise HTTPException(status_code=400, detail="The file is empty.")
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return storage_uuid, size


def delete_stored_file(storage_uuid: str, original_filename: str) -> None:
    stored_path(storage_uuid, original_filename).unlink(missing_ok=True)