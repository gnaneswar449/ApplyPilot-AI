from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import desc, select

from app.api.deps import CurrentUser, DbSession
from app.models.opportunity import JobApplication, Opportunity
from app.models.profile import CareerProfile
from app.models.resume import MasterResume, ResumeVersion
from app.schemas.application import (
    ApplicationApproval,
    ApplicationCreate,
    ApplicationDetail,
    ApplicationOut,
    ApplicationPacketUpdate,
    ApplicationStatusUpdate,
)
from app.services.application_agent import prepare_application_packet, validate_status_transition

router = APIRouter()


async def _owned_application(db: DbSession, user_id: UUID, application_id: UUID) -> JobApplication:
    result = await db.execute(
        select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.user_id == user_id,
            JobApplication.deleted_at.is_(None),
        )
    )
    application = result.scalar_one_or_none()
    if not application:
        raise HTTPException(status_code=404, detail="Application packet not found")
    return application


@router.post("/", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def create_application_packet(request: ApplicationCreate, current_user: CurrentUser, db: DbSession):
    result = await db.execute(
        select(Opportunity).where(
            Opportunity.id == request.opportunity_id,
            Opportunity.user_id == current_user.id,
            Opportunity.deleted_at.is_(None),
        )
    )
    opportunity = result.scalar_one_or_none()
    if not opportunity:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    profile_result = await db.execute(
        select(CareerProfile).where(CareerProfile.user_id == current_user.id, CareerProfile.deleted_at.is_(None))
    )
    resume_result = await db.execute(
        select(MasterResume).where(MasterResume.user_id == current_user.id, MasterResume.deleted_at.is_(None))
    )
    profile = profile_result.scalar_one_or_none()
    master = resume_result.scalar_one_or_none()
    packet = prepare_application_packet(opportunity, profile, master.extracted_text if master else "")
    application = JobApplication(
        user_id=current_user.id,
        opportunity_id=opportunity.id,
        **packet,
    )
    db.add(application)
    await db.commit()
    await db.refresh(application)
    return application


@router.get("/", response_model=list[ApplicationDetail])
async def list_applications(
    current_user: CurrentUser,
    db: DbSession,
    application_status: Optional[str] = None,
):
    query = (
        select(JobApplication, Opportunity)
        .outerjoin(Opportunity, Opportunity.id == JobApplication.opportunity_id)
        .where(JobApplication.user_id == current_user.id, JobApplication.deleted_at.is_(None))
        .order_by(desc(JobApplication.updated_at))
    )
    if application_status:
        query = query.where(JobApplication.status == application_status)
    result = await db.execute(query)
    return [
        ApplicationDetail.model_validate(application).model_copy(update={
            "application_url": opportunity.original_application_url if opportunity else None,
            "location": opportunity.location if opportunity else None,
            "work_mode": opportunity.work_mode if opportunity else None,
        })
        for application, opportunity in result.all()
    ]


@router.get("/{application_id}", response_model=ApplicationDetail)
async def get_application(application_id: UUID, current_user: CurrentUser, db: DbSession):
    application = await _owned_application(db, current_user.id, application_id)
    opportunity = None
    if application.opportunity_id:
        result = await db.execute(select(Opportunity).where(Opportunity.id == application.opportunity_id))
        opportunity = result.scalar_one_or_none()
    return ApplicationDetail.model_validate(application).model_copy(update={
        "application_url": opportunity.original_application_url if opportunity else None,
        "location": opportunity.location if opportunity else None,
        "work_mode": opportunity.work_mode if opportunity else None,
    })


@router.put("/{application_id}", response_model=ApplicationOut)
async def update_application_packet(
    application_id: UUID,
    request: ApplicationPacketUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    application = await _owned_application(db, current_user.id, application_id)
    if application.status != "draft":
        raise HTTPException(status_code=409, detail="Only draft packets can be edited")
    if request.resume_version_id:
        result = await db.execute(
            select(ResumeVersion)
            .join(MasterResume, ResumeVersion.master_resume_id == MasterResume.id)
            .where(
                ResumeVersion.id == request.resume_version_id,
                ResumeVersion.deleted_at.is_(None),
                MasterResume.user_id == current_user.id,
                MasterResume.deleted_at.is_(None),
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Resume version not found")
    application.cover_letter = request.cover_letter.strip()
    application.form_answers = request.form_answers
    application.notes = request.notes.strip() if request.notes else None
    application.resume_version_id = request.resume_version_id
    await db.commit()
    await db.refresh(application)
    return application


@router.post("/{application_id}/approve", response_model=ApplicationOut)
async def approve_application(
    application_id: UUID,
    request: ApplicationApproval,
    current_user: CurrentUser,
    db: DbSession,
):
    application = await _owned_application(db, current_user.id, application_id)
    if not request.acknowledge_review:
        raise HTTPException(status_code=422, detail="Review and confirm the application packet before approval")
    try:
        validate_status_transition(application.status, "approved")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not application.cover_letter.strip():
        raise HTTPException(status_code=422, detail="Add a cover letter before approving")
    application.status = "approved"
    application.approved_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(application)
    return application


@router.patch("/{application_id}/status", response_model=ApplicationOut)
async def update_application_status(
    application_id: UUID,
    request: ApplicationStatusUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    application = await _owned_application(db, current_user.id, application_id)
    try:
        validate_status_transition(application.status, request.status)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    application.status = request.status
    if request.status == "submitted":
        application.submitted_at = datetime.now(timezone.utc)
    if request.notes is not None:
        application.notes = request.notes.strip() or None
    await db.commit()
    await db.refresh(application)
    return application
