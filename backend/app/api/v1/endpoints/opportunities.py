from datetime import datetime, timedelta, timezone
from typing import Annotated, List, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import case, desc, func, or_, select

from app.api.deps import CurrentUser, DbSession
from app.models.opportunity import Opportunity
from app.services.opportunity_quality import freshness_status as get_freshness_status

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
    is_duplicate: bool
    duplicate_of_id: Optional[UUID]
    freshness_status: Optional[str] = None


class OpportunityPage(BaseModel):
    items: List[OpportunityOut]
    total: int
    limit: int
    offset: int


def _freshness_expression(cutoff: datetime):
    return case(
        (Opportunity.last_verified_date.is_(None), "unknown"),
        (Opportunity.last_verified_date >= cutoff, "fresh"),
        else_="stale",
    )


def _listing_filters(
    user_id: UUID,
    q: Optional[str],
    company: Optional[str],
    location: Optional[str],
    source: Optional[str],
    work_mode: Optional[str],
    employment_type: Optional[str],
    freshness: Optional[str],
    include_duplicates: bool,
    freshness_expression,
):
    filters = [Opportunity.user_id == user_id, Opportunity.deleted_at.is_(None)]
    if q:
        query = f"%{q.strip()}%"
        filters.append(
            or_(
                Opportunity.title.ilike(query),
                Opportunity.company.ilike(query),
                Opportunity.location.ilike(query),
                Opportunity.description.ilike(query),
            )
        )
    if company:
        filters.append(Opportunity.company.ilike(f"%{company.strip()}%"))
    if location:
        filters.append(Opportunity.location.ilike(f"%{location.strip()}%"))
    if source:
        filters.append(Opportunity.source_platform == source)
    if work_mode:
        filters.append(Opportunity.work_mode == work_mode)
    if employment_type:
        filters.append(Opportunity.employment_type.ilike(f"%{employment_type.strip()}%"))
    if freshness:
        filters.append(freshness_expression == freshness)
    if not include_duplicates:
        filters.append(Opportunity.is_duplicate.is_(False))
    return filters


@router.get("/", response_model=OpportunityPage)
async def list_opportunities(
    current_user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    q: Annotated[Optional[str], Query(max_length=100)] = None,
    company: Annotated[Optional[str], Query(max_length=100)] = None,
    location: Annotated[Optional[str], Query(max_length=100)] = None,
    source: Annotated[Optional[str], Query(max_length=100)] = None,
    work_mode: Optional[Literal["remote", "hybrid", "onsite", "any"]] = None,
    employment_type: Annotated[Optional[str], Query(max_length=50)] = None,
    freshness: Optional[Literal["fresh", "stale", "unknown"]] = None,
    include_duplicates: bool = False,
    sort: Literal["recent", "oldest", "company", "title", "verified"] = "recent",
):
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    freshness_expression = _freshness_expression(cutoff)
    filters = _listing_filters(
        current_user.id,
        q,
        company,
        location,
        source,
        work_mode,
        employment_type,
        freshness,
        include_duplicates,
        freshness_expression,
    )
    count_result = await db.execute(select(func.count(Opportunity.id)).where(*filters))
    orderings = {
        "recent": (desc(Opportunity.posted_date).nullslast(), desc(Opportunity.created_at)),
        "oldest": (Opportunity.posted_date.asc().nullslast(), Opportunity.created_at.asc()),
        "company": (func.lower(Opportunity.company).asc(), func.lower(Opportunity.title).asc()),
        "title": (func.lower(Opportunity.title).asc(), func.lower(Opportunity.company).asc()),
        "verified": (desc(Opportunity.last_verified_date).nullslast(), desc(Opportunity.created_at)),
    }
    result = await db.execute(
        select(Opportunity, freshness_expression.label("computed_freshness"))
        .where(*filters)
        .order_by(*orderings[sort])
        .offset(offset)
        .limit(limit)
    )
    items = []
    for opportunity, computed_freshness in result.all():
        item = OpportunityOut.model_validate(opportunity).model_dump()
        item["freshness_status"] = computed_freshness or get_freshness_status(opportunity.last_verified_date)
        items.append(item)
    return {"items": items, "total": count_result.scalar_one(), "limit": limit, "offset": offset}
