import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import String, Text, ForeignKey, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User


class CareerProfile(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "career_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Structured data (JSONB)
    education: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    skills: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    programming_languages: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    frameworks: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    projects: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    work_experience: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    internships: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    certifications: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)

    # Preferences (denormalized here for quick access; detailed in CareerPreference)
    preferred_job_titles: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    target_industries: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    preferred_locations: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    remote_preference: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # remote, hybrid, onsite, any
    employment_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    experience_level: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    salary_expectation: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    work_authorization: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    excluded_roles: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    excluded_companies: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="profile")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CareerProfile(user_id={self.user_id})>"


class CareerPreference(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "career_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    preferred_job_titles: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    target_industries: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    preferred_locations: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    remote_preference: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    employment_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    experience_level: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    min_salary: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_salary: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    work_authorization: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    excluded_roles: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    excluded_companies: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    preferred_sources: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    min_match_score: Mapped[Optional[int]] = mapped_column(Integer, default=0, nullable=False)
    email_notifications: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    in_app_notifications: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="preferences")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CareerPreference(user_id={self.user_id})>"
