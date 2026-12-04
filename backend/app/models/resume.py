import uuid
from datetime import date
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Date, String, Text, ForeignKey, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User


class MasterResume(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "master_resumes"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsing_status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)  # pending, completed, failed, needs_review
    parsed_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="master_resume")
    versions: Mapped[List["ResumeVersion"]] = relationship(
        "ResumeVersion", back_populates="master_resume", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MasterResume(user_id={self.user_id}, filename={self.original_filename})>"


class ResumeVersion(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "resume_versions"

    master_resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("master_resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[dict] = mapped_column(JSONB, nullable=False)  # structured resume content
    rendered_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    match_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_master: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    export_status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)

    master_resume: Mapped["MasterResume"] = relationship("MasterResume", back_populates="versions")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ResumeVersion(id={self.id}, title={self.title})>"
