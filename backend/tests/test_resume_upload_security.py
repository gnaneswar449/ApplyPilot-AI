from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
from docx import Document
from fastapi import HTTPException, UploadFile

from app.api.v1.endpoints.resumes import _validate_blob_upload, upload_resume, upload_resume_from_blob
from app.models import email as _email_models  # noqa: F401 - register ORM relationships
from app.models import notification as _notification_models  # noqa: F401
from app.models import opportunity as _opportunity_models  # noqa: F401
from app.models import outreach as _outreach_models  # noqa: F401
from app.models import profile as _profile_models  # noqa: F401
from app.models import resume as _resume_models  # noqa: F401
from app.models import user as _user_models  # noqa: F401
from app.schemas.resume import ResumeBlobUpload


def _sample_docx() -> bytes:
    document = Document()
    document.add_paragraph("Taylor Candidate")
    document.add_heading("Skills", level=1)
    document.add_paragraph("Python, FastAPI, PostgreSQL")
    content = BytesIO()
    document.save(content)
    return content.getvalue()


def test_blob_upload_path_is_scoped_to_current_user_and_filename_type():
    user_id = uuid4()
    pathname = f"resumes/{user_id}/9db90af0-e4a6-4e42-bce1-91979791a112.docx"

    assert _validate_blob_upload(pathname, "resume.docx", user_id) == ".docx"


@pytest.mark.parametrize("path_suffix", ["../other.docx", "subfolder/file.docx", r"..\other.docx"])
def test_blob_upload_rejects_paths_outside_the_owned_flat_file_prefix(path_suffix):
    user_id = uuid4()

    with pytest.raises(HTTPException) as exc_info:
        _validate_blob_upload(f"resumes/{user_id}/{path_suffix}", "resume.docx", user_id)

    assert exc_info.value.status_code == 403


def test_blob_upload_rejects_another_users_file():
    user_id = uuid4()
    other_user_id = uuid4()

    with pytest.raises(HTTPException) as exc_info:
        _validate_blob_upload(f"resumes/{other_user_id}/resume.pdf", "resume.pdf", user_id)

    assert exc_info.value.status_code == 403


def test_blob_upload_requires_filename_extension_to_match_stored_path():
    user_id = uuid4()

    with pytest.raises(HTTPException) as exc_info:
        _validate_blob_upload(f"resumes/{user_id}/resume.pdf", "resume.docx", user_id)

    assert exc_info.value.status_code == 400


@pytest.mark.asyncio
async def test_blob_upload_route_is_disabled_when_private_storage_is_not_configured(monkeypatch):
    monkeypatch.setattr("app.api.v1.endpoints.resumes.uses_vercel_blob_storage", lambda: False)
    request = ResumeBlobUpload(
        pathname=f"resumes/{uuid4()}/9db90af0-e4a6-4e42-bce1-91979791a112.docx",
        original_filename="resume.docx",
    )

    with pytest.raises(HTTPException) as exc_info:
        await upload_resume_from_blob(request, type("UserRef", (), {"id": uuid4()})(), None)

    assert exc_info.value.status_code == 409


@pytest.mark.asyncio
async def test_multipart_resume_upload_is_disabled_for_private_blob_deployments(monkeypatch):
    monkeypatch.setattr("app.api.v1.endpoints.resumes.uses_vercel_blob_storage", lambda: True)

    with pytest.raises(HTTPException) as exc_info:
        await upload_resume(
            UploadFile(filename="resume.pdf", file=BytesIO(b"%PDF-1.4")),
            SimpleNamespace(id=uuid4()),
            None,
        )

    assert exc_info.value.status_code == 409


@pytest.mark.asyncio
async def test_blob_upload_route_reads_and_saves_user_owned_resume(monkeypatch):
    user_id = uuid4()
    pathname = f"resumes/{user_id}/9db90af0-e4a6-4e42-bce1-91979791a112.docx"
    contents = _sample_docx()
    resume_row = SimpleNamespace(id=uuid4())
    deleted_paths: list[str] = []

    class FakeResult:
        @staticmethod
        def scalar_one_or_none():
            return None

    class FakeSession:
        async def execute(self, _statement):
            return FakeResult()

        def add(self, model):
            self.added = model

        async def commit(self):
            self.added.id = resume_row.id

        async def refresh(self, _model):
            return None

    async def fake_head(_pathname, _user_id):
        return SimpleNamespace(
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            size=len(contents),
        )

    async def fake_read(_pathname, _user_id, _size):
        return contents

    async def fake_delete(path, _user_id):
        deleted_paths.append(path)
        return True

    monkeypatch.setattr("app.api.v1.endpoints.resumes.uses_vercel_blob_storage", lambda: True)
    monkeypatch.setattr("app.api.v1.endpoints.resumes.head_stored_file", fake_head)
    monkeypatch.setattr("app.api.v1.endpoints.resumes.read_stored_file", fake_read)
    monkeypatch.setattr("app.api.v1.endpoints.resumes.delete_stored_file", fake_delete)

    response = await upload_resume_from_blob(
        ResumeBlobUpload(pathname=pathname, original_filename="resume.docx"),
        SimpleNamespace(id=user_id),
        FakeSession(),
    )

    assert response.id == resume_row.id
    assert response.user_id == user_id
    assert response.parsing_status == "completed"
    assert deleted_paths == []
