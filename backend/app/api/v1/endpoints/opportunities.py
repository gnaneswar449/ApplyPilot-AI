from datetime import datetime
from typing import Annotated, List, Optional
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import desc, select

from app.api.deps import CurrentUser
from app.api.v1.endpoints.connectors import DbSession
from app.models.opportunity import Opportunity

router = APIRouter()


class OpportunityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    company: str
    company_website: Optional[str]
    description: Optional[str]
    required_skills: Optional[List[str]]
    location: str
    work_mode: str
    employment_type: str
    salary_range: Optional[str]
    posted_date: Optional[datetime]
    last_verified_date: Optional[datetime]
    source_platform: str
    original_application_url: str
    match_score: Optional[int]
    match_explanation: Optional[str]


@router.get("/", response_model=List[OpportunityOut])
async def list_opportunities(
    current_user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    result = await db.execute(
        select(Opportunity)
        .where(Opportunity.user_id == current_user.id, Opportunity.deleted_at.is_(None))
        .order_by(desc(Opportunity.posted_date).nullslast(), desc(Opportunity.created_at))
        .offset(offset)
        .limit(limit)
    )
    return result.scalars().all()
