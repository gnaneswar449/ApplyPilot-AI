from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_db_session, CurrentUser
from app.models.resume import MasterResume, ResumeVersion
from app.services.file_storage import save_upload, delete_file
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
)
from app.core.config import settings
from app.services.resume_studio import analyze_resume, build_tailored_resume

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
