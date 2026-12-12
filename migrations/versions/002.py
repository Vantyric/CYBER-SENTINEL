"""Bound lookups for each imported batch."""

from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.create_index("ix_events_batch", "events", ["batch"])


def downgrade():
    op.drop_index("ix_events_batch", table_name="events")
