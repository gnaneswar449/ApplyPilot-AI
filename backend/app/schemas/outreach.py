from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OutreachDraftCreate(BaseModel):
    recipient_email: EmailStr


class OutreachDraftUpdate(BaseModel):
    recipient_email: EmailStr | None = None
    subject: str | None = Field(default=None, min_length=3, max_length=255)
    body: str | None = Field(default=None, min_length=20, max_length=10000)


class OutreachSendRequest(BaseModel):
    confirm_send: bool
    provider: Literal["gmail", "outlook"]


class OutreachDraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID
    recipient_email: str
    subject: str
    body: str
    status: str
    provider: str | None
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime
