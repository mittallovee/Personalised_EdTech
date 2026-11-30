#!/bin/bash
# Daily off-site backup from the AWS server to Cloudflare R2 (K-16, ADR-0021, ADR-0025).
#
#   sudo /opt/qbank/app/infra/aws/backup-offsite.sh --check   look, change nothing: is everything ready?
#   sudo /opt/qbank/app/infra/aws/backup-offsite.sh --init    once: create the encrypted store in the bucket
#   sudo /opt/qbank/app/infra/aws/backup-offsite.sh           the daily backup (a systemd timer runs it)
#
# One restic snapshot holds the database dump (infra/scripts/backup-db.sh, so its row-level-security
# safety check applies to RDS too) and a copy of the S3 files bucket. The layout is the same as the PC's
# (/stage/qbank.dump and /assets/...), so infra/scripts/restore-offsite.sh restores either.
# restic encrypts on this server before anything reaches R2.
#
# For tests, these can be replaced: QBANK_SETTINGS, QBANK_ENV, QBANK_WORK, AWS_CLI, R2_SETTINGS_CMD.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
scripts="$here/../scripts"
# shellcheck source=../scripts/pg-tools.sh
. "$scripts/pg-tools.sh"
# shellcheck source=../scripts/restic-tools.sh
. "$scripts/restic-tools.sh"

settings="${QBANK_SETTINGS:-/etc/qbank/settings}"
envfile="${QBANK_ENV:-/opt/qbank/app/.env}"
work="${QBANK_WORK:-/var/lib/qbank-backup}"
aws_cli="${AWS_CLI:-aws}"
r2_settings="${R2_SETTINGS_CMD:-$here/r2-settings.sh}"
# shellcheck source=/dev/null
. "$settings"

mode="${1:-run}"
case "$mode" in --check) mode=check ;; --init) mode=init ;; run) ;; *) echo "usage: backup-offsite.sh [--check|--init]" >&2; exit 2 ;; esac

# A value from the app's .env without running that file as a script.
env_value() { grep -E "^$1=" "$envfile" | head -n1 | cut -d= -f2- | sed -e "s/^'//" -e "s/'\$//"; }

mkdir -p "$work" && chmod 700 "$work"
exec 9> "$work/.lock"
flock -n 9 || { echo "Another backup is running." >&2; exit 1; }
exec > >(tee -a "$work/backup.log") 2>&1

ping_monitor() {
  [ -n "${HEALTHCHECK_URL:-}" ] || return 0
  curl -fsS -m 15 --retry 3 -o /dev/null "${HEALTHCHECK_URL%/}$1" 2> /dev/null \
    || echo "(could not reach the monitoring address)" >&2
}
stage=""; files=""
finish() {
  local code=$?
  [ -z "$stage" ] || rm -rf "$stage"   # a plain dump and plain files must not stay on disk
  [ -z "$files" ] || rm -rf "$files"
  if [ "$code" -ne 0 ] && [ "$mode" = run ]; then
    echo "$(date -u +%FT%TZ) off-site backup FAILED (exit $code)" >&2
    ping_monitor /fail
  fi
}
trap finish EXIT

# --- The database: the admin role, straight to RDS, encrypted in transit ---
export PGHOST="${PGHOST_OVERRIDE:-$DB_HOST}" PGSSLMODE="${PGSSLMODE:-require}" PG_DOCKER_IMAGE="${PG_DOCKER_IMAGE-postgres:17}"
export PGUSER PGPASSWORD PGDATABASE
PGUSER="$(env_value POSTGRES_USER)"; PGPASSWORD="$(env_value POSTGRES_PASSWORD)"; PGDATABASE="$(env_value POSTGRES_DB)"

# --- The R2 settings come from Parameter Store, after the S3 copy (which needs the server's own role) ---
load_r2() { eval "$("$r2_settings")"; export AWS_DEFAULT_REGION=auto; require_offsite_settings; }

# The server's AWS tools must not see the R2 keys (they are not AWS keys).
aws_here() { env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY "$aws_cli" --region "$REGION" "$@"; }

bucket_bytes() {
  aws_here s3 ls "s3://$BUCKET" --recursive --summarize | awk '/Total Size:/ {print $3}'
}
free_bytes() { df -B1 --output=avail "$work" | tail -n1 | tr -d ' '; }

if [ "$mode" = check ]; then
  echo "== Off-site backup check (changes nothing) =="
  can="$(echo "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user" | pg_tool psql -X -At)"
  if [ "$can" = t ]; then echo "database role: can see every row, so a complete dump is possible"
  else echo "database role: CANNOT bypass row-level security: a dump would be incomplete (backup-db.sh refuses). See docs/operations/aws-backups.md"; fi
  size="$(bucket_bytes || echo 0)"; free="$(free_bytes)"
  echo "files bucket: ${size:-0} bytes; free disk for the copy: $free bytes"
  if (load_r2) > /dev/null 2>&1; then echo "R2 settings: present in Parameter Store"; else echo "R2 settings: MISSING (docs/operations/aws-backups.md)"; fi
  exit 0
fi

load_r2
if [ "$mode" = init ]; then
  restic_tool init
  echo "Backup store created. Keep the restic password in your password manager: without it nothing can be restored."
  exit 0
fi

echo "$(date -u +%FT%TZ) off-site backup started"
ping_monitor /start
restic_tool cat config > /dev/null \
  || { echo "Cannot open the backup store: wrong address, keys or password, or run --init once." >&2; exit 1; }

find "$work" -maxdepth 1 \( -name 'stage.*' -o -name 'files.*' \) -mmin +1440 -exec rm -rf {} + 2> /dev/null || true
stage="$(mktemp -d "$work/stage.XXXXXX")"
files="$(mktemp -d "$work/files.XXXXXX")"

# Files first (S3 -> this disk), with a guard so a big bucket cannot fill the server.
size="$(bucket_bytes || echo 0)"; size="${size:-0}"
if [ "$((size * 2))" -gt "$(free_bytes)" ]; then
  echo "The files bucket ($size bytes) is more than half the free disk: stop and enlarge the disk or change the method." >&2
  exit 1
fi
aws_here s3 sync "s3://$BUCKET" "$files" --only-show-errors

"$scripts/backup-db.sh" "$stage/qbank.dump"

restic_mounts=(-v "$stage:/stage:ro" -v "$files:/assets:ro")
restic_tool backup --host qbank --tag k16 /stage /assets
listing="$(restic_tool ls latest --host qbank /stage)"
printf '%s\n' "$listing" | grep -q '/stage/qbank.dump$' \
  || { echo "The new snapshot has no database dump in it." >&2; exit 1; }
restic_tool forget --host qbank --keep-daily 14 --keep-weekly 8 --keep-monthly 6 --prune
restic_tool check --read-data-subset=2%

echo "$(date -u +%FT%TZ) off-site backup finished"
ping_monitor ""
