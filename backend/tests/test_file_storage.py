import httpx
import pytest

from app.services import file_storage
from app.services.file_storage import save_upload, read_file, delete_file
from app.core.config import settings


def test_save_read_delete_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "local_storage_path", str(tmp_path / "storage"))
    content = b"%PDF-1.4 fake resume content"
    rel_path, ctype, size = save_upload(content, "resume.pdf", "user-1")
    assert ctype == "application/pdf"
    assert size == len(content)
    assert rel_path.endswith(".pdf")
    assert read_file(rel_path) == content
    assert delete_file(rel_path) is True
    assert delete_file(rel_path) is False  # already deleted


@pytest.mark.asyncio
async def test_private_blob_reads_are_requested_in_bounded_ranges(monkeypatch):
    chunk_size = 4 * 1024 * 1024
    contents = b"a" * (chunk_size + 7)
    requests = []

    async def fake_proxy_request(method, pathname, user_id, range_header=None):
        assert method == "GET"
        assert pathname == "resumes/user/resume.pdf"
        assert user_id == "user"
        start, end = map(int, range_header.removeprefix("bytes=").split("-"))
        requests.append((start, end))
        return httpx.Response(
            206,
            content=contents[start : end + 1],
            headers={"content-range": f"bytes {start}-{end}/{len(contents)}"},
        )

    monkeypatch.setattr(file_storage, "uses_vercel_blob_storage", lambda: True)
    monkeypatch.setattr(file_storage, "_blob_proxy_request", fake_proxy_request)

    result = await file_storage.read_stored_file("resumes/user/resume.pdf", "user", len(contents))

    assert result == contents
    assert requests == [(0, chunk_size - 1), (chunk_size, len(contents) - 1)]


@pytest.mark.asyncio
async def test_private_blob_metadata_reads_size_from_explicit_bridge_header(monkeypatch):
    async def fake_proxy_request(method, pathname, user_id, range_header=None):
        assert (method, pathname, user_id, range_header) == ("HEAD", "resumes/user/resume.pdf", "user", None)
        return httpx.Response(
            200,
            headers={"x-applypilot-file-size": "5279960", "content-type": "application/pdf"},
        )

    monkeypatch.setattr(file_storage, "uses_vercel_blob_storage", lambda: True)
    monkeypatch.setattr(file_storage, "_blob_proxy_request", fake_proxy_request)

    metadata = await file_storage.head_stored_file("resumes/user/resume.pdf", "user")

    assert metadata.size == 5279960
    assert metadata.content_type == "application/pdf"
