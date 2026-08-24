"""Create the immutable events table.

Revision ID: 20260824_0001
Revises:
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260824_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    payload_type = sa.JSON().with_variant(postgresql.JSONB, "postgresql")
    op.create_table(
        "events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("payload", payload_type, nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint("version > 0", name="ck_events_version_positive"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_id", "version", name="uq_events_entity_version"),
    )
    op.create_index("ix_events_entity_id", "events", ["entity_id"], unique=False)
    op.create_index("ix_events_entity_timestamp", "events", ["entity_id", "timestamp"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_events_entity_timestamp", table_name="events")
    op.drop_index("ix_events_entity_id", table_name="events")
    op.drop_table("events")
