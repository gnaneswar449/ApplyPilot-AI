from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


ApplicationStatus = Literal["draft", "approved", "submitted", "interview", "rejected", "withdrawn"]


class ApplicationCreate(BaseModel):
    opportunity_id: UUID


class ApplicationPacketUpdate(BaseModel):
    cover_letter: str = Field(min_length=20, max_length=12000)
    form_answers: dict[str, Any] = Field(default_factory=dict)
    notes: Optional[str] = Field(default=None, max_length=5000)
    resume_version_id: Optional[UUID] = None


class ApplicationApproval(BaseModel):
    acknowledge_review: bool


class ApplicationStatusUpdate(BaseModel):
    status: Literal["submitted", "interview", "rejected", "withdrawn"]
    notes: Optional[str] = Field(default=None, max_length=5000)


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    opportunity_id: Optional[UUID]
    resume_version_id: Optional[UUID]
    title: str
    company: str
    status: ApplicationStatus
    cover_letter: str
    form_answers: dict[str, Any]
    notes: Optional[str]
    approved_at: Optional[datetime]
    submitted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class ApplicationDetail(ApplicationOut):
    application_url: Optional[str] = None
    location: Optional[str] = None
    work_mode: Optional[str] = None
