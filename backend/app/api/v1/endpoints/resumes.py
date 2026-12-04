from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_db_session, CurrentUser
from app.models.resume import MasterResume
from app.services.file_storage import save_upload, delete_file
from app.services.resume_parser import extract_text, extract_sections, ParsedResume
from app.schemas.resume import (
    MasterResumeOut,
    ResumeUploadResponse,
    ParsedResumeData,
    MasterResumeUpdate,
)
from app.core.config import settings

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def _validate_file(filename: str, content_type: str, size_bytes: int) -> None:
    ext = ""
    if "." in filename:
        ext = filename.rsplit(".", 1)[-1].lower()
    if f".{ext}" not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Allowed: PDF, DOCX.",
        )
    if size_bytes > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Max {settings.max_upload_size_mb}MB.",
        )


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: Annotated[UploadFile, File(...)],
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    contents = await file.read()
    _validate_file(file.filename or "resume", file.content_type or "", len(contents))

    # Replace any existing master resume for this user
    result = await db.execute(select(MasterResume).where(MasterResume.user_id == current_user.id))
    existing = result.scalar_one_or_none()
    if existing:
        delete_file(existing.stored_path)
        await db.delete(existing)
        await db.commit()

    stored_path, content_type, size_bytes = save_upload(contents, file.filename or "resume", str(current_user.id))

    # Parse synchronously for immediate feedback
    try:
        raw_text = extract_text(file.filename or "resume", contents)
        parsed: ParsedResume = extract_sections(raw_text)
        master = MasterResume(
            user_id=current_user.id,
            original_filename=file.filename or "resume",
            stored_path=stored_path,
            content_type=content_type,
            file_size_bytes=size_bytes,
            extracted_text=parsed.raw_text,
            parsing_status="completed",
        )
        db.add(master)
        await db.commit()
        await db.refresh(master)
        return ResumeUploadResponse(
            id=str(master.id),
            user_id=str(master.user_id),
            original_filename=master.original_filename,
            parsing_status=master.parsing_status,
            message="Resume uploaded and parsed successfully.",
        )
    except Exception as exc:  # noqa: BLE001
        # Store the file even if parsing fails so the user can retry/review
        master = MasterResume(
            user_id=current_user.id,
            original_filename=file.filename or "resume",
            stored_path=stored_path,
            content_type=content_type,
            file_size_bytes=size_bytes,
            extracted_text=None,
            parsing_status="failed",
        )
        db.add(master)
        await db.commit()
        await db.refresh(master)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"File stored but parsing failed: {str(exc)}",
        )


@router.get("/me", response_model=MasterResumeOut)
async def get_my_resume(current_user: CurrentUser):
    if not current_user.master_resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No master resume found")
    return current_user.master_resume


@router.get("/me/parsed", response_model=ParsedResumeData)
async def get_parsed_resume(current_user: CurrentUser):
    if not current_user.master_resume or not current_user.master_resume.extracted_text:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No parsed resume data available")
    parsed = extract_sections(current_user.master_resume.extracted_text)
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
    if not current_user.master_resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No master resume found")
    for field, value in resume_in.model_dump(exclude_unset=True).items():
        setattr(current_user.master_resume, field, value)
    await db.commit()
    await db.refresh(current_user.master_resume)
    return current_user.master_resume


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_resume(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db_session)],
):
    if not current_user.master_resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No master resume found")
    delete_file(current_user.master_resume.stored_path)
    await db.delete(current_user.master_resume)
    await db.commit()
    return None
