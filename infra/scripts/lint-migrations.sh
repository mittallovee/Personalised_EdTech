#!/usr/bin/env bash
# K-07: reject an unsafe database migration in CI.
#
#   infra/scripts/lint-migrations.sh            from the repository root
#
# Prints the SQL of every migration after the baseline (services/api/migrations/.squawk-baseline: the last
# migration that was written before this check existed) with `alembic upgrade BASELINE:head --sql`, and gives
# it to squawk (rules in services/api/.squawk.toml). A migration that is safe for a reason squawk cannot see
# is allowed with a comment on the line before it:  -- squawk-ignore <rule> -- <the reason>  (a comma after the rule
# name breaks it). Needs `squawk` on
# PATH (npm install -g squawk-cli) and the API's Python environment (uv).
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$root/services/api"
command -v squawk > /dev/null || { echo "squawk is not installed (npm install -g squawk-cli)." >&2; exit 2; }
baseline="${SQUAWK_BASELINE:-$(tr -d '[:space:]' < migrations/.squawk-baseline)}"   # the override is for tests
sql="$(MIGRATION_DATABASE_URL=postgresql://offline/none uv run --quiet alembic upgrade "$baseline:head" --sql 2> /dev/null)" \
  || { echo "Could not print the migrations after $baseline (a migration that needs a live database cannot be linted)." >&2; exit 1; }
# A here-string, not a pipe: with `set -o pipefail`, `grep -q` quitting at the first match makes the printing
# side die of SIGPIPE on a big output (more than a pipe holds), and "nothing to check" would be said wrongly.
if ! grep -qiE '^(CREATE|ALTER|DROP|INSERT|UPDATE|DELETE|GRANT|REVOKE|COMMENT)' <<< "$sql"; then
  echo "No migration after $baseline: nothing to check."
  exit 0
fi
printf '%s\n' "$sql" > "${TMPDIR:-/tmp}/qbank-migrations.sql"
squawk --config .squawk.toml "${TMPDIR:-/tmp}/qbank-migrations.sql"
echo "Migrations after $baseline passed the safety linter."
