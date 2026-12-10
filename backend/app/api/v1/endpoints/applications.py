from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import desc, func, select

from app.api.deps import CurrentUser, DbSession
from app.models.opportunity import JobApplication, Opportunity
from app.models.profile import CareerProfile
from app.models.resume import MasterResume, ResumeVersion
from app.models.email import EmailConnection
from app.models.outreach import OutreachDraft
from app.schemas.application import (
    ApplicationApproval,
    ApplicationCreate,
    ApplicationDetail,
    ApplicationOut,
    ApplicationPacketUpdate,
    ApplicationStatusUpdate,
)
from app.services.application_agent import prepare_application_materials, validate_status_transition
from app.services.email_alerts import SEND_SCOPES
from app.services.email_outreach import deliver_email, generate_outreach_draft
from app.services.resume_parser import extract_sections
from app.schemas.outreach import OutreachDraftCreate, OutreachDraftOut, OutreachDraftUpdate, OutreachSendRequest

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
    resume_text = master.extracted_text if master else ""
    packet, tailored_version_data = prepare_application_materials(opportunity, profile, resume_text or "")
    if tailored_version_data and master:
        tailored_version_data["content"]["source_resume_id"] = str(master.id)
        version = ResumeVersion(master_resume_id=master.id, **tailored_version_data)
        db.add(version)
        await db.flush()
        packet["resume_version_id"] = version.id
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


async def _owned_outreach_draft(db: DbSession, user_id: UUID, application_id: UUID, draft_id: UUID) -> OutreachDraft:
    result = await db.execute(select(OutreachDraft).where(
        OutreachDraft.id == draft_id,
        OutreachDraft.application_id == application_id,
        OutreachDraft.user_id == user_id,
        OutreachDraft.deleted_at.is_(None),
    ))
    draft = result.scalar_one_or_none()
    if draft is None:
        raise HTTPException(status_code=404, detail="Outreach draft not found")
    return draft


@router.post("/{application_id}/outreach-drafts", response_model=OutreachDraftOut, status_code=status.HTTP_201_CREATED)
async def create_outreach_draft(
    application_id: UUID,
    request: OutreachDraftCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    application = await _owned_application(db, current_user.id, application_id)
    profile_result = await db.execute(select(CareerProfile).where(
        CareerProfile.user_id == current_user.id, CareerProfile.deleted_at.is_(None)
    ))
    profile = profile_result.scalar_one_or_none()
    resume_result = await db.execute(select(MasterResume).where(
        MasterResume.user_id == current_user.id, MasterResume.deleted_at.is_(None)
    ))
    resume = resume_result.scalar_one_or_none()
    skills = [*(profile.skills or []), *(profile.programming_languages or []), *(profile.frameworks or [])] if profile else []
    if resume and resume.extracted_text:
        skills.extend(extract_sections(resume.extracted_text).skills)
    summary = profile.summary if profile else None
    subject, body = generate_outreach_draft(
        candidate_name=(profile.full_name if profile and profile.full_name else current_user.full_name),
        role=application.title,
        company=application.company,
        profile_summary=summary,
        skills=list(dict.fromkeys(skills)),
    )
    draft = OutreachDraft(
        user_id=current_user.id,
        application_id=application.id,
        recipient_email=str(request.recipient_email),
        subject=subject,
        body=body,
    )
    db.add(draft)
    await db.commit()
    await db.refresh(draft)
    return draft


@router.get("/{application_id}/outreach-drafts", response_model=list[OutreachDraftOut])
async def list_outreach_drafts(application_id: UUID, current_user: CurrentUser, db: DbSession):
    await _owned_application(db, current_user.id, application_id)
    result = await db.execute(select(OutreachDraft).where(
        OutreachDraft.application_id == application_id,
        OutreachDraft.user_id == current_user.id,
        OutreachDraft.deleted_at.is_(None),
    ).order_by(desc(OutreachDraft.created_at)))
    return result.scalars().all()


@router.put("/{application_id}/outreach-drafts/{draft_id}", response_model=OutreachDraftOut)
async def update_outreach_draft(
    application_id: UUID,
    draft_id: UUID,
    request: OutreachDraftUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    draft = await _owned_outreach_draft(db, current_user.id, application_id, draft_id)
    if draft.status != "draft":
        raise HTTPException(status_code=409, detail="Only unsent drafts can be edited")
    for field, value in request.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(draft, field, str(value) if field == "recipient_email" else value)
    await db.commit()
    await db.refresh(draft)
    return draft


@router.post("/{application_id}/outreach-drafts/{draft_id}/send", response_model=OutreachDraftOut)
async def send_outreach_draft(
    application_id: UUID,
    draft_id: UUID,
    request: OutreachSendRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    if not request.confirm_send:
        raise HTTPException(status_code=422, detail="Review the recipient and message and explicitly confirm sending")
    draft = await _owned_outreach_draft(db, current_user.id, application_id, draft_id)
    connection_result = await db.execute(select(EmailConnection).where(
        EmailConnection.user_id == current_user.id,
        EmailConnection.provider == request.provider,
        EmailConnection.deleted_at.is_(None),
    ))
    connection = connection_result.scalar_one_or_none()
    if connection is None:
        raise HTTPException(status_code=404, detail="Connect this mailbox before sending")
    if SEND_SCOPES[request.provider] not in (connection.granted_scopes or []):
        raise HTTPException(status_code=403, detail="Reconnect this mailbox and approve sending permission first")

    now = datetime.now(timezone.utc)
    sent_today = await db.execute(select(func.count()).select_from(OutreachDraft).where(
        OutreachDraft.user_id == current_user.id,
        OutreachDraft.status == "sent",
        OutreachDraft.sent_at >= now.replace(hour=0, minute=0, second=0, microsecond=0),
        OutreachDraft.deleted_at.is_(None),
    ))
    if int(sent_today.scalar_one()) >= 10:
        raise HTTPException(status_code=429, detail="Daily outreach limit reached (10 messages)")

    locked_result = await db.execute(select(OutreachDraft).where(
        OutreachDraft.id == draft.id,
        OutreachDraft.status == "draft",
        OutreachDraft.deleted_at.is_(None),
    ).with_for_update())
    draft = locked_result.scalar_one_or_none()
    if draft is None:
        raise HTTPException(status_code=409, detail="This draft is already sending or was already sent")
    draft.status = "sending"
    draft.provider = request.provider
    await db.commit()

    from app.api.v1.endpoints.email_integrations import _get_fresh_access_token

    import httpx
    try:
        access_token = await _get_fresh_access_token(connection, db)
        message_id = await deliver_email(request.provider, access_token, draft.recipient_email, draft.subject, draft.body)
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        draft.status = "draft"
        draft.provider = None
        await db.commit()
        raise HTTPException(status_code=502, detail="Mailbox provider rejected the message; the draft is ready to retry") from exc
    except httpx.RequestError as exc:
        # A provider timeout may happen after acceptance. Keep `sending` so retries cannot duplicate the message.
        raise HTTPException(status_code=502, detail="Send outcome could not be confirmed. Check the mailbox Sent Items before retrying.") from exc

    draft.status = "sent"
    draft.provider_message_id = message_id
    draft.sent_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(draft)
    return draft
