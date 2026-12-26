"""Persist extracted amendment footnotes separately from operative clause text."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_provision_footnotes"
down_revision: str | Sequence[str] | None = "0004_cbic_sync_and_feedback"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "provision_versions",
        sa.Column("footnotes", sa.Text(), server_default="", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("provision_versions", "footnotes")
