"""production hardening: auth, providers, indexes

Revision ID: 20250329_hardening
Revises: 20250328_0001
Create Date: 2025-03-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20250329_hardening"
down_revision: str | None = "20250328_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("failed_login_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("users", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))

    op.add_column(
        "source_providers",
        sa.Column("consecutive_failures", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "source_providers",
        sa.Column("circuit_open_until", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("family_id", sa.String(length=36), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["replaced_by_id"], ["refresh_tokens.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"], unique=False)

    op.create_index(
        "ix_alert_events_triggered_at",
        "alert_events",
        ["triggered_at"],
        unique=False,
    )
    op.create_index(
        "ix_ingestion_runs_started_at",
        "ingestion_runs",
        ["started_at"],
        unique=False,
    )
    op.create_index(
        "ix_account_approvals_status_created",
        "account_approvals",
        ["status", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_oil_benchmark_observations_benchmark_date",
        "oil_benchmark_observations",
        ["benchmark_code", "observation_date"],
        unique=False,
    )
    op.create_index(
        "ix_state_fuel_prices_state_grade_date",
        "state_fuel_prices",
        ["state_id", "fuel_grade_id", "price_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_state_fuel_prices_state_grade_date", table_name="state_fuel_prices")
    op.drop_index("ix_oil_benchmark_observations_benchmark_date", table_name="oil_benchmark_observations")
    op.drop_index("ix_account_approvals_status_created", table_name="account_approvals")
    op.drop_index("ix_ingestion_runs_started_at", table_name="ingestion_runs")
    op.drop_index("ix_alert_events_triggered_at", table_name="alert_events")
    op.drop_table("refresh_tokens")
    op.drop_column("source_providers", "circuit_open_until")
    op.drop_column("source_providers", "consecutive_failures")
    op.drop_column("users", "locked_until")
    op.drop_column("users", "failed_login_count")
