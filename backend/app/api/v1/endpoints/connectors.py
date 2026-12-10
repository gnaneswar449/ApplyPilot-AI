from datetime import datetime, timezone
from typing import Annotated, Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_db_session
from app.models.opportunity import ConnectorSyncHistory, Opportunity, OpportunitySource
from app.services.connector import ConnectorFactory
from app.services.connectors import remote_ok  # noqa: F401 - registers the built-in connector
from app.services.connectors.remote_ok import parse_remote_ok_date

router = APIRouter()
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


class SyncRequest(BaseModel):
    tags: Optional[List[str] | str] = None


def _opportunity_values(job: Any, user_id: UUID, source_id: UUID) -> Dict[str, Any]:
    return {
        "source_id": source_id,
        "source_internal_id": job.id,
        "title": job.title,
        "company": job.company,
        "company_website": job.company_website,
        "description": job.description,
        "required_skills": job.required_skills,
        "preferred_skills": job.preferred_skills,
        "education_requirements": job.education_requirements,
        "experience_requirements": job.experience_requirements,
        "location": job.location,
        "work_mode": job.work_mode,
        "employment_type": job.employment_type,
        "salary_range": job.salary_range,
        "posted_date": parse_remote_ok_date(job.posted_date),
        "last_verified_date": parse_remote_ok_date(job.last_verified_date),
        "application_deadline": parse_remote_ok_date(job.application_deadline),
        "source_platform": job.source_platform,
        "original_application_url": job.original_application_url,
        "eligibility_status": job.eligibility_status,
        "freshness_status": job.freshness_status,
        "is_duplicate": job.is_duplicate,
        "match_score": job.match_score,
        "match_explanation": job.match_explanation,
        "user_id": user_id,
        "deleted_at": None,
    }


@router.get("")
async def list_connectors(current_user: CurrentUser, db: DbSession):
    result = await db.execute(select(OpportunitySource).where(OpportunitySource.is_active.is_(True)))
    sources = {source.name: source for source in result.scalars().all()}
    return [
        {
            "name": name,
            "display_name": sources[name].display_name if name in sources else name,
            "kind": sources[name].kind if name in sources else "public",
            "is_active": name in sources,
            "requires_auth": False,
            "config_schema": sources[name].config_schema if name in sources else None,
        }
        for name in ConnectorFactory.list_registered()
    ]


@router.post("/{connector_name}/sync")
async def sync_connector(
    connector_name: str,
    payload: SyncRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    try:
        connector_class = ConnectorFactory.get(connector_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Unknown connector.") from exc

    result = await db.execute(
        select(OpportunitySource).where(
            OpportunitySource.name == connector_name,
            OpportunitySource.is_active.is_(True),
        )
    )
    source = result.scalar_one_or_none()
    if source is None:
        raise HTTPException(status_code=404, detail="Connector is not active.")

    connector = connector_class()
    try:
        config = connector.normalize_config(payload.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    started_at = datetime.now(timezone.utc)
    history = ConnectorSyncHistory(
        source_id=source.id,
        user_id=current_user.id,
        status="running",
        started_at=started_at,
    )
    db.add(history)
    try:
        connected, message = await connector.connect()
        if not connected:
            raise RuntimeError(message)
        jobs, summary = await connector.fetch_opportunities(**config)
        created_count = 0
        updated_count = 0
        for job in jobs:
            values = _opportunity_values(job, current_user.id, source.id)
            existing_result = await db.execute(
                select(Opportunity).where(
                    Opportunity.source_id == source.id,
                    Opportunity.source_internal_id == job.id,
                    Opportunity.user_id == current_user.id,
                )
            )
            opportunity = existing_result.scalar_one_or_none()
            if opportunity is None:
                db.add(Opportunity(**values))
                created_count += 1
            else:
                for key, value in values.items():
                    setattr(opportunity, key, value)
                updated_count += 1

        history.status = "succeeded"
        history.fetched_count = len(jobs)
        history.created_count = created_count
        history.updated_count = updated_count
        history.completed_at = datetime.now(timezone.utc)
        await db.commit()
        return {
            "connector": connector_name,
            "status": history.status,
            "summary": summary,
            "fetched_count": history.fetched_count,
            "created_count": history.created_count,
            "updated_count": history.updated_count,
            "completed_at": history.completed_at,
        }
    except Exception as exc:
        await db.rollback()
        failed_history = ConnectorSyncHistory(
            source_id=source.id,
            user_id=current_user.id,
            status="failed",
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
            error_message=str(exc)[:2000],
        )
        db.add(failed_history)
        await db.commit()
        raise HTTPException(status_code=502, detail="The source sync failed. See sync history for details.") from exc


@router.get("/sync-history")
async def get_sync_history(
    current_user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    result = await db.execute(
        select(ConnectorSyncHistory, OpportunitySource.name, OpportunitySource.display_name)
        .join(OpportunitySource, ConnectorSyncHistory.source_id == OpportunitySource.id)
        .where(ConnectorSyncHistory.user_id == current_user.id)
        .order_by(desc(ConnectorSyncHistory.started_at))
        .limit(limit)
    )
    return [
        {
            "id": history.id,
            "connector": name,
            "display_name": display_name,
            "status": history.status,
            "started_at": history.started_at,
            "completed_at": history.completed_at,
            "fetched_count": history.fetched_count,
            "created_count": history.created_count,
            "updated_count": history.updated_count,
            "error_message": history.error_message,
        }
        for history, name, display_name in result.all()
    ]
