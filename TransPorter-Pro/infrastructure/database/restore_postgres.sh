#!/usr/bin/env bash
# TransPorter Pro — Production PostgreSQL Restore Script
#
# Usage:
#   ./restore_postgres.sh <path-to-backup.dump-or-.dump.gpg>
#
# Required env vars:
#   TARGET_DATABASE_URL  OR  PGHOST, PGPORT, PGDATABASE, PGUSER (use PGPASSWORD or ~/.pgpass)
#
# Optional env vars:
#   APP_ENV                       (if "production", requires CONFIRM_PRODUCTION_RESTORE)
#   CONFIRM_PRODUCTION_RESTORE    (must equal "RESTORE PRODUCTION DATABASE" in production)
#   BACKUP_ENCRYPTION_PASSPHRASE  (required when restoring a .gpg archive)

set -euo pipefail
umask 077

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <path-to-backup.dump-or-.dump.gpg>" >&2
  exit 1
fi

BACKUP_FILE="$1"
if [[ ! -f "$BACKUP_FILE" ]]; then
  echo "ERROR: Backup file not found: $BACKUP_FILE" >&2
  exit 1
fi

if [[ "${APP_ENV:-}" == "production" ]]; then
  if [[ "${CONFIRM_PRODUCTION_RESTORE:-}" != "RESTORE PRODUCTION DATABASE" ]]; then
    echo "ERROR: Refusing to restore into production without CONFIRM_PRODUCTION_RESTORE='RESTORE PRODUCTION DATABASE'." >&2
    exit 1
  fi
fi

if ! command -v pg_restore >/dev/null 2>&1; then
  echo "ERROR: pg_restore is not installed or not in PATH." >&2
  exit 1
fi

CHECKSUM_FILE="${BACKUP_FILE}.sha256"
if [[ -f "$CHECKSUM_FILE" ]]; then
  echo "[$(date -u +%FT%TZ)] Verifying SHA-256 checksum..."
  if command -v sha256sum >/dev/null 2>&1; then
    (cd "$(dirname "$BACKUP_FILE")" && sha256sum -c "$(basename "$CHECKSUM_FILE")")
  else
    (cd "$(dirname "$BACKUP_FILE")" && shasum -a 256 -c "$(basename "$CHECKSUM_FILE")")
  fi
else
  echo "WARNING: No .sha256 file found next to archive; proceeding without checksum verification." >&2
fi

TEMP_DUMP=""
cleanup() {
  if [[ -n "$TEMP_DUMP" && -f "$TEMP_DUMP" ]]; then
    rm -f "$TEMP_DUMP"
  fi
}
trap cleanup EXIT

RESTORE_SOURCE="$BACKUP_FILE"
if [[ "$BACKUP_FILE" == *.gpg ]]; then
  if [[ -z "${BACKUP_ENCRYPTION_PASSPHRASE:-}" ]]; then
    echo "ERROR: BACKUP_ENCRYPTION_PASSPHRASE is required to decrypt a .gpg backup." >&2
    exit 1
  fi
  if ! command -v gpg >/dev/null 2>&1; then
    echo "ERROR: gpg is not installed or not in PATH." >&2
    exit 1
  fi
  TEMP_DUMP="$(mktemp)"
  echo "[$(date -u +%FT%TZ)] Decrypting backup archive..."
  printf '%s' "$BACKUP_ENCRYPTION_PASSPHRASE" | gpg \
    --batch --yes --passphrase-fd 0 \
    --decrypt --output "$TEMP_DUMP" "$BACKUP_FILE"
  RESTORE_SOURCE="$TEMP_DUMP"
fi

echo "[$(date -u +%FT%TZ)] Checking archive catalog..."
pg_restore --list "$RESTORE_SOURCE" >/dev/null

RESTORE_ARGS=(--clean --if-exists --no-owner --no-acl --single-transaction --exit-on-error)
if [[ -n "${TARGET_DATABASE_URL:-}" ]]; then
  NORMALIZED_URL="${TARGET_DATABASE_URL/postgresql+psycopg:\/\//postgresql:\/\/}"
  NORMALIZED_URL="${NORMALIZED_URL/postgresql+psycopg2:\/\//postgresql:\/\/}"
  RESTORE_ARGS+=(--dbname="$NORMALIZED_URL")
elif [[ -n "${PGDATABASE:-}" && -n "${PGUSER:-}" ]]; then
  :
else
  echo "ERROR: Set TARGET_DATABASE_URL or PGDATABASE + PGUSER before restoring." >&2
  exit 1
fi

echo "[$(date -u +%FT%TZ)] Restoring database inside a single transaction..."
pg_restore "${RESTORE_ARGS[@]}" "$RESTORE_SOURCE"

echo "[$(date -u +%FT%TZ)] Restore completed successfully."
