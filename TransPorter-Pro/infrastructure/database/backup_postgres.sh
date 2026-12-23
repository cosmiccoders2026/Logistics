#!/usr/bin/env bash
# TransPorter Pro — Production PostgreSQL Backup Script
#
# Creates a custom-format compressed pg_dump archive, verifies archive integrity
# with pg_restore --list, optionally encrypts with GPG (AES-256), writes a
# SHA-256 checksum, optionally uploads off-site, and prunes expired local backups.
#
# Required env vars:
#   DATABASE_URL  OR  PGHOST, PGPORT, PGDATABASE, PGUSER (use PGPASSWORD or ~/.pgpass — never CLI flags)
#
# Optional env vars:
#   BACKUP_DIR                    (default: ./backups/postgres)
#   BACKUP_RETENTION_DAYS         (default: 30)
#   BACKUP_ENCRYPTION_PASSPHRASE  (if set, encrypts archive with AES-256 via gpg)
#   BACKUP_REMOTE_URI             (optional off-site destination, e.g. s3://bucket/prefix or gs://bucket/prefix)

set -euo pipefail
umask 077

BACKUP_DIR="${BACKUP_DIR:-./backups/postgres}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$BACKUP_DIR"

if ! command -v pg_dump >/dev/null 2>&1; then
  echo "ERROR: pg_dump is not installed or not in PATH." >&2
  exit 1
fi
if ! command -v pg_restore >/dev/null 2>&1; then
  echo "ERROR: pg_restore is not installed or not in PATH." >&2
  exit 1
fi

DUMP_ARGS=(--format=custom --compress=6 --no-owner --no-acl --verbose)
if [[ -n "${DATABASE_URL:-}" ]]; then
  # Normalize SQLAlchemy-style URLs (postgresql+psycopg:// -> postgresql://)
  NORMALIZED_URL="${DATABASE_URL/postgresql+psycopg:\/\//postgresql:\/\/}"
  NORMALIZED_URL="${NORMALIZED_URL/postgresql+psycopg2:\/\//postgresql:\/\/}"
  DUMP_ARGS+=(--dbname="$NORMALIZED_URL")
elif [[ -n "${PGDATABASE:-}" && -n "${PGUSER:-}" ]]; then
  :
else
  echo "ERROR: Set DATABASE_URL or PGDATABASE + PGUSER before running backup." >&2
  exit 1
fi

ARCHIVE_FILE="${BACKUP_DIR}/transporter_pro_${TIMESTAMP}.dump"
FINAL_FILE="$ARCHIVE_FILE"

cleanup_partial() {
  local exit_code=$?
  if [[ $exit_code -ne 0 && -f "$ARCHIVE_FILE" ]]; then
    rm -f "$ARCHIVE_FILE"
  fi
}
trap cleanup_partial EXIT

echo "[$(date -u +%FT%TZ)] Starting PostgreSQL backup..."
pg_dump "${DUMP_ARGS[@]}" --file="$ARCHIVE_FILE"

echo "[$(date -u +%FT%TZ)] Verifying archive structure with pg_restore --list..."
pg_restore --list "$ARCHIVE_FILE" >/dev/null

if [[ -n "${BACKUP_ENCRYPTION_PASSPHRASE:-}" ]]; then
  if ! command -v gpg >/dev/null 2>&1; then
    echo "ERROR: BACKUP_ENCRYPTION_PASSPHRASE is set but gpg is not installed." >&2
    exit 1
  fi
  echo "[$(date -u +%FT%TZ)] Encrypting archive with AES-256 (GPG)..."
  ENCRYPTED_FILE="${ARCHIVE_FILE}.gpg"
  printf '%s' "$BACKUP_ENCRYPTION_PASSPHRASE" | gpg \
    --batch --yes --passphrase-fd 0 \
    --symmetric --cipher-algo AES256 \
    --output "$ENCRYPTED_FILE" "$ARCHIVE_FILE"
  rm -f "$ARCHIVE_FILE"
  FINAL_FILE="$ENCRYPTED_FILE"
fi

CHECKSUM_FILE="${FINAL_FILE}.sha256"
if command -v sha256sum >/dev/null 2>&1; then
  sha256sum "$FINAL_FILE" > "$CHECKSUM_FILE"
else
  shasum -a 256 "$FINAL_FILE" > "$CHECKSUM_FILE"
fi

if [[ -n "${BACKUP_REMOTE_URI:-}" ]]; then
  echo "[$(date -u +%FT%TZ)] Uploading encrypted/verified backup off-site..."
  case "$BACKUP_REMOTE_URI" in
    s3://*)
      command -v aws >/dev/null 2>&1 || { echo "ERROR: aws CLI required for s3:// URI." >&2; exit 1; }
      aws s3 cp "$FINAL_FILE" "${BACKUP_REMOTE_URI%/}/$(basename "$FINAL_FILE")"
      aws s3 cp "$CHECKSUM_FILE" "${BACKUP_REMOTE_URI%/}/$(basename "$CHECKSUM_FILE")"
      ;;
    gs://*)
      command -v gsutil >/dev/null 2>&1 || { echo "ERROR: gsutil required for gs:// URI." >&2; exit 1; }
      gsutil cp "$FINAL_FILE" "$CHECKSUM_FILE" "${BACKUP_REMOTE_URI%/}/"
      ;;
    *)
      echo "ERROR: Unsupported BACKUP_REMOTE_URI scheme (use s3:// or gs://)." >&2
      exit 1
      ;;
  esac
fi

if [[ "$BACKUP_RETENTION_DAYS" =~ ^[0-9]+$ ]]; then
  echo "[$(date -u +%FT%TZ)] Pruning local backups older than ${BACKUP_RETENTION_DAYS} days..."
  find "$BACKUP_DIR" -type f \( -name 'transporter_pro_*.dump' -o -name 'transporter_pro_*.dump.gpg' -o -name 'transporter_pro_*.sha256' \) -mtime +"$BACKUP_RETENTION_DAYS" -delete
fi

echo "[$(date -u +%FT%TZ)] Backup completed successfully: $(basename "$FINAL_FILE")"
