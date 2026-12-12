import uuid
from pathlib import Path
from typing import Tuple

from app.core.config import settings


def _storage_root() -> Path:
    return Path(settings.local_storage_path)


def uses_vercel_blob_storage() -> bool:
    return settings.storage_backend.strip().casefold() in {"vercel_blob", "vercel-blob"}


def ensure_storage() -> Path:
    root = _storage_root()
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_upload(file_bytes: bytes, filename: str, user_id: str) -> Tuple[str, str, int]:
    """
    Save an uploaded file to local storage.
    Returns (stored_relative_path, content_type, size_bytes).
    content_type is inferred from extension.
    """
    ensure_storage()
    ext = Path(filename).suffix.lower()
    content_type = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }.get(ext, "application/octet-stream")

    user_dir = _storage_root() / "resumes" / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}{ext}"
    stored_path = user_dir / stored_name
    stored_path.write_bytes(file_bytes)

    relative_path = str(stored_path.relative_to(_storage_root()))
    return relative_path, content_type, len(file_bytes)


def read_file(relative_path: str) -> bytes:
    root = _storage_root().resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Stored file path is outside the upload directory")
    return path.read_bytes()


def delete_file(relative_path: str) -> bool:
    root = _storage_root().resolve()
    p = (root / relative_path).resolve()
    if not p.is_relative_to(root):
        raise ValueError("Stored file path is outside the upload directory")
    if p.exists():
        p.unlink()
        return True
    return False


async def read_stored_file(pathname: str) -> bytes:
    if not uses_vercel_blob_storage():
        return read_file(pathname)

    from vercel import blob

    result = await blob.get_blob(pathname, access="private")
    return result.body


async def head_stored_file(pathname: str):
    if not uses_vercel_blob_storage():
        raise RuntimeError("Blob metadata is only available with Vercel Blob storage")

    from vercel import blob

    return await blob.head_blob(pathname)


async def delete_stored_file(pathname: str) -> bool:
    if not uses_vercel_blob_storage():
        return delete_file(pathname)

    from vercel import blob

    await blob.delete_blob(pathname)
    return True
