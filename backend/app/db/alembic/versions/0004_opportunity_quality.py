"""link detected duplicate listings

Revision ID: 0004_opportunity_quality
Revises: 0003_opportunity_connectors
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0004_opportunity_quality"
down_revision: Union[str, None] = "0003_opportunity_connectors"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("opportunities", sa.Column("duplicate_of_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key(
        "fk_opportunities_duplicate_of_id_opportunities",
        "opportunities",
        "opportunities",
        ["duplicate_of_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_opportunities_duplicate_of_id", "opportunities", ["duplicate_of_id"])


def downgrade() -> None:
    op.drop_index("ix_opportunities_duplicate_of_id", table_name="opportunities")
    op.drop_constraint("fk_opportunities_duplicate_of_id_opportunities", "opportunities", type_="foreignkey")
    op.drop_column("opportunities", "duplicate_of_id")
