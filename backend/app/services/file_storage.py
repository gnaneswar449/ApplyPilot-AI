import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Tuple

import httpx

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


async def _blob_proxy_request(
    method: str,
    pathname: str,
    user_id: str,
    range_header: str | None = None,
) -> httpx.Response:
    if not settings.blob_proxy_secret:
        raise RuntimeError("Private Blob proxy is not configured")

    async with httpx.AsyncClient(timeout=60.0, follow_redirects=False) as client:
        response = await client.request(
            method,
            f"{settings.frontend_url.rstrip('/')}/api/resumes/blob",
            params={"pathname": pathname},
            headers={
                "x-applypilot-proxy-secret": settings.blob_proxy_secret,
                "x-applypilot-user-id": user_id,
                **({"range": range_header} if range_header else {}),
            },
        )
    response.raise_for_status()
    return response


async def read_stored_file(pathname: str, user_id: str, size: int) -> bytes:
    if not uses_vercel_blob_storage():
        return read_file(pathname)

    # Vercel Function responses are capped at 4.5 MB. Fetch in smaller ranges
    # so the private Blob bridge supports the full configured resume limit.
    chunk_size = 4 * 1024 * 1024
    chunks: list[bytes] = []
    for start in range(0, size, chunk_size):
        end = min(start + chunk_size, size) - 1
        response = await _blob_proxy_request(
            "GET",
            pathname,
            user_id,
            f"bytes={start}-{end}",
        )
        chunk = response.content
        if len(chunk) != end - start + 1:
            raise ValueError("The private resume file could not be read completely.")
        if response.headers.get("content-range") != f"bytes {start}-{end}/{size}":
            raise ValueError("The private resume file range did not match its metadata.")
        chunks.append(chunk)
    return b"".join(chunks)


async def head_stored_file(pathname: str, user_id: str):
    if not uses_vercel_blob_storage():
        raise RuntimeError("Blob metadata is only available with Vercel Blob storage")

    response = await _blob_proxy_request("HEAD", pathname, user_id)
    return SimpleNamespace(
        content_type=response.headers.get("content-type", "application/octet-stream"),
        size=int(response.headers.get("x-applypilot-file-size", response.headers.get("content-length", "0"))),
    )


async def delete_stored_file(pathname: str, user_id: str) -> bool:
    if not uses_vercel_blob_storage():
        return delete_file(pathname)

    await _blob_proxy_request("DELETE", pathname, user_id)
    return True
