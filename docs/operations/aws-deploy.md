# Deploy to AWS (M7): step by step

This sets up the plan in [ADR-0025](../architecture/adr/0025-aws-single-host-with-rds.md): one small server for the containers,
a managed PostgreSQL database (RDS) and a private file bucket (S3), about US$34 a month if left on all the time (about US$22 if stopped half of each day). **Everything is created by
Terraform** (the cloud set-up written as reviewed text files in `infra/aws/`), which **you** run in **AWS CloudShell**: a free
terminal inside the AWS console that is already signed in as you. Claude never gets your AWS keys.

> **Status: run once against a real account (2026-11-29/30); the app came up.** The first run needed four fixes, listed under
> "Lessons from the first real deploy" below and already in the code. Each step says what you should see so a surprise is obvious.
> Stop and ask if anything differs.

Words used here: **Terraform** reads the files and makes (or changes) exactly what they describe; **plan** is a preview of that;
**Session Manager** is a browser terminal on the server, with no open SSH port; **Parameter Store** is AWS's place for small secrets.

## Lessons from the first real deploy (2026-11-29/30)

- **Free plan blocks S3** on a new account: upgrade to the Paid plan first (credits carry over).
- **CloudShell is wiped when it restarts** (`/tmp` and shell variables). Before any Terraform command run
  `export TF_DATA_DIR=/tmp/tfdata TF_PLUGIN_CACHE_DIR=/tmp/tfcache; mkdir -p $TF_DATA_DIR $TF_PLUGIN_CACHE_DIR`, set `REGION` and
  `STATE` again and repeat `terraform init -backend-config=...` (the provider is too big for CloudShell's 1 GB home).
- **CloudShell may refuse to start on a brand-new account** ("account verification in progress", up to two days). Everything it
  does has a console route: the sandbox key is made in IAM (user `qbank-ingest-sandbox`, Security credentials, Create access key)
  and stored as two SecureString parameters in Systems Manager, Parameter Store: `/qbank/ingest_access_key_id` and
  `/qbank/ingest_secret_access_key`.
- **Set `alert_email` before the plan**: the example file holds a placeholder, and alerts would go nowhere.
- **Run one deploy at a time**; start it with `sudo nohup /opt/qbank/deploy.sh > /tmp/deploy.log 2>&1 &` and watch `tail -f /tmp/deploy.log`.
- The deploy needs no GitHub token while the repository is public.
- A managed database admin is not a superuser: `infra/db/ensure-app-role.sh` therefore only refreshes passwords of existing roles
  (tested in `test_ensure_app_role_managed_db.py`).

## Before you start

- **Account plan.** On the **Free plan** AWS blocked creating an S3 bucket (a policy only AWS can change), and S3 is needed here.
  Go to **Billing and Cost Management, Account, Account plan** and upgrade to the **Paid plan**. As AWS describes it, your unused
  credits carry over and are used first; only usage beyond them is charged to your card; the Free plan's automatic "suspend instead
  of charging" safety is gone and, as far as I know, you cannot go back to it. With the night stop the bill is about US$22 a month,
  so US$100 of credits lasts about four months. Afterwards, in CloudShell, check the block is gone with
  `aws s3api create-bucket --bucket qbank-test-$RANDOM-$(date +%s) --region us-east-1` followed by deleting that empty bucket with
  `aws s3api delete-bucket --bucket NAME --region us-east-1` (if it is **still** denied, stop and tell Claude: the files then go on the
  server's disk instead).

- AWS account created, **MFA** on the root user, and a daily-use admin user (not root) that you are signed in as.
- Pick the region **in the top-right of the console and keep it the same for every step**: `us-east-1` (N. Virginia, cheapest) is
  the default. Mumbai (`ap-south-1`) is about US$7 a month more but much faster for faculty in India: decide **now**, because
  moving later means moving the database. Below, `REGION` means your choice.
- The email address that should get cost and health alerts.
- Your domain's DNS, in Cloudflare (step 5). This runbook uses `app.loveemittal.online`.

## 1. Open CloudShell and install Terraform

Click the **terminal icon** (CloudShell) in the console's top bar, wait for the prompt, then:

```bash
mkdir -p ~/bin && cd /tmp
curl -fsSLo terraform.zip https://releases.hashicorp.com/terraform/1.13.5/terraform_1.13.5_linux_amd64.zip
echo "0dbe3fcc268eb670801af6a6456799d1ae26e72e73797f6c6167e18aafd1fd9a  terraform.zip" | sha256sum -c -
unzip -o terraform.zip terraform -d ~/bin
export PATH="$HOME/bin:$PATH"; terraform version
```

You should see `OK` from the checksum and `Terraform v1.13.5`. (If CloudShell is the Arm kind, `uname -m` says `aarch64`: download
the `linux_arm64` file instead and skip the checksum line; tell Claude.)

## 2. Get the code

```bash
git clone https://github.com/mittallovee/Personalised_EdTech.git
cd Personalised_EdTech && git checkout claude/nice-pascal-k23lo3   # until this is merged; later use main
cd infra/aws
```

If the repository is private, GitHub asks for a username and a **personal access token** as the password.

## 3. Make the place that remembers what Terraform built

The state file is Terraform's memory. Keep it in a private bucket, not in CloudShell (which is deleted after 120 idle days).
Replace `REGION`:

```bash
REGION=us-east-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
STATE=qbank-tfstate-$ACCOUNT-$REGION
if [ "$REGION" = us-east-1 ]; then aws s3api create-bucket --bucket $STATE --region $REGION
else aws s3api create-bucket --bucket $STATE --region $REGION --create-bucket-configuration LocationConstraint=$REGION; fi
aws s3api put-public-access-block --bucket $STATE --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-versioning --bucket $STATE --versioning-configuration Status=Enabled
aws s3api put-bucket-encryption --bucket $STATE --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
terraform init -backend-config="bucket=$STATE" -backend-config="region=$REGION"
```

You should see `Terraform has been successfully initialized!`.

## 4. Preview, then create

```bash
cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars          # set alert_email (domain_name is already app.loveemittal.online; region if not us-east-1)
terraform plan -out plan.out
```

Read the plan summary: it should say about **50 to create, 0 to change, 0 to destroy**, and list a VPC, subnets, one `aws_instance`,
one `aws_db_instance`, one files bucket with its settings, a budget, alarms, four night-stop schedules and IAM pieces. Nothing should be "destroy".
Then:

```bash
terraform apply plan.out       # about 10 to 15 minutes (the database is the slow part)
```

When it ends it prints `site_address`, `server_public_ip`, `server_instance_id`. **Open your email now** and click the confirmation
links from **AWS Notifications** (the health alarms) and from **AWS Budgets**: until you click, no alert is sent.

## 4b. Point your domain at the server (Cloudflare)

In Cloudflare, DNS, **Add record**: type **A**, name **app**, IPv4 address = the `server_public_ip` that apply printed, and the cloud
set to **DNS only (grey)**, not proxied. (Grey lets the server get its HTTPS certificate by itself; you can try the orange proxy
later, see below.) Check from CloudShell: `getent hosts app.loveemittal.online` shows that address. Wait for it before step 7.

## 5. Give the server read access to the code (only if the repository is private)

The repository is public, so **skip this step**: the server fetches the code without a token. If you ever make it private, do the following.

Create a **fine-grained GitHub token**: GitHub, Settings, Developer settings, Personal access tokens, Fine-grained tokens, for
this repository only, permission **Contents: Read-only**, a 90-day expiry. Then, in CloudShell (the value is typed hidden):

```bash
read -rs -p "Paste the token, then Enter: " TOKEN; echo
aws ssm put-parameter --region $REGION --type SecureString --name /qbank/github_token --value "$TOKEN" --overwrite >/dev/null; unset TOKEN
```

## 6. Make the document sandbox's own key (once)

```bash
bash create-ingest-key.sh $REGION
```

You should see `Stored the sandbox key in Parameter Store`. The key is never printed.

## 7. Start the app

Console, **EC2**, Instances, select `qbank`, **Connect**, tab **Session Manager**, **Connect** (if it says the instance is not ready,
wait two minutes: first boot installs Docker). In that terminal:

```bash
sudo tail -n 3 /var/log/qbank-bootstrap.log     # should end with "Bootstrap finished"
sudo /opt/qbank/deploy.sh                       # first time about 10 to 15 minutes: it builds the images
```

It ends with `Deployed. Open https://...`. Check the containers: `sudo docker compose -f /opt/qbank/app/compose.yaml -f /opt/qbank/app/compose.aws.yaml ps`
(run it from `/opt/qbank/app`); every service should be `running` or `healthy` (`migrate` and `db-init` show `exited (0)`: that is right).

If the deploy stops with `container qbank-postgres-1 is unhealthy`, that container is the gate (the sandbox's door to the database),
and `sudo docker logs qbank-postgres-1` says why. **Run only one deploy at a time**: two at once fight over container names.

## 8. Create your platform admin

Still in Session Manager:

```bash
cd /opt/qbank/app
sudo docker compose -f compose.yaml -f compose.aws.yaml run --rm migrate qbank create-platform-admin --email YOU@example.com --name "Your Name"
```

It asks for a password twice. Then open the `site_address` from step 4 and sign in.

## 9. Check it works

| Check | Expected |
|---|---|
| Open `site_address` | The sign-in page over HTTPS (a padlock). The certificate can take a minute the first time |
| Sign in as the platform admin, create a test coaching | As in the [M1 demo](./m1-demo.md) |
| Upload a picture in a question | It shows again after a reload (stored in S3) |
| **Uploads**, upload a small PDF | It becomes *Pages ready* (the sandbox read it from S3 and wrote pictures back, through the gate) |
| Console, S3, your files bucket | Objects under `org/.../ingest/` and `org/.../ingest-pages/`; **no public access** |
| Console, CloudWatch, Log groups, `/qbank/app` | Log lines from the containers |
| Console, Billing, Budgets | `qbank-monthly` exists |
| Console, RDS, `qbank`, Maintenance & backups | Automated backups on, retention 7 days |

## 10. Updating later

Until this work is merged the server deploys the branch named by `repo_branch` (default `claude/nice-pascal-k23lo3`); after the
merge set it to `main` in `/etc/qbank/settings` (`REPO_BRANCH=`) and in `terraform.tfvars`. To update: in Session Manager run `sudo /opt/qbank/deploy.sh` again (when the new code brings database migrations, it first rehearses them on a copy of the live database: [migration-rehearsal.md](./migration-rehearsal.md)): it fetches the code, keeps your secrets, rebuilds
and restarts. Infrastructure changes: edit `infra/aws`, `terraform plan`, review, `terraform apply`.

## Things to know

- **Starting and stopping.** Nothing stops the machines on a timer (since 2026-12-25). Stopped, they cost only the disks and the
  fixed address, and the site is unreachable. To start, start the database first, then the server (console: RDS, `qbank`,
  Actions, Start; then EC2, `qbank`, Instance state, Start; the database takes about five minutes and the containers come back
  by themselves). To stop, stop the server, then the database. RDS starts itself again after 7 days stopped. For a timed night
  stop (23:00 to 08:00 India time), set `schedule_enabled = true` and `terraform apply`.
- **Cloudflare's orange proxy** (hides the server address, adds protection) can be turned on later, but then set the Cloudflare SSL
  mode to **Full (strict)** and `CLIENT_IP_HEADER` to `CF-Connecting-IP` for sign-in rate limits to see real visitor addresses
  (ADR-0014); ask Claude to make that change with you.
- **Memory.** The server has 2 GB (the largest ARM size the Free plan allowed). It runs with 4 GB of swap, so the first build is slow
  (about 15 to 20 minutes) and an out-of-memory stop is possible. On the Paid plan you may set `instance_type = "t4g.medium"`
  (about US$12 more a month always on) if it is too tight.
- **One server.** If it fails, the site is down until it is rebuilt (Terraform plus `deploy.sh`, under an hour). Data is safe in RDS and S3.
  The CloudWatch alarm emails you when the server stops answering its health checks.
- **Certificate.** Caddy gets the HTTPS certificate for your domain the first time it is asked; if the A record was not ready then,
  it retries by itself, or run `sudo docker restart qbank-proxy-1` after the record resolves.
- **The database admin password** is made and kept by RDS in Secrets Manager. You never need it; `deploy.sh` reads it.
- **Daily off-site backup** to Cloudflare R2 ([offsite-backups.md](./offsite-backups.md)) is not set up on the server yet; RDS keeps 7 days of
  its own point-in-time backups meanwhile. Setting up the R2 copy from the server is the next piece.
- **Cost:** about US$22 a month if stopped half of each day (server 6, database 6, disks 5, fixed address 4, other 1; US-East
  prices, my estimate) and about US$34 if never stopped. Check Billing, Cost Explorer after a day. Budget emails at 50%, 80% and 100% of US$30. A budget only **warns**: it
  does not stop spending.
- **Tear down** (stops the bill): `terraform destroy` will stop at the database, which has deletion protection; turn it off first with
  `aws rds modify-db-instance --db-instance-identifier qbank --no-deletion-protection --apply-immediately`, and empty the files bucket.
  It takes a final snapshot named `qbank-final`.

## Not yet proved (be ready for these)

1. RDS has no true superuser. Two things depend on whether its admin user can bypass row-level security: the backup script (it refuses
   a role that cannot) and the migrations (they run as that user against tables with forced row-level security). If `migrate` fails
   with a permission or policy error in step 7, stop and tell Claude: it is expected to need a small fix. See the
   [comparison](../architecture/m7-cloud-comparison.md#4-risks-that-apply-to-both-a-day-one-spike-before-committing), section 4.
2. The sandbox's route to S3 through the gate is tested piece by piece (the proxy's allowlist, the database forwarder, the compose
   rules) but not as a whole until step 9's PDF upload works on the real server.
3. Containers reaching the instance role (for the API's and worker's S3 access) depends on the metadata hop limit set in `ec2.tf`.

## 11. Optional: nightly update (M14 14k)

Only after a successful manual deploy of `main`. The server then updates itself once a night
(03:30 India time by default) with the same script, including the migration rehearsal. It
**needs both machines running overnight**, so leave the timed night stop off; running overnight costs more.

In `terraform.tfvars` set `repo_branch = "main"`, `schedule_enabled = false`,
`auto_update_enabled = true` (and `auto_update_utc`, 22:00 to 22:49). Then
`terraform plan -out=night.plan` (expect an SSM document, association and parameter; no EC2 or RDS
replacement), read it, `terraform apply night.plan`. In Session Manager `systemctl list-timers
qbank-update.timer` shows the next run. A failure writes `QBANK_NIGHTLY_DEPLOY_FAILED` to the
CloudWatch log group `/qbank/app`, stream `nightly-deploy`. A failure after the rehearsal can leave
a partial deployment: check `docker compose ps` and the site, then deploy by hand.

To turn it off set `auto_update_enabled = false`, plan and apply, then on the server
`sudo systemctl disable --now qbank-update.timer`.
