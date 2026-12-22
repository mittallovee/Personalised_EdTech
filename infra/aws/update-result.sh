#!/bin/bash
# ExecStopPost also sees a failed preflight or a killed deploy. Only send a
# fixed message. The server already has log rights on this group (iam.tf).
set -eu
if [ "$SERVICE_RESULT" = success ]; then exit 0; fi
logger -t qbank-update "Nightly deployment failed"
# shellcheck disable=SC1091
. /etc/qbank/settings
export AWS_DEFAULT_REGION="$REGION"
stream=(--log-group-name "$LOG_GROUP" --log-stream-name nightly-deploy)
# The stream usually already exists. The write below must still succeed.
aws logs create-log-stream "${stream[@]}" || true
aws logs put-log-events "${stream[@]}" \
  --log-events "timestamp=$(date +%s000),message=QBANK_NIGHTLY_DEPLOY_FAILED"
