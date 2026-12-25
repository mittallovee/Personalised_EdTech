#!/bin/bash
# Deploys (or updates) the app on this server. Run as root through Session Manager:
#     sudo /opt/qbank/deploy.sh
# Safe to run again: it fetches the latest code, makes any missing secret once, rewrites .env and
# restarts only what changed. Secrets live in Parameter Store (/qbank/*) and Secrets Manager, never in
# the repository or the Terraform state.
# New database migrations are first rehearsed on a copy of the live database (K-19, ADR-0026);
# `deploy.sh --skip-rehearsal` skips that, for an emergency only.
set -euo pipefail
# The same lock covers manual and timer starts, including the Git reset.
exec 9>/run/qbank-deploy.lock
flock -n 9 || { echo "Another deploy is running." >&2; exit 1; }
rehearsal_args=()
skip_rehearsal=0
if [ "${1:-}" = "--skip-rehearsal" ]; then skip_rehearsal=1; fi
# shellcheck disable=SC1091
. /etc/qbank/settings
export AWS_DEFAULT_REGION="$REGION"
APP=/opt/qbank/app

param() { aws ssm get-parameter --with-decryption --name "/qbank/$1" --query Parameter.Value --output text 2>/dev/null || true; }

# Only an existing checkout can update unattended. Use the full branch
# reference so a tag called main cannot select the release.
if [ "${1:-}" = "--nightly" ]; then
  [ "$REPO_BRANCH" = main ] && [ -d "$APP/.git" ] || exit 1
  [ "$(git -C "$APP" remote get-url origin)" = "$REPO_URL" ] || exit 1
  REPO_BRANCH=refs/heads/main
  rehearsal_args=(--no-deps) # Do not recreate the running database gate during preflight.

  # A persistent timer can fire at morning boot. Accept at most ten minutes
  # after today's configured UTC start, including up to five minutes of jitter.
  when="$(param auto_update_utc)"
  [[ "$when" =~ ^22:[0-4][0-9]$ ]] || exit 1
  start="$(date -u -d "$when" +%s)"
  now="$(date -u +%s)"
  if (( now < start || now >= start + 600 )); then
    logger -t qbank-update "Skipped outside the nightly window"
    exit 0
  fi
fi

need() {
  local value
  value="$(param "$1")"
  if [ -z "$value" ]; then
    echo "Missing Parameter Store value /qbank/$1. $2" >&2
    exit 1
  fi
  printf '%s' "$value"
}

# A secret made once, here, and kept: random bytes the app uses itself (never reused, never shown).
made() {
  local name="$1" generate="$2" value
  value="$(param "$name")"
  if [ -z "$value" ]; then
    value="$(eval "$generate")"
    aws ssm put-parameter --type SecureString --name "/qbank/$name" --value "$value" >/dev/null
  fi
  printf '%s' "$value"
}

# Only a private repository needs a token; a public one is fetched without it.
token="$(param github_token)"
ingest_id="$(need ingest_access_key_id 'Run infra/aws/create-ingest-key.sh in CloudShell (README step 6).')"
ingest_secret="$(need ingest_secret_access_key 'Run infra/aws/create-ingest-key.sh in CloudShell (README step 6).')"

# --- Code: a token, if there is one, is passed on the command line only (never stored in the repo's config) ---
git_auth=()
if [ -n "$token" ]; then
  git_auth=(-c "http.extraheader=Authorization: Basic $(printf 'x-access-token:%s' "$token" | base64 -w0)")
fi
if [ -d "$APP/.git" ]; then
  git -C "$APP" "${git_auth[@]}" fetch --depth 1 origin "$REPO_BRANCH"
  git -C "$APP" reset --hard FETCH_HEAD
else
  git "${git_auth[@]}" clone --depth 1 --branch "$REPO_BRANCH" "$REPO_URL" "$APP"
fi

# --- Secrets ---
secret="$(aws secretsmanager get-secret-value --secret-id "$DB_SECRET_ARN" --query SecretString --output text)"
db_user="$(printf '%s' "$secret" | jq -r .username)"
db_password="$(printf '%s' "$secret" | jq -r .password)"
sentry_dsn="$(param sentry_dsn)"   # optional: error tracking is off without it
app_pw="$(made app_db_password 'openssl rand -hex 24')"
worker_pw="$(made worker_db_password 'openssl rand -hex 24')"
ingest_pw="$(made ingest_db_password 'openssl rand -hex 24')"
master_key="$(made ai_keys_master_key 'openssl rand -base64 32')"

umask 077
cat > "$APP/.env" <<ENV
# Written by deploy.sh on every deploy. Do not edit: change settings in infra/aws and run deploy again.
APP_ENV=production
POSTGRES_USER=$db_user
POSTGRES_PASSWORD='$db_password'
POSTGRES_DB=qbank
APP_DB_PASSWORD=$app_pw
WORKER_DB_PASSWORD=$worker_pw
INGEST_DB_PASSWORD=$ingest_pw
AI_KEYS_MASTER_KEY=$master_key
SENTRY_DSN=$sentry_dsn
SESSION_COOKIE_SECURE=true
ALLOWED_ORIGINS=["https://$DOMAIN"]
CLIENT_IP_HEADER=X-Real-IP
FEATURE_FLAGS=${FEATURE_FLAGS:-}
DOMAIN=$DOMAIN
DB_HOST=$DB_HOST
STORAGE_BACKEND=s3
STORAGE_S3_BUCKET=$BUCKET
STORAGE_S3_REGION=$REGION
AWS_REGION=$REGION
LOG_GROUP=$LOG_GROUP
INGEST_AWS_ACCESS_KEY_ID=$ingest_id
INGEST_AWS_SECRET_ACCESS_KEY=$ingest_secret
ENV

cd "$APP"
# The daily off-site backup (R2): the timer is enabled only once its settings are in Parameter Store, so it
# never fails every day before the owner has set it up (docs/operations/aws-backups.md).
install -m 644 "$APP/infra/aws/qbank-backup.service" /etc/systemd/system/qbank-backup.service
install -m 644 "$APP/infra/aws/qbank-backup.timer" /etc/systemd/system/qbank-backup.timer
systemctl daemon-reload
if [ -n "$(param r2_repository)" ]; then
  systemctl enable --now qbank-backup.timer
else
  echo "Off-site backup not set up yet (no /qbank/r2_repository): see docs/operations/aws-backups.md."
fi

compose=(docker compose -f compose.yaml -f compose.aws.yaml)
"${compose[@]}" build

# --- Migration rehearsal (K-19, ADR-0026), before anything live changes ---
# Only when this code brings new migrations: the app is paused while PostgreSQL copies the live database
# (it copies only with nobody connected: seconds for a small database), the new migrations run on the
# copy, and the copy is checked and dropped. If it fails, the old version is started again and the live
# database is unchanged. docs/operations/migration-rehearsal.md says what to do then.
if [ "$skip_rehearsal" = 1 ]; then
  echo "Migration rehearsal SKIPPED (--skip-rehearsal)."
else
  waiting=0
  "${compose[@]}" run --rm -T "${rehearsal_args[@]}" migrate qbank rehearse-migrations --check || waiting=$?
  if [ "$waiting" = 0 ]; then
    "${compose[@]}" stop api worker ingest-worker
    if ! "${compose[@]}" run --rm -T "${rehearsal_args[@]}" migrate qbank rehearse-migrations; then
      "${compose[@]}" start api worker ingest-worker
      echo "Deploy stopped: the migration rehearsal failed (see above). The live database is unchanged and the previous version is running again." >&2
      exit 1
    fi
  elif [ "$waiting" != 10 ]; then   # 10: no new migrations
    echo "Deploy stopped: could not check for new migrations (see above). Nothing live was changed." >&2
    exit 1
  fi
fi

"${compose[@]}" up -d --build --remove-orphans
"${compose[@]}" ps
echo "Deployed. Open https://$DOMAIN (the certificate can take a minute the first time)."
# Keep this script itself current for the next run.
install -m 700 "$APP/infra/aws/deploy.sh" /opt/qbank/deploy.sh
