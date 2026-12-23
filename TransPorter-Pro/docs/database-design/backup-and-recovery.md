# TransPorter Pro — PostgreSQL Backup, Recovery & Role Hardening Runbook

## 1. Recovery Objectives (RPO / RTO)

| Recovery Tier | Mechanism | RPO (Max Data Loss) | RTO (Max Restore Time) |
| --- | --- | --- | --- |
| Standard (standalone) | Daily encrypted `pg_dump --format=custom` | **24 hours** | **≤ 60 minutes** |
| High-availability (recommended prod) | Daily base backup + continuous WAL archiving (PITR) | **≤ 15 minutes** | **≤ 60 minutes** |

## 2. Backup Schedule & Retention

| Frequency | Type | Retention | Storage |
| --- | --- | --- | --- |
| Daily at `02:00 UTC` | Full logical archive (`backup_postgres.sh`) | 30 days local + 90 days off-site | Encrypted object storage (`s3://` or `gs://`) |
| Weekly (Sunday) | Long-term snapshot copy | 1 year | Off-site archival tier (versioning + object lock) |
| Continuous (recommended) | WAL segment archiving | 14 days | Managed PostgreSQL PITR or dedicated WAL bucket |

Example cron entry (run under a dedicated non-root backup user with credentials in `~/.pgpass` chmod `0600` or injected via secrets manager):

```cron
0 2 * * * BACKUP_DIR=/var/backups/transporter BACKUP_RETENTION_DAYS=30 BACKUP_REMOTE_URI=s3://your-prod-backups/transporter-pro /opt/transporter/infrastructure/database/backup_postgres.sh >> /var/log/transporter-backup.log 2>&1
```

## 3. Encryption & Integrity Verification

- Archives are created with `umask 077` so only the backup operator account can read them.
- Setting `BACKUP_ENCRYPTION_PASSPHRASE` (from a secrets manager, never hardcoded) encrypts each dump using **GPG AES-256** and deletes the unencrypted temporary `.dump`.
- Every backup runs `pg_restore --list` immediately after dump to confirm the archive catalog is readable and uncorrupted.
- A `.sha256` checksum file is generated beside every archive and verified prior to any restore.
- Do **not** pass database passwords on the command line; use `PGPASSWORD` via environment injection or `~/.pgpass` (`0600`).

## 4. Off-Site Storage

- Set `BACKUP_REMOTE_URI` to an `s3://...` or `gs://...` bucket in a **different cloud region** (and ideally a separate account/project with write-once retention policy) from the primary database host.
- Enable bucket server-side encryption (KMS/CMEK) and disable public access.

## 5. Restore Procedure & Monthly Drill

Always rehearse restores into an **isolated staging/recovery database** at least once per month.

1. Download the archive and its matching `.sha256` file from off-site storage.
2. Export `TARGET_DATABASE_URL` pointing to the clean recovery database (never reuse a live production URL unless executing an approved incident recovery).
3. Run the restore script:

```bash
export TARGET_DATABASE_URL="postgresql://transporter_migrator@recovery-host:5432/transporter_pro_restore"
export BACKUP_ENCRYPTION_PASSPHRASE="<from-secret-manager>"
./infrastructure/database/restore_postgres.sh /path/to/transporter_pro_YYYYMMDDTHHMMSSZ.dump.gpg
```

For an approved **production** restore, `APP_ENV=production` additionally requires setting `CONFIRM_PRODUCTION_RESTORE="RESTORE PRODUCTION DATABASE"`.

4. Post-restore verification checklist:
   - Run `alembic current` and confirm revision matches the expected head (`0002_production_hardening`).
   - Run `SELECT count(*) FROM branches; SELECT count(*) FROM users; SELECT count(*) FROM shipments; SELECT count(*) FROM invoices;` and compare against pre-incident audit counts.
   - Verify application readiness endpoint: `GET /api/v1/health/db` returns HTTP `200` with `"database": "reachable"`.
   - Record measured restore duration and confirm it stayed within the **60-minute RTO**.

## 6. Least-Privilege PostgreSQL Roles

Provision dedicated roles with `infrastructure/database/init_roles.sql`:

| Role | Purpose | Privileges |
| --- | --- | --- |
| `transporter_migrator` | CI/CD Alembic migrations only | DDL (`CREATE`, `ALTER`, `DROP`) on `public` schema |
| `transporter_app` | FastAPI runtime connections | DML only (`SELECT`, `INSERT`, `UPDATE`, `DELETE`); no DDL, no superuser, no `BYPASSRLS`; UTC + `30s` statement timeout |
| `transporter_readonly` | Analytics / reporting / read replicas | `SELECT` only; `default_transaction_read_only = on` |

```bash
psql -v ON_ERROR_STOP=1 \
     -v db_name='transporter_pro' \
     -v migrator_password="$MIGRATOR_DB_PASSWORD" \
     -v app_password="$APP_DB_PASSWORD" \
     -v readonly_password="$READONLY_DB_PASSWORD" \
     -f infrastructure/database/init_roles.sql
```
