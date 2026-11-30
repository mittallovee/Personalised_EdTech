# Error tracking (K-06)

> Requirement **K-06** (monitoring in practice), [ADR-0019](../architecture/adr/0019-monitoring-stack-and-logging-rules.md) item 7. Code: `services/api/src/qbank/core/error_tracking.py`.
> Logs, metrics, traces and the CloudWatch alarms ([service-targets.md](./service-targets.md)) already show *that* something is wrong; this shows **which unhandled error, where in the code, how often**, grouped, with the first and latest time it happened.

## It is off until you give it an address

Nothing is sent anywhere unless `SENTRY_DSN` is set. The address (a "DSN") comes from a Sentry-compatible service:

- **Sentry** (sentry.io): a free developer plan exists; create a project of type *Python / FastAPI* and copy its DSN. The company is a **data processor** (add it to [the privacy review](../product/privacy-review-dpdp.md) if you use it).
- **GlitchTip**: open-source and Sentry-compatible; self-hosting costs a small server, a hosted plan exists.

I do not create accounts. Treat the DSN as a secret (it only lets someone *send* events to your project, but keep it out of the repository and chat).

**On the AWS server:** save it as a SecureString in Systems Manager, Parameter Store, named `/qbank/sentry_dsn` (region N. Virginia), then run `sudo /opt/qbank/deploy.sh`. **On your PC:** put `SENTRY_DSN=...` in `.env`. The API and the worker report; the document sandbox does not (it has no network, by design).

## What is sent, and what never is

Only **unhandled exceptions** (a crash that the code did not expect). Each event carries: the error's **type** (for example `ValueError`), the **stack trace** (file names, line numbers, function names), the time, the service (`api` or `worker`) and the environment.

**Never sent** (switched off explicitly, and checked by tests with bait values): the request's headers, cookies, query string and body; the user and the visitor's IP address; local variables; source lines; log lines and breadcrumbs; performance traces; and **the error's message**, because a message can contain a question, a name or an email. To see the message, take the `request_id` (the error response shows it to the user) and search the log for it.

## Check that it works (after setting the address)

In the server's Session Manager, or on your PC, cause one deliberate error report from inside the running API container:

```bash
sudo docker exec qbank-api-1 python -c "import sentry_sdk; from qbank.core.config import get_settings; from qbank.core.error_tracking import setup_error_tracking; setup_error_tracking(get_settings(), 'check'); sentry_sdk.capture_exception(RuntimeError('test: please ignore')); sentry_sdk.flush()"
```
Within a minute an issue "RuntimeError" appears in the project, with the message shown as removed. Then mark it resolved.

## What this does not do
No alert rules are set up here (do that in the service: for example, email on a new issue). No performance monitoring. Sentry also sees the error's *type and code location*, which is not personal data but does describe the software.
