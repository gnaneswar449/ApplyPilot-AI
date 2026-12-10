"""register attributed public remote job feeds

Revision ID: 0007_public_job_sources
Revises: 0006_email_alerts
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0007_public_job_sources"
down_revision: Union[str, None] = "0006_email_alerts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    op.execute(
        "INSERT INTO opportunity_sources (name, display_name, kind, config_schema, is_active) VALUES "
        "('we_work_remotely', 'We Work Remotely', 'public', "
        "'{\"category\": [\"support\", \"product\", \"full-stack\", \"backend\", \"frontend\", \"programming\", \"sales-marketing\", \"management-finance\", \"design\", \"devops\", \"other\"], \"search\": \"string\"}'::jsonb, true), "
        "('jobicy', 'Jobicy', 'public', '{\"category\": \"string\", \"search\": \"string\"}'::jsonb, true) "
        "ON CONFLICT (name) DO UPDATE SET display_name = EXCLUDED.display_name, "
        "kind = EXCLUDED.kind, config_schema = EXCLUDED.config_schema, is_active = true"
    )


def downgrade() -> None:
    op.execute("DELETE FROM opportunity_sources WHERE name IN ('we_work_remotely', 'jobicy')")
