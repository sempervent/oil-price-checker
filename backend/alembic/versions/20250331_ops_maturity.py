"""Ops maturity: alert dedup/ack, data quality findings

Revision ID: 20250331_ops
Revises: 20250330_rc
Create Date: 2026-03-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20250331_ops"
down_revision: str | None = "20250330_rc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("alert_events", sa.Column("dedup_key", sa.String(length=256), nullable=True))
    op.add_column(
        "alert_events",
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "alert_events",
        sa.Column("acknowledged_by_user_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_alert_events_ack_user",
        "alert_events",
        "users",
        ["acknowledged_by_user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_alert_events_dedup_lookup", "alert_events", ["alert_rule_id", "dedup_key"])

    op.create_table(
        "data_quality_findings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("finding_type", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("context", JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("dedup_fingerprint", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("cleared_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_by_user_id", sa.Integer(), nullable=True),
        sa.Column("source_provider_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["acknowledged_by_user_id"],
            ["users.id"],
            name="fk_dqf_ack_user",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_provider_id"],
            ["source_providers.id"],
            name="fk_dqf_provider",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dqf_created_at", "data_quality_findings", ["created_at"])
    op.create_index("ix_dqf_fingerprint", "data_quality_findings", ["dedup_fingerprint"])
    op.create_index("ix_dqf_open", "data_quality_findings", ["cleared_at"])


def downgrade() -> None:
    op.drop_index("ix_dqf_open", table_name="data_quality_findings")
    op.drop_index("ix_dqf_fingerprint", table_name="data_quality_findings")
    op.drop_index("ix_dqf_created_at", table_name="data_quality_findings")
    op.drop_table("data_quality_findings")

    op.drop_index("ix_alert_events_dedup_lookup", table_name="alert_events")
    op.drop_constraint("fk_alert_events_ack_user", "alert_events", type_="foreignkey")
    op.drop_column("alert_events", "acknowledged_by_user_id")
    op.drop_column("alert_events", "acknowledged_at")
    op.drop_column("alert_events", "dedup_key")
