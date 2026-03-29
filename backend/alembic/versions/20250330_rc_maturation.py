"""RC maturation: durable JWT revocation, run correlation, provider quarantine

Revision ID: 20250330_rc
Revises: 20250329_hardening
Create Date: 2026-03-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20250330_rc"
down_revision: str | None = "20250329_hardening"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "revoked_access_jtis",
        sa.Column("jti", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "revoked_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("jti"),
    )
    op.create_index(
        "ix_revoked_access_jtis_expires_at",
        "revoked_access_jtis",
        ["expires_at"],
    )

    op.add_column(
        "ingestion_runs",
        sa.Column("correlation_id", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "ingestion_runs",
        sa.Column("trigger_source", sa.String(length=32), nullable=True),
    )
    op.create_index(
        "ix_ingestion_runs_correlation_id",
        "ingestion_runs",
        ["correlation_id"],
    )

    op.add_column(
        "source_providers",
        sa.Column("schema_drift_failures", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "source_providers",
        sa.Column("auto_disabled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "source_providers",
        sa.Column("auto_disabled_reason", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("source_providers", "auto_disabled_reason")
    op.drop_column("source_providers", "auto_disabled_at")
    op.drop_column("source_providers", "schema_drift_failures")

    op.drop_index("ix_ingestion_runs_correlation_id", table_name="ingestion_runs")
    op.drop_column("ingestion_runs", "trigger_source")
    op.drop_column("ingestion_runs", "correlation_id")

    op.drop_index("ix_revoked_access_jtis_expires_at", table_name="revoked_access_jtis")
    op.drop_table("revoked_access_jtis")
