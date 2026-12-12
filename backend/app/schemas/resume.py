from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class MasterResumeBase(BaseModel):
    original_filename: str
    content_type: str
    file_size_bytes: int
    extracted_text: Optional[str] = None
    parsing_status: Optional[str] = None


class MasterResumeOut(MasterResumeBase):
    id: UUID
    user_id: UUID
    stored_path: str
    parsing_status: str
    parsed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeUploadResponse(BaseModel):
    id: UUID
    user_id: UUID
    original_filename: str
    parsing_status: str
    message: str


class ResumeBlobUpload(BaseModel):
    pathname: str = Field(min_length=1, max_length=512)
    original_filename: str = Field(min_length=1, max_length=255)


class ParsedResumeData(BaseModel):
    raw_text: str
    skills: List[str]
    education: List[Any]
    experience: List[Any]
    projects: List[Any]
    certifications: List[str]


class MasterResumeUpdate(BaseModel):
    extracted_text: Optional[str] = None
    skills: Optional[List[str]] = None
    education: Optional[List[Any]] = None
    experience: Optional[List[Any]] = None
    projects: Optional[List[Any]] = None
    certifications: Optional[List[str]] = None
    parsing_status: Optional[str] = None


class ResumeTailorRequest(BaseModel):
    target_role: str = Field(min_length=2, max_length=120)
    company: str = Field(default="", max_length=120)
    job_description: str = Field(min_length=40, max_length=12000)


class ResumeAnalysisRequest(BaseModel):
    job_description: str = Field(default="", max_length=12000)


class ResumeVersionUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    rendered_text: str = Field(min_length=1, max_length=30000)


class ResumeVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    content: dict[str, Any]
    rendered_text: Optional[str]
    match_score: Optional[int]
    is_master: bool
    created_at: datetime
    updated_at: datetime
