import os
import tempfile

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
