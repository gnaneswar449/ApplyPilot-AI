import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, String, Text, ForeignKey, Integer, Boolean, ARRAY, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


if TYPE_CHECKING:
    from app.models.user import User


class OpportunitySource(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "opportunity_sources"

    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    kind: Mapped[str] = mapped_column(String(50), nullable=False)  # public, api, email, partner
    config_schema: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    permission_scope: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    opportunities: Mapped[List["Opportunity"]] = relationship(back_populates="source")
    sync_history: Mapped[List["ConnectorSyncHistory"]] = relationship(back_populates="source")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<OpportunitySource(name={self.name})>"


class Opportunity(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "opportunities"
    __table_args__ = (
        UniqueConstraint("source_id", "source_internal_id", "user_id", name="uq_opportunity_source_user"),
    )

    source_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("opportunity_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_internal_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    company_website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    required_skills: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String), nullable=True)
    preferred_skills: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String), nullable=True)
    education_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    experience_requirements: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    work_mode: Mapped[str] = mapped_column(String(50), nullable=False)  # remote, hybrid, onsite, any
    employment_type: Mapped[str] = mapped_column(String(100), nullable=False)
    salary_range: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    posted_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_verified_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    application_deadline: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    source_platform: Mapped[str] = mapped_column(String(100), nullable=False)  # linkedin, indeed, etc.
    original_application_url: Mapped[str] = mapped_column(String(500), nullable=False)
    eligibility_status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="eligible"
    )  # eligible, needs_review, ineligible, expired, duplicate
    freshness_status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="fresh"
    )
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    match_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    match_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    duplicate_of_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("opportunities.id", ondelete="SET NULL"), nullable=True, index=True
    )

    user: Mapped["User"] = relationship("User", back_populates="opportunities")
    source: Mapped[Optional[OpportunitySource]] = relationship(back_populates="opportunities")
    duplicate_of: Mapped[Optional["Opportunity"]] = relationship(remote_side="Opportunity.id", uselist=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Opportunity(title={self.title}, company={self.company})>"


class ConnectorSyncHistory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "connector_sync_history"

    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("opportunity_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source: Mapped[OpportunitySource] = relationship(back_populates="sync_history")


class JobApplication(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "job_applications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    opportunity_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("opportunities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    resume_version_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resume_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    cover_letter: Mapped[str] = mapped_column(Text, nullable=False)
    form_answers: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    opportunity: Mapped[Optional[Opportunity]] = relationship()
