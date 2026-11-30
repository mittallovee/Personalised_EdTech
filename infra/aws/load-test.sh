#!/bin/bash
# Performance pass on the AWS server (K-08, M7): the same synthetic bank and k6 script as on the PC
# (docs/operations/load-tests.md), run against the real database (RDS) from the server itself.
#
#   sudo /opt/qbank/app/infra/aws/load-test.sh                       20,000 questions, 5 people, 3 minutes
#   sudo QUESTIONS=100000 /opt/qbank/app/infra/aws/load-test.sh      the full one-lakh bank (much longer)
#   sudo SKIP_SEED=1 /opt/qbank/app/infra/aws/load-test.sh           keep the bank made earlier; only run k6
#   sudo /opt/qbank/app/infra/aws/load-test.sh --drop                delete the test database (qbank_load)
#   sudo /opt/qbank/app/infra/aws/load-test.sh --dry-run             print what would run, with secrets hidden
#
# SAFETY. The server has 2 GB of memory, so while the test runs the web, proxy, worker and sandbox containers are
# STOPPED (the site is down) and started again when it ends, even if it fails. The real database `qbank` is never
# touched: everything happens in a database of its own, `qbank_load` (the seeder refuses any other name).
# For tests, QBANK_SETTINGS, QBANK_ENV, QBANK_WORK and DOCKER can be replaced.
set -euo pipefail
settings="${QBANK_SETTINGS:-/etc/qbank/settings}"
envfile="${QBANK_ENV:-/opt/qbank/app/.env}"
work="${QBANK_WORK:-/var/lib/qbank-backup}"
docker_cli="${DOCKER:-docker}"
app="${QBANK_APP:-/opt/qbank/app}"
# shellcheck source=/dev/null
. "$settings"

mode=run
case "${1:-}" in --dry-run) mode=dry ;; --drop) mode=drop ;; "") ;; *) echo "usage: load-test.sh [--dry-run|--drop]" >&2; exit 2 ;; esac

env_value() { grep -E "^$1=" "$envfile" | head -n1 | cut -d= -f2- | sed -e "s/^'//" -e "s/'\$//"; }
urlencode() { python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$1"; }

owner_user="$(env_value POSTGRES_USER)"; owner_pw="$(env_value POSTGRES_PASSWORD)"
admin_url="postgresql+psycopg://$(urlencode "$owner_user"):$(urlencode "$owner_pw")@${DB_HOST}:5432/postgres?sslmode=require"
questions="${QUESTIONS:-20000}"
duration="${DURATION:-3m}"
vus="${VUS:-5}"
load_password="${LOAD_TEST_PASSWORD:-$(openssl rand -hex 16)}"   # only for the made-up load-test members
mkdir -p "$work/load" && chmod 700 "$work" "$work/load"
report="$work/load-$(date -u +%Y%m%d-%H%M%S).txt"

# Hides every secret in what the dry run prints. Python does the replacing, so a password with any characters
# (/ # & and so on) cannot break it.
mask() {
  MASK_1="$owner_pw" MASK_2="$(urlencode "$owner_pw")" MASK_3="$load_password" \
  MASK_4="$(env_value APP_DB_PASSWORD)" MASK_5="$(env_value WORKER_DB_PASSWORD)" MASK_6="$(env_value INGEST_DB_PASSWORD)" \
    python3 -c '
import os, sys
text = sys.stdin.read()
for name in sorted(k for k in os.environ if k.startswith("MASK_")):
    if os.environ[name]:
        text = text.replace(os.environ[name], "***")
sys.stdout.write(text)'
}
run() {  # run a command, or only show it
  if [ "$mode" = dry ]; then printf '+ %s\n' "$*" | mask; else "$@"; fi
}

if [ "$mode" = drop ]; then
  run "$docker_cli" run --rm -e PGSSLMODE=require -e PGPASSWORD="$owner_pw" postgres:17 \
    psql -h "$DB_HOST" -U "$owner_user" -d postgres -c 'DROP DATABASE IF EXISTS qbank_load WITH (FORCE)'
  exit 0
fi

compose=("$docker_cli" compose --project-directory "$app" -f "$app/compose.yaml" -f "$app/compose.aws.yaml")
paused=(web proxy worker ingest-worker)
restart_app() {
  echo "--- starting the site again"
  run "${compose[@]}" start "${paused[@]}" || echo "Could not restart: run  sudo docker compose ... start ${paused[*]}" >&2
  run "$docker_cli" rm -f qbank-load-api > /dev/null 2>&1 || true
}
trap restart_app EXIT

echo "Memory now:"; free -m | sed -n 1,2p
echo "--- stopping the site for the test (it is back when this ends): ${paused[*]}"
run "${compose[@]}" stop "${paused[@]}"

echo "--- the test API and the synthetic bank (${questions} questions; the first run takes a while)"
run "$docker_cli" rm -f qbank-load-api > /dev/null 2>&1 || true
run "$docker_cli" run -d --name qbank-load-api --network host \
  -e LOAD_TEST_PASSWORD="$load_password" \
  -e QBANK_TEST_ADMIN_URL="$admin_url" \
  -e QBANK_TEST_APP_PASSWORD="$(env_value APP_DB_PASSWORD)" \
  -e QBANK_TEST_WORKER_PASSWORD="$(env_value WORKER_DB_PASSWORD)" \
  -e QBANK_TEST_INGEST_PASSWORD="$(env_value INGEST_DB_PASSWORD)" \
  -e QUESTIONS="$questions" -e SKIP_SEED="${SKIP_SEED:-}" \
  -v "$app:/src:ro" -v "$work/load:/load" \
  python:3.14-slim bash /src/infra/load/serve-load-api.sh

if [ "$mode" = dry ]; then echo "(dry run: nothing was started)"; exit 0; fi

echo "--- waiting for the API (logs: sudo docker logs -f qbank-load-api)"
deadline=$((SECONDS + ${SEED_TIMEOUT_SECONDS:-7200}))
until "$docker_cli" logs qbank-load-api 2>&1 | grep -q -- '--- serving on :8090'; do
  if [ "$("$docker_cli" inspect -f '{{.State.Running}}' qbank-load-api)" != true ]; then
    "$docker_cli" logs --tail 30 qbank-load-api >&2; echo "The test API stopped." >&2; exit 1
  fi
  [ "$SECONDS" -lt "$deadline" ] || { echo "Timed out waiting for the seed." >&2; exit 1; }
  sleep 15
done

echo "--- k6: $vus people, $duration"
"$docker_cli" run --rm --network host -v "$app/infra/load:/scripts:ro" -v "$work/load:/load:ro" \
  -e LOAD_TEST_PASSWORD="$load_password" -e BASE_URL=http://127.0.0.1:8090 -e VUS="$vus" -e DURATION="$duration" \
  grafana/k6:1.0.0 run /scripts/bank.js 2>&1 | tee "$report" | tail -n 60
status=${PIPESTATUS[0]}
{ echo; echo "Server: $(uname -m), $(nproc) CPUs, $(free -m | awk 'NR==2 {print $2}') MB; database class ${DB_CLASS:-see rds.tf}; questions: $questions"; } >> "$report"
echo "Report saved: $report"
exit "$status"
