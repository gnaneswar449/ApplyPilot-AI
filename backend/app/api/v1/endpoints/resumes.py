from datetime import datetime, timezone
from io import BytesIO
import logging
from pathlib import PurePosixPath
from typing import Annotated
from uuid import UUID
from zipfile import ZipFile

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_db_session, CurrentUser
from app.models.resume import MasterResume, ResumeVersion
from app.services.file_storage import (
    delete_stored_file,
    head_stored_file,
    read_stored_file,
    save_upload,
    uses_vercel_blob_storage,
)
from app.services.resume_parser import extract_text, extract_sections, ParsedResume
from app.schemas.resume import (
    MasterResumeOut,
    ResumeUploadResponse,
    ParsedResumeData,
    MasterResumeUpdate,
    ResumeAnalysisRequest,
    ResumeTailorRequest,
    ResumeVersionOut,
    ResumeVersionUpdate,
    ResumeBlobUpload,
)
from app.core.config import settings
from app.services.resume_studio import analyze_resume, build_tailored_resume

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
logger = logging.getLogger(__name__)


def _validate_file(filename: str, content_type: str, size_bytes: int) -> None:
    ext = ""
    if "." in filename:
        ext = filename.rsplit(".", 1)[-1].lower()
    if f".{ext}" not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Allowed: PDF, DOCX.",
        )
    if size_bytes == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The selected file is empty.")
    if size_bytes > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Max {settings.max_upload_size_mb}MB.",
        )


def _parse_resume(filename: str, contents: bytes) -> ParsedResume:
    extension = "." + filename.rsplit(".", 1)[-1].lower()
    if extension == ".pdf" and b"%PDF-" not in contents[:1024]:
        raise ValueError("The file does not contain a valid PDF header.")
    if extension == ".docx":
        with ZipFile(BytesIO(contents)) as archive:
            if "[Content_Types].xml" not in archive.namelist() or "word/document.xml" not in archive.namelist():
                raise ValueError("The file does not contain a valid DOCX document.")
    raw_text = extract_text(filename, contents)
    if not raw_text.strip():
        raise ValueError("No readable text could be extracted. Try a clearer PDF or an editable DOCX file.")
    return extract_sections(raw_text)


async def _delete_blob_after_failed_upload(pathname: str, user_id: UUID) -> None:
    try:
        await delete_stored_file(pathname, str(user_id))
    except Exception:  # noqa: BLE001 - don't hide the original validation/storage error
        logger.exception("Could not clean up rejected resume blob")


def _validate_blob_upload(pathname: str, filename: str, user_id: UUID) -> str:
    prefix = f"resumes/{user_id}/"
    relative_name = pathname.removeprefix(prefix)
    if (
        not pathname.startswith(prefix)
        or not relative_name
        or "\\" in relative_name
        or PurePosixPath(relative_name).name != relative_name
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="The uploaded file is not owned by this account")

    if "/" in filename or "\\" in filename or filename in {".", ".."}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid resume filename")
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in ALLOWED_EXTENSIONS or not relative_name.lower().endswith(extension):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The resume filename and stored file type do not match")
    return extension


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: Annotated[UploadFile, File(...)],
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    if uses_vercel_blob_storage():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Use the private resume upload flow for this deployment.",
        )

    max_size_bytes = settings.max_upload_size_mb * 1024 * 1024
    contents = await file.read(max_size_bytes + 1)
    _validate_file(file.filename or "resume", file.content_type or "", len(contents))

    filename = file.filename or "resume"
    try:
        parsed = await run_in_threadpool(_parse_resume, filename, contents)
    except Exception as exc:  # noqa: BLE001 - parser errors are user-correctable upload failures
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # Keep the current resume until the replacement has parsed and the new
    # database row commits. Filesystem and database changes cannot share a
    # transaction, so clean up the new file if the database step fails.
    stored_path, content_type, size_bytes = save_upload(contents, filename, str(current_user.id))
    existing = None
    try:
        result = await db.execute(select(MasterResume).where(MasterResume.user_id == current_user.id))
        existing = result.scalar_one_or_none()
        master = MasterResume(
            user_id=current_user.id,
            original_filename=filename,
            stored_path=stored_path,
            content_type=content_type,
            file_size_bytes=size_bytes,
            extracted_text=parsed.raw_text,
            parsing_status="completed",
            parsed_at=datetime.now(timezone.utc).date(),
        )
        if existing:
            await db.delete(existing)
            await db.flush()
        db.add(master)
        await db.commit()
    except Exception:
        await db.rollback()
        await delete_stored_file(stored_path, str(current_user.id))
        raise

    if existing:
        try:
            await delete_stored_file(existing.stored_path, str(current_user.id))
        except Exception:  # noqa: BLE001 - the replacement is already committed
            logger.exception("Could not remove the replaced resume file")
    await db.refresh(master)
    return ResumeUploadResponse(
        id=str(master.id),
        user_id=str(master.user_id),
        original_filename=master.original_filename,
        parsing_status=master.parsing_status,
        message="Resume uploaded and parsed successfully.",
    )


@router.post("/upload-from-blob", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume_from_blob(
    request: ResumeBlobUpload,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    if not uses_vercel_blob_storage():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Private Blob uploads are not enabled")

    pathname = request.pathname
    filename = request.original_filename
    extension = _validate_blob_upload(pathname, filename, current_user.id)

    try:
        metadata = await head_stored_file(pathname, str(current_user.id))
    except Exception as exc:  # noqa: BLE001 - Blob SDK errors are deliberately not exposed
        logger.warning("Unable to read private resume metadata: %s", type(exc).__name__)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded resume not found") from exc

    try:
        _validate_file(filename, metadata.content_type or MIME_TYPES[extension], metadata.size)
    except HTTPException:
        await _delete_blob_after_failed_upload(pathname, current_user.id)
        raise
    try:
        contents = await read_stored_file(pathname, str(current_user.id), metadata.size)
        if len(contents) != metadata.size:
            raise ValueError("The uploaded file could not be read completely.")
        parsed = await run_in_threadpool(_parse_resume, filename, contents)
    except HTTPException:
        await _delete_blob_after_failed_upload(pathname, current_user.id)
        raise
    except Exception as exc:  # noqa: BLE001 - parser errors are user-correctable upload failures
        await _delete_blob_after_failed_upload(pathname, current_user.id)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    existing_result = await db.execute(select(MasterResume).where(MasterResume.user_id == current_user.id))
    existing = existing_result.scalar_one_or_none()
    master = MasterResume(
        user_id=current_user.id,
        original_filename=filename,
        stored_path=pathname,
        content_type=MIME_TYPES[extension],
        file_size_bytes=len(contents),
        extracted_text=parsed.raw_text,
        parsing_status="completed",
        parsed_at=datetime.now(timezone.utc).date(),
    )
    try:
        if existing:
            await db.delete(existing)
            await db.flush()
        db.add(master)
        await db.commit()
    except Exception:
        await db.rollback()
        await _delete_blob_after_failed_upload(pathname, current_user.id)
        raise

    if existing:
        try:
            await delete_stored_file(existing.stored_path, str(current_user.id))
        except Exception:  # noqa: BLE001 - the replacement is already committed
            logger.exception("Could not remove the replaced resume blob")
    await db.refresh(master)
    return ResumeUploadResponse(
        id=master.id,
        user_id=master.user_id,
        original_filename=master.original_filename,
        parsing_status=master.parsing_status,
        message="Resume uploaded and parsed successfully.",
    )


@router.get("/me", response_model=MasterResumeOut)
async def get_my_resume(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    return await _get_master_resume(db, current_user.id)


@router.get("/me/parsed", response_model=ParsedResumeData)
async def get_parsed_resume(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    parsed = extract_sections(master.extracted_text or "")
    return ParsedResumeData(
        raw_text=parsed.raw_text,
        skills=parsed.skills,
        education=parsed.education,
        experience=parsed.experience,
        projects=parsed.projects,
        certifications=parsed.certifications,
    )


@router.patch("/me", response_model=MasterResumeOut)
async def update_my_resume(
    resume_in: MasterResumeUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    for field, value in resume_in.model_dump(exclude_unset=True).items():
        setattr(master, field, value)
    await db.commit()
    await db.refresh(master)
    return master


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_resume(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    await delete_stored_file(master.stored_path, str(current_user.id))
    await db.delete(master)
    await db.commit()
    return None


async def _get_master_resume(db: AsyncSession, user_id: UUID) -> MasterResume:
    result = await db.execute(
        select(MasterResume).where(
            MasterResume.user_id == user_id,
            MasterResume.deleted_at.is_(None),
        )
    )
    master = result.scalar_one_or_none()
    if not master or not master.extracted_text:
        raise HTTPException(status_code=404, detail="Upload a parsed master resume first")
    return master


@router.post("/analyze")
async def analyze_my_resume(
    request: ResumeAnalysisRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    return analyze_resume(master.extracted_text or "", request.job_description)


@router.get("/versions", response_model=list[ResumeVersionOut])
async def list_resume_versions(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.master_resume_id == master.id, ResumeVersion.deleted_at.is_(None))
        .order_by(ResumeVersion.created_at.desc())
    )
    return result.scalars().all()


@router.post("/tailor", response_model=ResumeVersionOut, status_code=status.HTTP_201_CREATED)
async def create_tailored_resume(
    request: ResumeTailorRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    rendered_text, analysis = build_tailored_resume(
        master.extracted_text or "", request.target_role, request.company, request.job_description
    )
    requested = analysis["requested_keywords"]
    match_score = round(len(analysis["matched_keywords"]) / len(requested) * 100) if requested else None
    version = ResumeVersion(
        master_resume_id=master.id,
        title=f"{request.target_role.strip()} · {request.company.strip()}".strip(" ·"),
        content={
            "target_role": request.target_role.strip(),
            "company": request.company.strip(),
            "job_description": request.job_description,
            "ats_analysis": analysis,
            "source_resume_id": str(master.id),
        },
        rendered_text=rendered_text,
        match_score=match_score,
        is_master=False,
        export_status="ready",
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)
    return version


@router.get("/versions/{version_id}", response_model=ResumeVersionOut)
async def get_resume_version(
    version_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    result = await db.execute(
        select(ResumeVersion).where(
            ResumeVersion.id == version_id,
            ResumeVersion.master_resume_id == master.id,
            ResumeVersion.deleted_at.is_(None),
        )
    )
    version = result.scalar_one_or_none()
    if not version:
        raise HTTPException(status_code=404, detail="Resume version not found")
    return version


@router.put("/versions/{version_id}", response_model=ResumeVersionOut)
async def update_resume_version(
    version_id: UUID,
    request: ResumeVersionUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    master = await _get_master_resume(db, current_user.id)
    result = await db.execute(
        select(ResumeVersion).where(
            ResumeVersion.id == version_id,
            ResumeVersion.master_resume_id == master.id,
            ResumeVersion.deleted_at.is_(None),
        )
    )
    version = result.scalar_one_or_none()
    if not version:
        raise HTTPException(status_code=404, detail="Resume version not found")
    version.title = request.title.strip()
    version.rendered_text = request.rendered_text.strip()
    job_description = version.content.get("job_description", "")
    version.content = {**version.content, "ats_analysis": analyze_resume(version.rendered_text, job_description)}
    await db.commit()
    await db.refresh(version)
    return version


@router.get("/versions/{version_id}/export")
async def export_resume_version(
    version_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    version = await get_resume_version(version_id, current_user, db)
    return Response(
        content=version.rendered_text or "",
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="applypilot-resume.txt"'},
    )
