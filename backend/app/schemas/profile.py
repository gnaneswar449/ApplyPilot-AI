from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class CareerProfileBase(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    education: Optional[Any] = None
    skills: Optional[List[str]] = None
    programming_languages: Optional[List[str]] = None
    frameworks: Optional[List[str]] = None
    projects: Optional[Any] = None
    work_experience: Optional[Any] = None
    internships: Optional[Any] = None
    certifications: Optional[List[str]] = None
    preferred_job_titles: Optional[List[str]] = None
    target_industries: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    remote_preference: Optional[str] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    salary_expectation: Optional[int] = None
    work_authorization: Optional[str] = None
    excluded_roles: Optional[List[str]] = None
    excluded_companies: Optional[List[str]] = None


class CareerProfileCreate(CareerProfileBase):
    pass


class CareerProfileUpdate(CareerProfileBase):
    pass


class CareerProfileOut(CareerProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime

class CareerPreferenceBase(BaseModel):
    preferred_job_titles: Optional[List[str]] = None
    target_industries: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    remote_preference: Optional[str] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    min_salary: Optional[int] = None
    max_salary: Optional[int] = None
    work_authorization: Optional[str] = None
    excluded_roles: Optional[List[str]] = None
    excluded_companies: Optional[List[str]] = None
    preferred_sources: Optional[List[str]] = None
    min_match_score: Optional[int] = 0
    email_notifications: Optional[bool] = True
    in_app_notifications: Optional[bool] = True


class CareerPreferenceCreate(CareerPreferenceBase):
    pass


class CareerPreferenceUpdate(CareerPreferenceBase):
    pass


class CareerPreferenceOut(CareerPreferenceBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
