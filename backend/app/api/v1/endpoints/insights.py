from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.models.opportunity import Opportunity
from app.models.profile import CareerProfile
from app.models.resume import MasterResume
from app.schemas.career_intelligence import CareerIntelligenceOut, CareerIntelligenceRequest
from app.services.career_intelligence import analyze_career_intelligence

router = APIRouter()


@router.post("/analyze", response_model=CareerIntelligenceOut)
async def analyze_career_path(
    request: CareerIntelligenceRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    roles: list[dict] = []
    if request.opportunity_ids:
        opportunities_result = await db.execute(
            select(Opportunity).where(
                Opportunity.id.in_(request.opportunity_ids),
                Opportunity.user_id == current_user.id,
                Opportunity.deleted_at.is_(None),
                Opportunity.is_duplicate.is_(False),
            )
        )
        opportunities = opportunities_result.scalars().all()
        found_ids = {opportunity.id for opportunity in opportunities}
        if found_ids != set(request.opportunity_ids):
            raise HTTPException(status_code=404, detail="One or more selected opportunities were not found")
        roles.extend({
            "title": opportunity.title,
            "company": opportunity.company,
            "description": opportunity.description or "",
            "required_skills": opportunity.required_skills or [],
            "preferred_skills": opportunity.preferred_skills or [],
        } for opportunity in opportunities)

    if request.job_description and request.job_description.strip():
        roles.insert(0, {
            "title": (request.target_role or "").strip() or "Custom target role",
            "company": None,
            "description": request.job_description.strip(),
            "required_skills": [],
            "preferred_skills": [],
        })
    elif request.target_role and request.target_role.strip() and not roles:
        roles.append({
            "title": request.target_role.strip(),
            "company": None,
            "description": "",
            "required_skills": [],
            "preferred_skills": [],
        })

    profile_result = await db.execute(
        select(CareerProfile).where(
            CareerProfile.user_id == current_user.id,
            CareerProfile.deleted_at.is_(None),
        )
    )
    profile = profile_result.scalar_one_or_none()
    resume_result = await db.execute(
        select(MasterResume).where(
            MasterResume.user_id == current_user.id,
            MasterResume.deleted_at.is_(None),
        )
    )
    resume = resume_result.scalar_one_or_none()
    profile_skills = []
    if profile:
        profile_skills = [
            *(profile.skills or []),
            *(profile.programming_languages or []),
            *(profile.frameworks or []),
            *(profile.certifications or []),
        ]
    analysis = analyze_career_intelligence(
        roles=roles,
        profile_skills=profile_skills,
        resume_text=resume.extracted_text or "" if resume else "",
    )

    recommendations_result = await db.execute(
        select(Opportunity)
        .where(
            Opportunity.user_id == current_user.id,
            Opportunity.deleted_at.is_(None),
            Opportunity.is_duplicate.is_(False),
            Opportunity.eligibility_status != "ineligible",
        )
        .order_by(Opportunity.match_score.desc().nullslast(), Opportunity.created_at.desc())
        .limit(5)
    )
    analysis["recommended_roles"] = recommendations_result.scalars().all()
    return analysis
