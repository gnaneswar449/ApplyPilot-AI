from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel


class MasterResumeBase(BaseModel):
    original_filename: str
    content_type: str
    file_size_bytes: int
    extracted_text: Optional[str] = None
    parsing_status: Optional[str] = None


class MasterResumeOut(MasterResumeBase):
    id: str
    user_id: str
    stored_path: str
    parsing_status: str
    parsed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ResumeUploadResponse(BaseModel):
    id: str
    user_id: str
    original_filename: str
    parsing_status: str
    message: str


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
