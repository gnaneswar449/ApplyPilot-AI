"""opportunity connector framework

Revision ID: 0003_opportunity_connectors
Revises: 0002_resume_tables
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_opportunity_connectors"
down_revision: Union[str, None] = "0002_resume_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "opportunity_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("display_name", sa.String(100), nullable=False),
        sa.Column("kind", sa.String(50), nullable=False),
        sa.Column("config_schema", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("permission_scope", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_opportunity_sources_name", "opportunity_sources", ["name"], unique=True)
    op.create_table(
        "opportunities",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_internal_id", sa.String(255), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("company", sa.String(255), nullable=False),
        sa.Column("company_website", sa.String(500), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("required_skills", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("preferred_skills", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("education_requirements", sa.String(255), nullable=True),
        sa.Column("experience_requirements", sa.String(100), nullable=True),
        sa.Column("location", sa.String(255), nullable=False),
        sa.Column("work_mode", sa.String(50), nullable=False),
        sa.Column("employment_type", sa.String(100), nullable=False),
        sa.Column("salary_range", sa.String(100), nullable=True),
        sa.Column("posted_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_verified_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("application_deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_platform", sa.String(100), nullable=False),
        sa.Column("original_application_url", sa.String(500), nullable=False),
        sa.Column("eligibility_status", sa.String(50), server_default=sa.text("'eligible'"), nullable=False),
        sa.Column("freshness_status", sa.String(50), server_default=sa.text("'fresh'"), nullable=False),
        sa.Column("is_duplicate", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("match_score", sa.Integer(), nullable=True),
        sa.Column("match_explanation", sa.Text(), nullable=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["source_id"], ["opportunity_sources.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id", "source_internal_id", "user_id", name="uq_opportunity_source_user"),
    )
    op.create_index("ix_opportunities_source_id", "opportunities", ["source_id"])
    op.create_index("ix_opportunities_source_internal_id", "opportunities", ["source_internal_id"])
    op.create_index("ix_opportunities_user_id", "opportunities", ["user_id"])
    op.create_table(
        "connector_sync_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("updated_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["source_id"], ["opportunity_sources.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_connector_sync_history_source_id", "connector_sync_history", ["source_id"])
    op.create_index("ix_connector_sync_history_user_id", "connector_sync_history", ["user_id"])
    op.execute(
        "INSERT INTO opportunity_sources "
        "(name, display_name, kind, config_schema, is_active, permission_scope) "
        "VALUES ('remote_ok', 'Remote OK', 'public', '{\"tags\":\"list[str]\"}'::jsonb, true, NULL)"
    )


def downgrade() -> None:
    op.drop_index("ix_connector_sync_history_user_id", table_name="connector_sync_history")
    op.drop_index("ix_connector_sync_history_source_id", table_name="connector_sync_history")
    op.drop_table("connector_sync_history")
    op.drop_index("ix_opportunities_user_id", table_name="opportunities")
    op.drop_index("ix_opportunities_source_internal_id", table_name="opportunities")
    op.drop_index("ix_opportunities_source_id", table_name="opportunities")
    op.drop_table("opportunities")
    op.drop_index("ix_opportunity_sources_name", table_name="opportunity_sources")
    op.drop_table("opportunity_sources")
