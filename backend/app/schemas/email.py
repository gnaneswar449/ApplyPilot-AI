from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class EmailConnectionOut(BaseModel):
    provider: str
    email_address: str
    connected_at: datetime
    last_sync_at: Optional[datetime] = None


class EmailCandidate(BaseModel):
    message_id: str = Field(min_length=1, max_length=255)
    subject: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=2, max_length=255)
    company: str = Field(min_length=1, max_length=255)
    location: str = Field(default="Unknown", max_length=255)
    description: str = Field(default="", max_length=10000)
    application_url: HttpUrl
    posted_at: Optional[datetime] = None
    duplicate: bool = False


class EmailImportRequest(BaseModel):
    candidate: EmailCandidate
    work_mode: str = Field(default="any", max_length=50)
    employment_type: str = Field(default="unknown", max_length=100)


class EmailSyncOut(BaseModel):
    candidates: list[EmailCandidate]
    scanned_count: int
    ignored_count: int
