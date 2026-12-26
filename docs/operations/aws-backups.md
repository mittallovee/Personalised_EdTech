# Off-site backups and the restore drill on AWS (M7: K-16, K-03)

> Decisions: [ADR-0021](../architecture/adr/0021-offsite-backups-restic-to-cloudflare-r2.md) (restic to Cloudflare R2),
> [ADR-0017](../architecture/adr/0017-backups-and-restore.md) (targets, restore beside the old one),
> [ADR-0025](../architecture/adr/0025-aws-single-host-with-rds.md) (the AWS set-up). The same scripts and ideas as on your PC
> ([offsite-backups.md](./offsite-backups.md)); this page is what is different on the server.
>
> **Status: written and tested on a local database (the comparison logic and its failure cases). The restic and R2 parts and the
> RDS parts have not run yet: the first real run is the proof.** Expect to fix small things; each step says what you should see.

## What you have, in plain words

Three layers, so no single mistake loses the data:

| Layer | What | Loses at most | Kept |
|---|---|---|---|
| **RDS automated backups** | AWS keeps the database continuously and lets you restore to any minute | about 5 minutes | 7 days (set in Terraform) |
| **S3 versioning** | An overwritten or deleted file can be recovered | nothing for 30 days | 30 days of old versions |
| **R2 copy (this page)** | Once a day the server dumps the database, copies the files bucket, encrypts both with **restic** and uploads them to your **Cloudflare R2** bucket (a different company and account) | up to 24 hours | 14 daily, 8 weekly, 6 monthly |

The R2 copy is the one that survives a mistake in your AWS account (deleted, locked or hacked). It runs at **20:30 India time**, before
the server is usually stopped; if it was off then, the backup runs soon after the next start.

## Set it up once (you; about 30 minutes)

1. **Cloudflare R2:** follow [offsite-backups.md section 1](./offsite-backups.md) (enable R2, create a **private** bucket such as `qbank-backups-aws`, create an API token
   with **Object Read & Write limited to that bucket**, note the account ID). Use a separate bucket from any PC backups.
2. **Make a long random password for restic** (it encrypts everything; **if it is lost nothing can be restored**). Put it in your password manager with the R2 keys.
3. **Save the settings in AWS** (console: **Systems Manager, Parameter Store, Create parameter**, region N. Virginia, type **SecureString**, tier Standard). Five names:

| Name | Value |
|---|---|
| `/qbank/r2_repository` | `s3:https://ACCOUNT_ID.r2.cloudflarestorage.com/BUCKET_NAME` |
| `/qbank/restic_password` | the restic password |
| `/qbank/r2_access_key_id` | the R2 Access Key ID |
| `/qbank/r2_secret_access_key` | the R2 Secret Access Key |
| `/qbank/healthcheck_url` | optional: a [healthchecks.io](https://healthchecks.io) ping address (check period 1 day, grace 6 hours), which emails you if a day passes with no success |

4. **On the server** (Session Manager), get the latest code and look before you leap:

```bash
sudo nohup /opt/qbank/deploy.sh > /tmp/deploy.log 2>&1 &
```
```bash
sudo /opt/qbank/app/infra/aws/backup-offsite.sh --check
```
You should see three lines: the database role, the files bucket size, and `R2 settings: present`. **The first line matters most** (see "The one open question" below).

5. **Create the encrypted store, once, and take the first backup:**
```bash
sudo /opt/qbank/app/infra/aws/backup-offsite.sh --init
```
```bash
sudo /opt/qbank/app/infra/aws/backup-offsite.sh
```
It ends with `off-site backup finished`. The deploy also turns the daily timer on once `/qbank/r2_repository` exists
(`systemctl list-timers qbank-backup.timer` shows the next run). Logs: `/var/lib/qbank-backup/backup.log`.

## The one open question: can the database admin see every row?

Every tenant table has forced row-level security, so a dump is complete only if the backup role is a superuser or has `BYPASSRLS`.
`backup-db.sh` refuses to run otherwise (it never writes a backup that only looks complete). On RDS the admin is **not** a superuser,
and **I do not yet know whether it can bypass row-level security**; `--check` answers it in one line.

- **It says "can see every row":** nothing more to do.
- **It says "CANNOT bypass":** the R2 dump is not possible with this role, and it needs your decision, because every option touches tenant isolation (a rule I do not change on my own).
  The options: (a) rely on RDS point-in-time recovery plus **RDS snapshot export** for the provider-independent copy; (b) a dedicated read-only `qbank_backup` role that has a
  read policy on each table (a reviewed migration, with an ADR and tests that it cannot be used by the app); (c) ask AWS support whether the RDS admin can be granted `BYPASSRLS`.
  I would recommend (b) if the admin cannot bypass, and will write it only once you say so.

## The restore drill (do it right after the first backup, then once a month)

A backup nobody has restored is only a hope. The drill restores the latest R2 copy **beside** the live data (never over it), compares, and deletes the copy:

```bash
sudo /opt/qbank/app/infra/aws/restore-drill.sh
```
Take a backup first (step 5) so the copy and the live data match. What you should see:

```
1. backup brought back from R2: N s (every file read back and checked)
2. database restored into a new database (drill_...): N s
3a. rows: all N tables have exactly the live row counts
3b. row-level security: N policies and every flag identical to the live database
3c. files: N files, names and sizes identical to the live bucket
4. copies deleted. Total N s; the recovery target is 14400 s
RESULT: PASS
```
How it judges: it **fails** if a table's rows or the files differ (changes made since the backup are expected; `--allow-drift` reports them without failing), and it **always fails**
if a row-level-security flag or policy is missing in the copy, even with `--allow-drift`, because a restore that quietly loses a protection is the worst outcome. It also refuses to run if the
database role cannot see every row, or if it finds no policies to compare (a comparison of nothing proves nothing). The tests for this are in `tests/integration/test_aws_restore_drill.py`.

**Write down the "Total" time**: it is the first real measurement against the 4-hour target in ADR-0017.

## The second drill: RDS point-in-time recovery (console; do it once now, about 30 minutes)

This proves the 5-minute layer. It creates a **temporary** extra database (about US$0.02 an hour), so delete it when done.

1. Console, **RDS, Databases, `qbank`, Actions, Restore to point in time.** Choose **Latest restorable time**.
2. **DB instance identifier** `qbank-restore-test`; instance class `db.t4g.micro`; **Public access: No**; security group **`qbank-database`**; leave the rest. **Restore.**
3. Wait until its status is **Available** (about 10 to 20 minutes). **Write down how long it took.**
4. From the server terminal, check it answers and has your data (the admin login is the same; if it is refused, tell me, because a managed password may need resetting):
```bash
sudo docker run --rm -e PGSSLMODE=require -e PGPASSWORD="$(sudo grep -E '^POSTGRES_PASSWORD=' /opt/qbank/app/.env | cut -d= -f2- | sed -e "s/^'//" -e "s/'\$//")" postgres:17 psql -h qbank-restore-test.REPLACE_WITH_THE_ENDPOINT_AFTER_THE_FIRST_DOT -U qbank_owner -d qbank -c "select count(*) from users"
```
(the console shows the endpoint on the new database's page: copy it whole in place of the host name.)
5. **Delete it:** Actions, Delete; untick "create final snapshot" and "retain automated backups"; confirm. **Check it is gone**, so it does not keep billing.

## If the real thing happens

1. **Do not panic and do not restore over the live database.** Restore beside it (RDS point-in-time into a new instance, or `restore-db.sh` into a new database from the R2 copy), check it as the drill does, then point the app at it.
2. The R2 copy can be restored on any machine with Docker and `infra/scripts/restore-offsite.sh` (it needs the restic password and the R2 keys from your password manager).
3. Tell me; I will walk through it with you.
