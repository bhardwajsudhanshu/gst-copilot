"""Add tenant_id isolation columns and PostgreSQL Row-Level Security (RLS) policies."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_multi_tenant_rls"
down_revision: str | Sequence[str] | None = "0001_bitemporal_gst_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "legal_documents",
        sa.Column("tenant_id", sa.String(length=64), server_default="public", nullable=False),
    )
    op.create_index("ix_legal_documents_tenant_id", "legal_documents", ["tenant_id"])

    op.add_column(
        "provision_versions",
        sa.Column("tenant_id", sa.String(length=64), server_default="public", nullable=False),
    )
    op.create_index("ix_provision_versions_tenant_id", "provision_versions", ["tenant_id"])

    op.add_column(
        "query_audit_logs",
        sa.Column("tenant_id", sa.String(length=64), server_default="public", nullable=False),
    )
    op.create_index("ix_query_audit_logs_tenant_id", "query_audit_logs", ["tenant_id"])

    # Enable and enforce RLS so tenant isolation holds for both application roles and owners.
    op.execute("ALTER TABLE legal_documents ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE legal_documents FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY rls_legal_documents_read ON legal_documents
        FOR SELECT USING (
            tenant_id = 'public'
            OR tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY rls_legal_documents_write ON legal_documents
        FOR ALL USING (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        WITH CHECK (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        """
    )

    op.execute("ALTER TABLE provision_versions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE provision_versions FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY rls_provision_versions_read ON provision_versions
        FOR SELECT USING (
            tenant_id = 'public'
            OR tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY rls_provision_versions_write ON provision_versions
        FOR ALL USING (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        WITH CHECK (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        """
    )

    op.execute("ALTER TABLE query_audit_logs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE query_audit_logs FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY rls_query_audit_logs_isolation ON query_audit_logs
        FOR ALL USING (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        WITH CHECK (
            tenant_id = COALESCE(NULLIF(current_setting('app.current_tenant', true), ''), 'public')
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS rls_query_audit_logs_isolation ON query_audit_logs")
    op.execute("ALTER TABLE query_audit_logs DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_query_audit_logs_tenant_id", table_name="query_audit_logs")
    op.drop_column("query_audit_logs", "tenant_id")

    op.execute("DROP POLICY IF EXISTS rls_provision_versions_write ON provision_versions")
    op.execute("DROP POLICY IF EXISTS rls_provision_versions_read ON provision_versions")
    op.execute("ALTER TABLE provision_versions DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_provision_versions_tenant_id", table_name="provision_versions")
    op.drop_column("provision_versions", "tenant_id")

    op.execute("DROP POLICY IF EXISTS rls_legal_documents_write ON legal_documents")
    op.execute("DROP POLICY IF EXISTS rls_legal_documents_read ON legal_documents")
    op.execute("ALTER TABLE legal_documents DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_legal_documents_tenant_id", table_name="legal_documents")
    op.drop_column("legal_documents", "tenant_id")
