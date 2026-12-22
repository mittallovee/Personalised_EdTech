# ADR-0036: Optional nightly deploys, and where the dataset is staged (14k)

Proposed for L-07, K-16 and K-19.

**Dataset staging.** The server's role can already read and write every key in the private
files bucket, so no new permission is needed: the owner uploads the dataset to
`staging/dataset/` (outside `org/`, where the app keeps files) and the one-off load container
reads it. We considered narrowing the role to `org/` and adding a temporary read policy for
`staging/`. We did not: it changes a live permission (and the backup scripts) that cannot be tested
without the real account, for little gain on a single-owner deployment. The folder is emptied after
each session.

**Nightly deploys (optional, off by default).** A systemd timer on the existing instance, installed
by Systems Manager (first-boot settings are ignored on an existing host), runs
`deploy.sh --nightly` once a night. It reuses the manual deploy and its migration rehearsal
(ADR-0026), only follows `main`, shares a lock with manual deploys, and writes a fixed failure line
to CloudWatch. It needs the night stop off (`schedule_enabled = false`), which costs more; this is
stated and enforced by a Terraform precondition. A deploy that fails after the rehearsal can leave
a partial deployment: there is no automatic rollback (outside ADR-0025).
