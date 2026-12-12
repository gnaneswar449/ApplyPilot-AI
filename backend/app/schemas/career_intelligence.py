from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CareerIntelligenceRequest(BaseModel):
    target_role: Optional[str] = Field(default=None, max_length=255)
    job_description: Optional[str] = Field(default=None, max_length=20000)
    opportunity_ids: list[UUID] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def require_input(self):
        has_target_role = bool(self.target_role and self.target_role.strip())
        has_job_description = bool(self.job_description and self.job_description.strip())
        if not has_target_role and not has_job_description and not self.opportunity_ids:
            raise ValueError("Enter a target role, paste a job description, or select saved opportunities")
        return self


class RoleRecommendation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    company: str
    match_score: Optional[int]
    eligibility_status: str
    source_platform: str
    original_application_url: str


class CareerIntelligenceOut(BaseModel):
    candidate_skills: list[str]
    roles: list[dict]
    overall_coverage_percent: Optional[int]
    learning_priorities: list[dict]
    interview_questions: list[dict]
    recommended_roles: list[RoleRecommendation]
    evidence_note: str
