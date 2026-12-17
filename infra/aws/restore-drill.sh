#!/bin/bash
# Restore drill on the AWS server (K-16, M7, ADR-0017): prove a backup can really be brought back.
#
#   sudo /opt/qbank/app/infra/aws/restore-drill.sh
#
# 1. Restores the latest snapshot from Cloudflare R2 into a NEW folder (restic reads every file back).
# 2. Restores the database dump into a NEW database beside the live one (the live one is never touched).
# 3. Compares the copy with the live database (every table's rows, row-level-security flags, policies) and the
#    restored files with the live S3 bucket (names and sizes).
# 4. Deletes the copies, and prints how long each part took against the recovery target (ADR-0017).
#
# Run it right after a backup so the copy and the live data match; differences are listed (with
# --allow-drift they are reported but do not fail the drill). For tests, `--from-dump FILE --from-files DIR`
# use a dump and a folder instead of R2; QBANK_SETTINGS, QBANK_ENV, QBANK_WORK, AWS_CLI and R2_SETTINGS_CMD
# can be replaced as for backup-offsite.sh.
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
target_seconds="${RESTORE_TARGET_SECONDS:-14400}"   # ADR-0017: back within 4 hours from backup files
# shellcheck source=/dev/null
. "$settings"

from_dump=""; from_files=""; allow_drift=0
while [ $# -gt 0 ]; do
  case "$1" in
    --from-dump) from_dump="${2:?}"; shift 2 ;;
    --from-files) from_files="${2:?}"; shift 2 ;;
    --allow-drift) allow_drift=1; shift ;;
    *) echo "usage: restore-drill.sh [--allow-drift]" >&2; exit 2 ;;
  esac
done

env_value() { grep -E "^$1=" "$envfile" | head -n1 | cut -d= -f2- | sed -e "s/^'//" -e "s/'\$//"; }
export PGHOST="${PGHOST_OVERRIDE:-$DB_HOST}" PGSSLMODE="${PGSSLMODE:-require}" PG_DOCKER_IMAGE="${PG_DOCKER_IMAGE-postgres:17}"
export PGUSER PGPASSWORD PGDATABASE
PGUSER="$(env_value POSTGRES_USER)"; PGPASSWORD="$(env_value POSTGRES_PASSWORD)"; PGDATABASE="$(env_value POSTGRES_DB)"
live="$PGDATABASE"
aws_here() { env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY "$aws_cli" --region "$REGION" "$@"; }

mkdir -p "$work" && chmod 700 "$work"
stamp="$(date -u +%Y%m%d%H%M%S)"
copy="drill_$stamp"
folder="$work/drill-$stamp"
cleanup_done=0
cleanup() {
  [ "$cleanup_done" = 1 ] && return 0
  cleanup_done=1
  PGDATABASE=postgres pg_tool psql -X -At -c "DROP DATABASE IF EXISTS \"$copy\"" > /dev/null 2>&1 || true
  rm -rf "$folder" "${envcopy:-}"
}
trap cleanup EXIT
envcopy=""

say() { printf '%s\n' "$*"; }
t0=$SECONDS

# The admin role must see every row, or the comparison below would compare empty with empty.
can="$(echo "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user" | pg_tool psql -X -At)"
[ "$can" = t ] || { say "FAIL: the database role cannot bypass row-level security, so a restore cannot be compared honestly." >&2; exit 1; }

# --- 1. Bring the backup back ---
mkdir -p "$folder"
if [ -n "$from_dump" ]; then
  mkdir -p "$folder/stage" "$folder/assets"
  cp "$from_dump" "$folder/stage/qbank.dump"; cp "$from_dump.sha256" "$folder/stage/qbank.dump.sha256"
  cp -a "${from_files:?--from-dump needs --from-files}/." "$folder/assets/"
else
  # restore-offsite.sh reads its settings from a file: a private one in memory-backed /run, removed on exit.
  mkdir -p /run/qbank && chmod 700 /run/qbank
  envcopy="$(mktemp /run/qbank/drill.XXXXXX)"
  "$r2_settings" > "$envcopy"
  OFFSITE_ENV="$envcopy" "$scripts/restore-offsite.sh" latest "$folder" > "$work/drill-restore.log" 2>&1 \
    || { cat "$work/drill-restore.log" >&2; exit 1; }
fi
t1=$SECONDS
say "1. backup brought back from R2: $((t1 - t0)) s (every file read back and checked)"

# --- 2. The database copy, beside the live one ---
"$scripts/restore-db.sh" "$folder/stage/qbank.dump" "$copy" > /dev/null
t2=$SECONDS
say "2. database restored into a new database ($copy): $((t2 - t1)) s"

# --- 3. Compare ---
table_counts() {   # exact row count of every ordinary table in schema public
  local sql
  sql="$(PGDATABASE="$1" pg_tool psql -X -At -c "
    SELECT string_agg(format('SELECT %L AS t, count(*) AS n FROM %s', c.relname, c.oid::regclass),
                      ' UNION ALL ' ORDER BY c.relname)
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relkind = 'r'")"
  printf '%s ORDER BY 1\n' "$sql" | PGDATABASE="$1" pg_tool psql -X -At -F ' '
}
protections() {    # row-level security flags and every policy
  PGDATABASE="$1" pg_tool psql -X -At -F ' ' -c "
    SELECT 'table', c.relname, c.relrowsecurity::text, c.relforcerowsecurity::text
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relkind = 'r'
    UNION ALL
    SELECT 'policy', tablename || '/' || policyname, cmd, coalesce(qual, '') || '|' || coalesce(with_check, '')
    FROM pg_policies WHERE schemaname = 'public'
    ORDER BY 1, 2"
}
problems=0
live_counts="$(table_counts "$live")"; copy_counts="$(table_counts "$copy")"
tables="$(printf '%s\n' "$copy_counts" | grep -c . || true)"
[ "$tables" -gt 0 ] || { say "FAIL: the restored database has no tables." >&2; exit 1; }
if [ "$live_counts" = "$copy_counts" ]; then
  say "3a. rows: all $tables tables have exactly the live row counts"
else
  say "3a. rows differ from the live database (changes made since the backup are expected; anything else is not):"
  diff <(printf '%s\n' "$live_counts") <(printf '%s\n' "$copy_counts") | sed 's/^/      /' || true
  [ "$allow_drift" = 1 ] || problems=1
fi
live_prot="$(protections "$live")"; copy_prot="$(protections "$copy")"
# A check that found nothing proves nothing: every tenant table has forced row-level security and policies.
if ! printf '%s\n' "$live_prot" | grep -q '^policy ' || ! printf '%s\n' "$live_prot" | grep -q ' true$'; then
  say "FAIL: the live database reports no row-level security policies, so the comparison would prove nothing." >&2
  exit 1
fi
if [ "$live_prot" = "$copy_prot" ]; then
  say "3b. row-level security: $(printf '%s\n' "$copy_prot" | grep -c '^policy ') policies and every flag identical to the live database"
else
  say "3b. FAIL: row-level security flags or policies differ from the live database:" >&2
  diff <(printf '%s\n' "$live_prot") <(printf '%s\n' "$copy_prot") | sed 's/^/      /' >&2 || true
  problems=1   # never excused by drift: a restore that loses a protection is the worst outcome
fi
files_now="$(aws_here s3 ls "s3://$BUCKET" --recursive | awk '{print $4, $3}' | sort)"
files_back="$(cd "$folder/assets" && find . -type f -printf '%P %s\n' | sort)"
if [ "$files_now" = "$files_back" ]; then
  say "3c. files: $(printf '%s\n' "$files_back" | grep -c . || true) files, names and sizes identical to the live bucket"
else
  say "3c. files differ from the live bucket (uploads since the backup are expected):"
  diff <(printf '%s\n' "$files_now") <(printf '%s\n' "$files_back") | sed 's/^/      /' || true
  [ "$allow_drift" = 1 ] || problems=1
fi
t3=$SECONDS

# --- 4. Result ---
cleanup
total=$((t3 - t0))
say "4. copies deleted. Total $total s; the recovery target is $target_seconds s (this drill is the part that scales with the data)."
if [ "$problems" = 0 ]; then say "RESULT: PASS"; else say "RESULT: FAIL (see above)" >&2; exit 3; fi
