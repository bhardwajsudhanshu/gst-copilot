"""Initial bitemporal GST legal schema and query audit tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_bitemporal_gst_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "legal_documents",
        sa.Column("doc_id", sa.String(length=128), nullable=False),
        sa.Column("doc_type", sa.String(length=32), nullable=False),
        sa.Column("doc_number", sa.String(length=128), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("local_pdf_path", sa.Text(), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("doc_id"),
        sa.UniqueConstraint("sha256"),
    )
    op.create_index("ix_legal_documents_doc_type", "legal_documents", ["doc_type"])
    op.create_index("ix_legal_documents_effective_date", "legal_documents", ["effective_date"])

    op.create_table(
        "provision_versions",
        sa.Column("version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("doc_id", sa.String(length=128), nullable=False),
        sa.Column("act_or_rule", sa.String(length=128), nullable=False),
        sa.Column("citation_key", sa.String(length=128), nullable=False),
        sa.Column("section_or_rule", sa.String(length=128), nullable=False),
        sa.Column("parent_heading", sa.Text(), nullable=False),
        sa.Column("version_num", sa.Integer(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("is_current", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("amended_by_doc_id", sa.String(length=128), nullable=True),
        sa.Column("chunk_id", sa.String(length=160), nullable=False),
        sa.Column("text_sha256", sa.String(length=64), nullable=False),
        sa.Column("page_no", sa.Integer(), nullable=False),
        sa.Column("bbox_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("clause_text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["amended_by_doc_id"], ["legal_documents.doc_id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["doc_id"], ["legal_documents.doc_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("version_id"),
        sa.UniqueConstraint("chunk_id"),
    )
    op.create_index("ix_provision_versions_citation_key", "provision_versions", ["citation_key"])
    op.create_index(
        "ix_prov_citation_dates",
        "provision_versions",
        ["citation_key", "effective_from", "effective_to"],
    )
    op.create_index("ix_prov_current", "provision_versions", ["citation_key", "is_current"])

    op.create_table(
        "amendment_edges",
        sa.Column("edge_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_doc_id", sa.String(length=128), nullable=False),
        sa.Column("target_citation_key", sa.String(length=128), nullable=False),
        sa.Column("relation", sa.String(length=32), nullable=False),
        sa.Column("effective_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["source_doc_id"], ["legal_documents.doc_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("edge_id"),
    )
    op.create_index("ix_amendment_edges_target", "amendment_edges", ["target_citation_key"])
    op.create_index(
        "ix_edge_target_date", "amendment_edges", ["target_citation_key", "effective_date"]
    )

    op.create_table(
        "query_audit_logs",
        sa.Column("audit_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column("target_date_int", sa.Integer(), nullable=False),
        sa.Column("cache_hit", sa.Boolean(), nullable=False),
        sa.Column("retrieved_chunk_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("latency_ms_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_used", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("audit_id"),
    )


def downgrade() -> None:
    op.drop_table("query_audit_logs")
    op.drop_index("ix_edge_target_date", table_name="amendment_edges")
    op.drop_index("ix_amendment_edges_target", table_name="amendment_edges")
    op.drop_table("amendment_edges")
    op.drop_index("ix_prov_current", table_name="provision_versions")
    op.drop_index("ix_prov_citation_dates", table_name="provision_versions")
    op.drop_index("ix_provision_versions_citation_key", table_name="provision_versions")
    op.drop_table("provision_versions")
    op.drop_index("ix_legal_documents_effective_date", table_name="legal_documents")
    op.drop_index("ix_legal_documents_doc_type", table_name="legal_documents")
    op.drop_table("legal_documents")
