# Service targets and alerts (K-13)

> Requirement **K-13**: written uptime and speed targets, with alerts that are tested. **Proposed by Claude; the owner agrees or changes them** (edit this page).
> Built in `infra/aws/` (`uptime.tf`, `app-alarms.tf`, `monitoring.tf`, `schedule.tf`), checked offline by `terraform test` (`infra/aws/tests/`) and by
> `tests/unit/test_aws_alarm_patterns.py` (the log filters against the lines the app really writes); the data targets come from [ADR-0017](../architecture/adr/0017-backups-and-restore.md).

## Targets

The system is used for **development and testing** now, and is stopped when the owner asks, to save money, so the targets have two columns. Numbers marked *proposed* are decisions for the owner.

| What | Now: development and testing (AWS, small, stopped 23:00 to 08:00 India time) | Later: real users (proposed) |
|---|---|---|
| **Availability** | While the owner has it started, answering **99% of the minutes** (about 4.5 hours of allowed trouble in a month of 15-hour days). Time it is stopped on purpose is not an outage. | **99.5% of every month, 24 hours a day** (about 3.6 hours a month) |
| **Speed** (from the load tests, [load-tests.md](./load-tests.md)) | p95 **under 300 ms** for lists, filters and code lookups; **under 800 ms** for search; with 5 people at once. Measured on the owner's PC; to be measured again on this server in the performance pass. | same, measured on the production size |
| **Data we may lose** (RPO) | **5 minutes** from the database's own recovery; **24 hours** from the daily R2 copy | 5 minutes |
| **Time to be working again** (RTO) | **4 hours** from backup files; **1 hour** from point-in-time recovery. *Unmeasured until the restore drills in [aws-backups.md](./aws-backups.md) are run.* | 1 hour |
| **A failure is noticed** | within **5 minutes** by an email (the alarms below) | same, plus a phone notification |
| **Cost** | about US$22 a month; a budget alarm at US$30 | set when the production plan is chosen |

## What raises an alert (all go to the one alert email)

| Alarm | Means | First thing to do |
|---|---|---|
| `qbank-site-down` | `https://<site>/health/ready` has not answered for 3 minutes, as seen from outside AWS. *A timed night stop silences it 22:55 to 08:20; a stop the owner asks for is reported like any other.* | Open the site. If it is down: EC2 console, is the server running? Then Session Manager: `sudo docker ps`, and `sudo docker logs qbank-api-1 --tail 50`. |
| `qbank-server-status-check-failed` | AWS says the server itself is unhealthy | Reboot the instance from the console; if it recurs, tell Claude |
| `qbank-server-cpu-high` / `qbank-database-cpu-high` | above 90% for 30 minutes | Look at the dashboard; may mean a stuck job or a real load (then a bigger size) |
| `qbank-database-storage-low` | under 2 GB of database disk left | RDS grows by itself up to 3 times its size; check what is filling it |
| `qbank-app-errors` | the application logged 5 or more errors in 5 minutes | CloudWatch, Log groups, `/qbank/app`, search `"level": "error"` |
| `qbank-http-5xx` | 5 or more requests failed with a server error in 5 minutes | same |
| `qbank-slow-requests` | 20 or more requests took over 2 seconds in 15 minutes (the speed target is at risk) | Dashboard: is the server or database CPU high at the same time? Logs Insights on `/qbank/app`: `filter duration_ms > 2000 \| stats count() by route` |
| `qbank-jobs-failed` | a background job (an AI run, a document reading) failed after all its attempts. It is logged as a warning, so `qbank-app-errors` does not see it | Logs Insights on `/qbank/app`: `filter event = 'job_failed' \| fields job_type, error` |
| Budget emails (50%, 80%, 100% of US$30) | spending is above the limit's share | Cost Explorer; stop what is not needed |

One page to look at: the CloudWatch **dashboard `qbank`** (the link is printed by `terraform apply` as `dashboard_url`).
The alert email must be **confirmed** once (AWS sends a "Subscription confirmation" mail).

## Test that the alerts fire (do this once after `terraform apply`, then note the date)

An alert that has never fired is only a hope. During the awake hours (08:30 to 22:30 India time):

1. **Email path.** From any terminal with AWS access (CloudShell, or the server's Session Manager):
```bash
aws cloudwatch set-alarm-state --region us-east-1 --alarm-name qbank-app-errors --state-value ALARM --state-reason "alert test"
```
   You should get an email "ALARM: qbank-app-errors" within a minute. It sets itself back to OK on the next check.
2. **Real outage.** In Session Manager, stop the web container for 5 minutes, then start it:
```bash
sudo docker stop qbank-web-1 && sleep 300 && sudo docker start qbank-web-1
```
   Expect, about 3 to 4 minutes after the stop, an email "ALARM: qbank-site-down", and an "OK" email after the start.

| Test | Date | Result |
|---|---|---|
| Email path (app errors) | | |
| Real outage (site down) | | |

## What this does not cover yet
- No phone notification (email only), no error-tracking service (Sentry, planned in ADR-0019), and the speed targets are not measured on this server yet (the slow-request alarm watches for trouble, it does not measure the p95).
- The uptime check costs about US$2 a month (Route 53) and only works in region `us-east-1`.
