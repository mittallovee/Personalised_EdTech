#!/bin/bash
# Prints `export` lines for the restic / Cloudflare R2 settings kept in Parameter Store (/qbank/*), so the
# secrets are never written to a file. Use:   eval "$(infra/aws/r2-settings.sh)"
# The values are put in by the owner (docs/operations/aws-backups.md); this script only reads them.
set -euo pipefail
# shellcheck source=/dev/null
. "${QBANK_SETTINGS:-/etc/qbank/settings}"
aws_cli="${AWS_CLI:-aws}"

get() {
  local value
  value="$("$aws_cli" ssm get-parameter --region "$REGION" --with-decryption --name "/qbank/$1" \
    --query Parameter.Value --output text 2> /dev/null || true)"
  if [ -z "$value" ] && [ "${2:-required}" = required ]; then
    echo "Missing Parameter Store value /qbank/$1 (see docs/operations/aws-backups.md)." >&2
    exit 1
  fi
  printf '%s' "$value"
}

printf 'export RESTIC_REPOSITORY=%q\n' "$(get r2_repository)"
printf 'export RESTIC_PASSWORD=%q\n' "$(get restic_password)"
printf 'export AWS_ACCESS_KEY_ID=%q\n' "$(get r2_access_key_id)"
printf 'export AWS_SECRET_ACCESS_KEY=%q\n' "$(get r2_secret_access_key)"
printf 'export HEALTHCHECK_URL=%q\n' "$(get healthcheck_url optional)"
