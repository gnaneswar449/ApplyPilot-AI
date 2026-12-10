from datetime import datetime, timedelta, timezone
from typing import Annotated, Dict, List, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import case, desc, func, or_, select

from app.api.deps import CurrentUser, DbSession
from app.models.opportunity import Opportunity
from app.models.profile import CareerPreference, CareerProfile
from app.models.resume import MasterResume
from app.services.opportunity_quality import freshness_status as get_freshness_status
from app.services.relevance_filter import FilterCriteria, RelevanceFilter
from app.services.resume_parser import extract_sections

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
    score_breakdown: Dict[str, int] = {}
    eligibility_status: Optional[str] = None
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
    sort: Literal["recent", "oldest", "company", "title", "verified", "match"] = "recent",
    minimum_score: Annotated[Optional[int], Query(ge=0, le=100)] = None,
    eligibility: Optional[Literal["eligible", "needs_review", "ineligible"]] = None,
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
    profile_result = await db.execute(
        select(CareerProfile).where(CareerProfile.user_id == current_user.id, CareerProfile.deleted_at.is_(None))
    )
    preference_result = await db.execute(
        select(CareerPreference).where(CareerPreference.user_id == current_user.id, CareerPreference.deleted_at.is_(None))
    )
    resume_result = await db.execute(
        select(MasterResume).where(MasterResume.user_id == current_user.id, MasterResume.deleted_at.is_(None))
    )
    profile = profile_result.scalar_one_or_none()
    preferences = preference_result.scalar_one_or_none()
    resume = resume_result.scalar_one_or_none()
    profile_data = {
        column.name: getattr(profile, column.name)
        for column in CareerProfile.__table__.columns
    } if profile else {}
    preference_data = {
        column.name: getattr(preferences, column.name)
        for column in CareerPreference.__table__.columns
    } if preferences else {}
    resume_skills = extract_sections(resume.extracted_text).skills if resume and resume.extracted_text else []
    candidate = {"profile": profile_data, "preferences": preference_data, "resume_skills": resume_skills}
    criteria = FilterCriteria.from_candidate(candidate)
    matcher = RelevanceFilter(criteria)
    score_threshold = max(criteria.min_match_score, minimum_score or 0)

    orderings = {
        "recent": (desc(Opportunity.posted_date).nullslast(), desc(Opportunity.created_at)),
        "oldest": (Opportunity.posted_date.asc().nullslast(), Opportunity.created_at.asc()),
        "company": (func.lower(Opportunity.company).asc(), func.lower(Opportunity.title).asc()),
        "title": (func.lower(Opportunity.title).asc(), func.lower(Opportunity.company).asc()),
        "verified": (desc(Opportunity.last_verified_date).nullslast(), desc(Opportunity.created_at)),
        "match": (desc(Opportunity.posted_date).nullslast(), desc(Opportunity.created_at)),
    }
    result = await db.execute(
        select(Opportunity, freshness_expression.label("computed_freshness"))
        .where(*filters)
        .order_by(*orderings[sort])
    )
    items = []
    for opportunity, computed_freshness in result.all():
        match = matcher.filter_opportunity(
            {
                "id": str(opportunity.id),
                "title": opportunity.title,
                "company": opportunity.company,
                "location": opportunity.location,
                "work_mode": opportunity.work_mode,
                "employment_type": opportunity.employment_type,
                "required_skills": opportunity.required_skills or [],
                "preferred_skills": opportunity.preferred_skills or [],
                "description": opportunity.description,
            },
            {"skills": criteria.preferred_skills},
        )
        if score_threshold and (match.match_score is None or match.match_score < score_threshold):
            continue
        if eligibility and match.eligibility_status != eligibility:
            continue
        if not eligibility and match.eligibility_status == "ineligible":
            continue
        item = OpportunityOut.model_validate(opportunity).model_dump()
        item["freshness_status"] = computed_freshness or get_freshness_status(opportunity.last_verified_date)
        item["match_score"] = match.match_score
        item["match_explanation"] = match.explanation
        item["score_breakdown"] = match.score_breakdown
        item["eligibility_status"] = match.eligibility_status
        items.append(item)
    if sort == "match":
        items.sort(key=lambda item: item["match_score"] if item["match_score"] is not None else -1, reverse=True)
    return {"items": items[offset:offset + limit], "total": len(items), "limit": limit, "offset": offset}
