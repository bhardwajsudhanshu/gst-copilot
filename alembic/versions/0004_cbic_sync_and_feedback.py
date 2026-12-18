"""Add CBIC sync watcher ledger and tenant-isolated HITL citation feedback tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_cbic_sync_and_feedback"
down_revision: str | Sequence[str] | None = "0003_rls_app_role"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cbic_sync_items",
        sa.Column("sync_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_portal", sa.String(length=64), server_default="cbic", nullable=False),
        sa.Column("doc_id", sa.String(length=128), nullable=True),
        sa.Column("doc_number", sa.String(length=128), server_default="", nullable=False),
        sa.Column("title", sa.Text(), server_default="", nullable=False),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column(
            "target_citations",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("local_pdf_path", sa.Text(), server_default="", nullable=False),
        sa.Column("chunks_indexed", sa.Integer(), server_default="0", nullable=False),
        sa.Column("status", sa.String(length=32), server_default="discovered", nullable=False),
        sa.Column("error_message", sa.Text(), server_default="", nullable=False),
        sa.Column(
            "discovered_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("sha256"),
    )
    op.create_index("ix_cbic_sync_items_sha256", "cbic_sync_items", ["sha256"], unique=True)
    op.create_index("ix_cbic_sync_items_doc_id", "cbic_sync_items", ["doc_id"])

    op.create_table(
        "citation_feedback",
        sa.Column("feedback_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(length=64), server_default="public", nullable=False),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column("chunk_id", sa.String(length=160), nullable=False),
        sa.Column("citation_label", sa.String(length=160), server_default="", nullable=False),
        sa.Column("reason", sa.String(length=64), server_default="wrong_citation", nullable=False),
        sa.Column("notes", sa.Text(), server_default="", nullable=False),
        sa.Column("status", sa.String(length=32), server_default="open", nullable=False),
        sa.Column("reviewed_by", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_citation_feedback_tenant_id", "citation_feedback", ["tenant_id"])
    op.create_index("ix_citation_feedback_chunk_id", "citation_feedback", ["chunk_id"])
    op.create_index("ix_citation_feedback_status", "citation_feedback", ["status"])

    op.execute("ALTER TABLE citation_feedback ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE citation_feedback FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY rls_citation_feedback_isolation ON citation_feedback
        FOR ALL USING (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        WITH CHECK (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gst_app_user') THEN
                GRANT SELECT, INSERT, UPDATE, DELETE
                    ON cbic_sync_items, citation_feedback TO gst_app_user;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS rls_citation_feedback_isolation ON citation_feedback")
    op.execute("ALTER TABLE citation_feedback DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_citation_feedback_status", table_name="citation_feedback")
    op.drop_index("ix_citation_feedback_chunk_id", table_name="citation_feedback")
    op.drop_index("ix_citation_feedback_tenant_id", table_name="citation_feedback")
    op.drop_table("citation_feedback")

    op.drop_index("ix_cbic_sync_items_doc_id", table_name="cbic_sync_items")
    op.drop_index("ix_cbic_sync_items_sha256", table_name="cbic_sync_items")
    op.drop_table("cbic_sync_items")
