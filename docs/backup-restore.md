# Backup and restore

## Logical backup (recommended baseline)

Requires `pg_dump` / `pg_restore` client tools.

```bash
export POSTGRES_HOST=localhost POSTGRES_USER=opt POSTGRES_DB=oil_tracker POSTGRES_PASSWORD=opt
chmod +x ops/scripts/backup.sh ops/scripts/restore.sh
./ops/scripts/backup.sh ./backups/oil-tracker.dump
```

Restore (**destructive** to existing objects in target DB):

```bash
./ops/scripts/restore.sh ./backups/oil-tracker.dump
```

## Validation

After restore:

1. `SELECT count(*) FROM alembic_version;`
2. `SELECT max(triggered_at) FROM alert_events;`
3. Spot-check `/api/v1/health/ready` (with `READINESS_CHECK_MIGRATIONS=true`).

## Point-in-time recovery (PITR)

PITR requires WAL archiving and base backups managed by your Postgres operator (e.g. RDS, Cloud SQL, self-managed `archive_command`). This repo does not configure WAL shipping; document your cloud’s procedure in your org runbook.

## Docker volumes

Compose volume `pgdata` holds cluster data. Backing up the volume directory is **not** a substitute for `pg_dump` unless you use filesystem snapshots consistent with Postgres (e.g. ZFS snapshot + `pg_start_backup` flow).

## Retention (raw payloads / health / audit)

Large tables: `raw_source_payloads`, `source_health_checks`, `audit_log`, `alert_events`. Thresholds for archival/partitioning are documented in `docs/data-retention.md` (summary: monitor growth; partition or prune cold partitions when monthly row counts exceed ~10M per table).
