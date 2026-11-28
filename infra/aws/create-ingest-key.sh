#!/bin/bash
# Run once in AWS CloudShell (README step 6). Makes an access key for the document sandbox's own
# user and stores it in Parameter Store, without ever printing it. Running it again replaces the key.
set -euo pipefail
region="${1:?usage: create-ingest-key.sh <region>}"
user="qbank-ingest-sandbox"

for old in $(aws iam list-access-keys --user-name "$user" --query 'AccessKeyMetadata[].AccessKeyId' --output text); do
  aws iam delete-access-key --user-name "$user" --access-key-id "$old"
done
key="$(aws iam create-access-key --user-name "$user" --output json)"
aws ssm put-parameter --region "$region" --overwrite --type SecureString \
  --name /qbank/ingest_access_key_id --value "$(echo "$key" | jq -r .AccessKey.AccessKeyId)" >/dev/null
aws ssm put-parameter --region "$region" --overwrite --type SecureString \
  --name /qbank/ingest_secret_access_key --value "$(echo "$key" | jq -r .AccessKey.SecretAccessKey)" >/dev/null
echo "Stored the sandbox key in Parameter Store (/qbank/ingest_*). It was not displayed."
