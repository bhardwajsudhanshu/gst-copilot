"""Create non-superuser gst_app_user role (NOBYPASSRLS) so PostgreSQL enforces RLS."""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_rls_app_role"
down_revision: str | Sequence[str] | None = "0002_multi_tenant_rls"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gst_app_user') THEN
                CREATE ROLE gst_app_user NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOLOGIN;
            END IF;
        END
        $$;
        """
    )
    op.execute("GRANT USAGE ON SCHEMA public TO gst_app_user")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO gst_app_user"
    )
    op.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO gst_app_user")
    op.execute("GRANT gst_app_user TO CURRENT_USER")


def downgrade() -> None:
    op.execute("REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM gst_app_user")
    op.execute("REVOKE USAGE ON SCHEMA public FROM gst_app_user")
    op.execute("DROP ROLE IF EXISTS gst_app_user")
