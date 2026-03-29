import json
import logging

import click
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password
from app.data.us_states import US_STATES
from app.db_sync import sync_session_factory
from app.models.enums import AccountApprovalStatus, FuelGradeCode, UserRole
from app.models.geo import State
from app.models.pricing import FuelGrade
from app.models.provider import SourceProvider
from app.models.user import User
from app.services.ingestion_sync import run_ingestion_for_provider_code, seed_demo_prices_if_empty
from app.services.replay import list_raw_payloads, replay_payload_report

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _seed_providers() -> None:
    session_factory = sync_session_factory()
    with session_factory() as session:
        rows = [
            SourceProvider(
                code="eia",
                name="U.S. Energy Information Administration",
                base_url="https://api.eia.gov/v2",
                parser_version="1.0.0",
                fetch_cadence_seconds=6 * 3600,
                compliance_notes="Official API; requires API key.",
                expected_freshness_hours=36.0,
            ),
            SourceProvider(
                code="opec",
                name="OPEC Reference Basket",
                base_url=str(get_settings().opec_basket_url),
                parser_version="1.1.0",
                fetch_cadence_seconds=24 * 3600,
                compliance_notes="Public basket archive; verify current URL.",
                expected_freshness_hours=72.0,
            ),
            SourceProvider(
                code="aaa",
                name="AAA Gas Prices",
                base_url=str(get_settings().aaa_gas_prices_url),
                parser_version="1.0.0",
                fetch_cadence_seconds=12 * 3600,
                compliance_notes="Scraping fallback; review robots/TOS (see docs/providers.md).",
                expected_freshness_hours=48.0,
            ),
        ]
        for row in rows:
            existing = session.scalar(select(SourceProvider).where(SourceProvider.code == row.code))
            if existing is None:
                session.add(row)
        session.commit()


def _seed_fuel_grades() -> None:
    session_factory = sync_session_factory()
    labels = {
        FuelGradeCode.regular: "Regular",
        FuelGradeCode.midgrade: "Mid-grade",
        FuelGradeCode.premium: "Premium",
        FuelGradeCode.diesel: "Diesel",
        FuelGradeCode.e85: "E85",
    }
    with session_factory() as session:
        for code, label in labels.items():
            existing = session.scalar(select(FuelGrade).where(FuelGrade.code == code))
            if existing is None:
                session.add(FuelGrade(code=code, label=label))
        session.commit()


def _seed_states() -> None:
    session_factory = sync_session_factory()
    with session_factory() as session:
        for fips, postal, name in US_STATES:
            existing = session.scalar(select(State).where(State.postal_code == postal))
            if existing is None:
                session.add(State(fips=fips, postal_code=postal, name=name))
        session.commit()


def _seed_admin() -> None:
    settings = get_settings()
    session_factory = sync_session_factory()
    with session_factory() as session:
        existing = session.scalar(select(User).where(User.email == settings.seed_admin_email))
        if existing is not None:
            return
        session.add(
            User(
                email=settings.seed_admin_email,
                password_hash=hash_password(settings.seed_admin_password),
                role=UserRole.admin,
                approval_status=AccountApprovalStatus.approved,
                is_active=True,
            )
        )
        session.commit()


@click.group()
def cli() -> None:
    """Oil price tracker operational CLI."""


@cli.command("seed-providers")
def seed_providers() -> None:
    _seed_providers()
    click.echo("Providers seeded.")


@cli.command("seed-fuel-grades")
def seed_fuel_grades() -> None:
    _seed_fuel_grades()
    click.echo("Fuel grades seeded.")


@cli.command("seed-states")
def seed_states() -> None:
    _seed_states()
    click.echo("States seeded.")


@cli.command("seed-admin")
def seed_admin() -> None:
    settings = get_settings()
    session_factory = sync_session_factory()
    with session_factory() as session:
        existing = session.scalar(select(User).where(User.email == settings.seed_admin_email))
        if existing is not None:
            click.echo("Admin already exists.")
            return
    _seed_admin()
    click.echo(f"Admin created: {settings.seed_admin_email}")


@cli.command("backfill")
@click.option("--provider", "provider_code", required=True)
def backfill(provider_code: str) -> None:
    result = run_ingestion_for_provider_code(provider_code, trigger_source="cli")
    click.echo(str(result))


@cli.group("replay-payload")
def replay_payload() -> None:
    """List or re-parse stored raw payloads (parser forensics)."""


@replay_payload.command("list")
@click.option("--provider", default=None)
@click.option("--run-status", "run_status", default=None)
@click.option("--limit", default=40)
def replay_payload_list(provider: str | None, run_status: str | None, limit: int) -> None:
    session_factory = sync_session_factory()
    with session_factory() as session:
        rows = list_raw_payloads(
            session, provider_code=provider, limit=limit, run_status=run_status
        )
    click.echo(json.dumps(rows, indent=2))


@replay_payload.command("parse")
@click.option("--payload-id", "payload_id", type=int, required=True)
@click.option(
    "--dry-run/--write",
    "dry_run",
    default=True,
    help="Dry-run (default) only reports; write mode is blocked for safety.",
)
def replay_payload_parse(payload_id: int, dry_run: bool) -> None:
    from app.observability.metrics import REPLAY_PAYLOAD_RUNS

    session_factory = sync_session_factory()
    with session_factory() as session:
        try:
            report = replay_payload_report(
                session,
                payload_id,
                dry_run=dry_run,
                apply_writes=not dry_run,
            )
        except ValueError as exc:
            REPLAY_PAYLOAD_RUNS.labels(outcome="error").inc()
            raise click.ClickException(str(exc)) from exc
    REPLAY_PAYLOAD_RUNS.labels(outcome="ok").inc()
    click.echo(json.dumps(report, indent=2, default=str))


@cli.command("demo-prices")
def demo_prices() -> None:
    seed_demo_prices_if_empty()
    click.echo("Demo prices ensured if database was empty.")


@cli.command("bootstrap")
def bootstrap() -> None:
    _seed_providers()
    _seed_fuel_grades()
    _seed_states()
    _seed_admin()
    seed_demo_prices_if_empty()
    click.echo("Bootstrap complete.")


if __name__ == "__main__":
    cli()
