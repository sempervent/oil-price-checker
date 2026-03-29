"""initial schema with postgis

Revision ID: 20250328_0001
Revises:
Create Date: 2025-03-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20250328_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS postgis"))

    op.create_table(
        "source_providers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("base_url", sa.String(length=500), nullable=True),
        sa.Column("parser_version", sa.String(length=32), nullable=False),
        sa.Column("fetch_cadence_seconds", sa.Integer(), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("compliance_notes", sa.Text(), nullable=True),
        sa.Column("last_successful_fetch_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("expected_freshness_hours", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_source_providers_code", "source_providers", ["code"], unique=False)

    userrole = sa.Enum("admin", "user", name="userrole")
    approvalstatus = sa.Enum("pending", "approved", "rejected", name="accountapprovalstatus")
    userrole.create(op.get_bind(), checkfirst=True)
    approvalstatus.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=True),
        sa.Column("role", userrole, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("approval_status", approvalstatus, nullable=False),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=False)

    op.create_table(
        "account_approvals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("status", approvalstatus, nullable=False),
        sa.Column("reviewed_by_id", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "states",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("fips", sa.String(length=2), nullable=False),
        sa.Column("postal_code", sa.String(length=2), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("geom", Geometry(geometry_type="MULTIPOLYGON", srid=4326), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fips"),
        sa.UniqueConstraint("postal_code"),
    )
    op.create_index("ix_states_fips", "states", ["fips"], unique=False)
    op.create_index("ix_states_postal_code", "states", ["postal_code"], unique=False)

    fuelgradecode = sa.Enum(
        "REGULAR",
        "MIDGRADE",
        "PREMIUM",
        "DIESEL",
        "E85",
        name="fuelgradecode",
    )
    benchmarkcode = sa.Enum("WTI", "BRENT", "OPEC_BASKET", name="benchmarkcode")
    ingestionstatus = sa.Enum(
        "pending", "running", "success", "partial", "failed", name="ingestionrunstatus"
    )
    fuelgradecode.create(op.get_bind(), checkfirst=True)
    benchmarkcode.create(op.get_bind(), checkfirst=True)
    ingestionstatus.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "fuel_grades",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", fuelgradecode, nullable=False),
        sa.Column("label", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_provider_id", sa.Integer(), nullable=False),
        sa.Column("status", ingestionstatus, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("records_ingested", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("celery_task_id", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_provider_id"],
            ["source_providers.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ingestion_runs_source_provider_id",
        "ingestion_runs",
        ["source_provider_id"],
        unique=False,
    )

    op.create_table(
        "oil_benchmark_observations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("benchmark_code", benchmarkcode, nullable=False),
        sa.Column("observation_date", sa.Date(), nullable=False),
        sa.Column("price_usd_per_bbl", sa.Numeric(18, 4), nullable=False),
        sa.Column("source_provider_id", sa.Integer(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("confidence_notes", sa.Text(), nullable=True),
        sa.Column("ingestion_run_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["ingestion_runs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["source_provider_id"],
            ["source_providers.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "benchmark_code",
            "observation_date",
            "source_provider_id",
            name="uq_oil_benchmark_observation",
        ),
    )
    op.create_index(
        "ix_oil_benchmark_observations_observation_date",
        "oil_benchmark_observations",
        ["observation_date"],
        unique=False,
    )
    op.create_index(
        "ix_oil_benchmark_observations_source_provider_id",
        "oil_benchmark_observations",
        ["source_provider_id"],
        unique=False,
    )

    op.create_table(
        "state_fuel_prices",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("state_id", sa.Integer(), nullable=False),
        sa.Column("fuel_grade_id", sa.Integer(), nullable=False),
        sa.Column("price_date", sa.Date(), nullable=False),
        sa.Column("price_per_gallon", sa.Numeric(12, 4), nullable=False),
        sa.Column("source_provider_id", sa.Integer(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("confidence_notes", sa.Text(), nullable=True),
        sa.Column("ingestion_run_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["fuel_grade_id"],
            ["fuel_grades.id"],
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["ingestion_runs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["source_provider_id"],
            ["source_providers.id"],
        ),
        sa.ForeignKeyConstraint(
            ["state_id"],
            ["states.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "state_id",
            "fuel_grade_id",
            "price_date",
            "source_provider_id",
            name="uq_state_fuel_price",
        ),
    )
    op.create_index(
        "ix_state_fuel_prices_state_id", "state_fuel_prices", ["state_id"], unique=False
    )
    op.create_index(
        "ix_state_fuel_prices_fuel_grade_id",
        "state_fuel_prices",
        ["fuel_grade_id"],
        unique=False,
    )
    op.create_index(
        "ix_state_fuel_prices_price_date", "state_fuel_prices", ["price_date"], unique=False
    )
    op.create_index(
        "ix_state_fuel_prices_source_provider_id",
        "state_fuel_prices",
        ["source_provider_id"],
        unique=False,
    )

    op.create_table(
        "raw_source_payloads",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_provider_id", sa.Integer(), nullable=False),
        sa.Column("ingestion_run_id", sa.Integer(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("content_type", sa.String(length=128), nullable=True),
        sa.Column("payload", JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["ingestion_runs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["source_provider_id"],
            ["source_providers.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_raw_source_payloads_source_provider_id",
        "raw_source_payloads",
        ["source_provider_id"],
        unique=False,
    )
    op.create_index(
        "ix_raw_source_payloads_ingestion_run_id",
        "raw_source_payloads",
        ["ingestion_run_id"],
        unique=False,
    )

    alertruletype = sa.Enum(
        "threshold_state_price",
        "pct_change_dod",
        "source_stale",
        "cross_source_divergence",
        "benchmark_spike",
        "anomaly_zscore",
        "scheduled_comparison",
        name="alertruletype",
    )
    alertseverity = sa.Enum("info", "warning", "critical", name="alerteventseverity")
    alertruletype.create(op.get_bind(), checkfirst=True)
    alertseverity.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "alert_rules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("rule_type", alertruletype, nullable=False),
        sa.Column("config", JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("owner_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "alert_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("alert_rule_id", sa.Integer(), nullable=False),
        sa.Column("triggered_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("severity", alertseverity, nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("context", JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["alert_rule_id"], ["alert_rules.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_alert_events_alert_rule_id", "alert_events", ["alert_rule_id"], unique=False
    )
    op.create_index(
        "ix_alert_events_triggered_at", "alert_events", ["triggered_at"], unique=False
    )

    op.create_table(
        "source_health_checks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_provider_id", sa.Integer(), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("healthy", sa.Boolean(), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_provider_id"],
            ["source_providers.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_source_health_checks_source_provider_id",
        "source_health_checks",
        ["source_provider_id"],
        unique=False,
    )
    op.create_index(
        "ix_source_health_checks_checked_at", "source_health_checks", ["checked_at"], unique=False
    )

    op.create_table(
        "audit_log",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("resource_type", sa.String(length=128), nullable=True),
        sa.Column("resource_id", sa.String(length=64), nullable=True),
        sa.Column("details", JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_log_action", "audit_log", ["action"], unique=False)
    op.create_index("ix_audit_log_created_at", "audit_log", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_table("audit_log")
    op.drop_table("source_health_checks")
    op.drop_table("alert_events")
    op.drop_table("alert_rules")
    op.drop_table("raw_source_payloads")
    op.drop_table("state_fuel_prices")
    op.drop_table("oil_benchmark_observations")
    op.drop_table("ingestion_runs")
    op.drop_table("fuel_grades")
    op.drop_table("states")
    op.drop_table("account_approvals")
    op.drop_table("users")
    op.drop_table("source_providers")

    for name in (
        "alerteventseverity",
        "alertruletype",
        "ingestionrunstatus",
        "benchmarkcode",
        "fuelgradecode",
        "accountapprovalstatus",
        "userrole",
    ):
        sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)

    op.execute(sa.text("DROP EXTENSION IF EXISTS postgis"))
