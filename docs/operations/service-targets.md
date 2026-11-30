# Service targets and alerts (K-13)

> Status: **proposed by Claude on 30 Nov 2026; the owner agrees or changes the numbers** (phase plan, K-13: "Agree the targets").
> The alarms are in [`infra/aws/service_targets.tf`](../../infra/aws/service_targets.tf) and [`monitoring.tf`](../../infra/aws/monitoring.tf).

A **service target** (also called an SLO, "service level objective") is a promise written as a number, for example "the site
answers 99.5% of the time". Each target below says how it is measured and which **alarm** (an automatic email) warns us when it
is at risk. Targets are for the AWS set-up of [ADR-0025](../architecture/adr/0025-aws-single-host-with-rds.md): one small server,
used for development and testing, stopped at night.

## 1. The targets

**Service hours** are 08:00 to 23:00 India time. The night stop is planned and does not count against any target.

| # | Target | Measured by | Alarm (email) |
|---|---|---|---|
| 1 | **Availability:** the site is up 99.5% of service hours (at most about 2 h 15 min down in a month) | Route 53 health checkers in three regions call `https://<domain>/health/ready` every 30 s. It answers 200 only when the API reaches the database and the migrations are current, so the whole path is checked | `qbank-site-down`: failing for 3 minutes. An "OK" email follows when it recovers |
| 2 | **Errors:** under 1% of requests a day end in a server error (5xx) | Each API request writes one `request_completed` log line with its `status`; a metric filter counts the lines | `qbank-api-server-errors`: 5 or more in 10 minutes |
| 3 | **Speed:** 95% of requests finish within 1 second, measured inside the server | The same lines carry `duration_ms`; a filter counts requests over 2 s | `qbank-api-slow`: 20 or more over 2 s in 15 minutes |
| 4 | **Background work:** no job fails for good without us knowing | The worker logs `job_failed` (all attempts used) and `worker_poll_failed` (cannot reach the database) | `qbank-background-failures`: any one in 15 minutes |
| 5 | **Data loss (RPO, "recovery point"):** database at most 5 minutes; files at most 30 days of old versions kept | RDS point-in-time recovery (7 days); S3 versioning. The daily off-site copy ([aws-backups.md](./aws-backups.md)) is a second, independent copy (up to 24 h old) | None: proved by the **restore drill**, not by an alarm |
| 6 | **Recovery time (RTO):** back in service within 4 hours after losing the server or the database | Rebuild with Terraform and `deploy.sh`; restore from RDS or the off-site copy | None: timed in the restore drill ([ADR-0017](../architecture/adr/0017-backups-and-restore.md)) |

Already in place before K-13 (in `monitoring.tf`): the server's own status check, CPU above 90% for 30 minutes (server and database),
database storage below 2 GB, and the monthly budget.

The thresholds are a starting point for a development set-up with few users. Once real faculty use it, look at a month of the
dashboard and tighten them (for example, alarm on the error **rate** rather than a count).

## 2. Where to look

CloudWatch, **Dashboards**, `qbank` (in the region in `terraform.tfvars`; the uptime widget reads from us-east-1 by itself). It shows the
site's up/down line, requests with server errors and slow requests, failed background jobs, CPU, database storage and connections,
and a table of the latest server errors with their **request IDs** (the `X-Request-ID` a user can read from an error message), so one
search in the `/qbank/app` log group finds the whole story.

## 3. When an alarm email arrives

| Alarm | First steps |
|---|---|
| `qbank-site-down` | Open the site. If the server is stopped (night stop, or someone stopped it): start the database, then the server ([aws-deploy.md](./aws-deploy.md), "Night stop"). Otherwise, in Session Manager: `sudo docker ps` (a container restarting?), then the `/qbank/app` logs. `/health/ready` says `database: unavailable` when RDS is stopped or unreachable |
| `qbank-api-server-errors` | Dashboard table: which route, which request IDs. Search the log group for one request ID to see the error |
| `qbank-api-slow` | Dashboard: is the server or database CPU high at the same time? Which routes (Logs Insights: `filter duration_ms > 2000 \| stats count() by route`) |
| `qbank-background-failures` | Logs Insights: `filter event = 'job_failed' \| fields job_type, error`. `worker_poll_failed` repeating means the worker cannot reach the database |

## 4. Testing that the emails arrive (owner, once after `terraform apply`)

First click the confirmation link in the "AWS Notification - Subscription Confirmation" email; without it no alarm email is sent.
Then, in **AWS CloudShell**, fire each alarm by hand. CloudWatch sets it back to its real state at the next check (within
minutes), which sends the "OK" email:

```bash
aws cloudwatch set-alarm-state --region us-east-1 --alarm-name qbank-site-down \
  --state-value ALARM --state-reason "K-13 alert test"
aws cloudwatch set-alarm-state --alarm-name qbank-api-server-errors \
  --state-value ALARM --state-reason "K-13 alert test"
```

Both emails (ALARM, then OK) should arrive within a few minutes. Write the date in the K-13 row of the
[phase plan](../product/02-phase-plan.md): that is the "alerts fire in a test" exit check. A fuller test of the uptime alarm: stop the
server by hand during service hours and wait 3 to 4 minutes (start it again afterwards).

## 5. How the night stop is handled

At 22:55 a schedule switches the uptime check **off** (a switched-off check counts as healthy), so stopping the server at 23:00 is not
reported. At 08:15 it is switched **on** again; if the site is not up by then, the alarm fires as usual. The log-based alarms need no
switch: no log lines means nothing went wrong. Without the night stop (`schedule_enabled = false`) the check simply runs all day.

## 6. Cost

About **US$3 a month** more (US-East prices, Claude's estimate; check Cost Explorer after a week): the HTTPS health check about
US$1.50, the four log-based metrics about US$1.20, four more alarms US$0.40; the dashboard and the metric filters are free. Turn the
uptime check off with `uptime_check_enabled = false` if needed.

## 7. Limits (deliberately not covered yet)

- Only the API's requests are counted; the web server's own page rendering is checked only through the uptime check.
- Speed is measured inside the server. Faculty in India add about 0.25 s of network time to a us-east-1 server.
- No memory alarm: AWS does not see the server's memory without its CloudWatch agent. If containers are killed for lack of memory,
  move to `t4g.medium` ([aws-deploy.md](./aws-deploy.md), "Memory").
- One alert channel (email to `alert_email`).
