# Deleting an original for good (M13 13c, G-10)

Design: [m13-design-note.md](../architecture/m13-design-note.md) (M13-D3, D4). This page grows with each slice.
**No route can start a deletion yet** (13c-3 adds it), so nothing is deleted in a running system. The feature flag
`original_deletion` exists and is off:

| Slice | What it adds | State |
|---|---|---|
| 13c-1 | `Storage.purge(key)`: removes a file **and every old version** of it. The Terraform rights it needs | done |
| 13c-2 | The job that purges an original, its pages and their text; the flag; the proof that questions survive | this change |
| 13c-3 | The routes (preview of the counts, request), audit events, the dashboard leaves purged files out | after that |
| 13d | The confirmation dialog in the web app | after that |

## Why a new storage call

The cloud bucket keeps every old version of a file for 30 days (`infra/aws/s3.tf`). The existing `Storage.delete`
only hides the newest version, so the file could still be restored for 30 days. `purge` lists every version and
delete marker of **exactly that key** and removes each one. It is safe to repeat (the second call removes 0), and a
folder on disk (local development) has no old versions, so there it is the same as `delete`.

Backups are not touched: they keep a deleted file until they expire (up to 6 months). The deletion screen says so
(M13-D4).

## What you apply (Terraform)

`infra/aws/purge-rights.tf` adds a second policy to the **server's role** only, with two rights:

| Right | On | Why |
|---|---|---|
| `s3:ListBucketVersions` | the bucket, only for keys under `org/*/ingest/*` and `org/*/ingest-pages/*` | find old versions |
| `s3:DeleteObjectVersion` | objects under `org/*/ingest/*` (originals) and `org/*/ingest-pages/*` (page pictures) | remove them |

Question pictures, exports and everything else keep today's rights. The document sandbox's own user is unchanged.

In CloudShell, as for any change to `infra/aws` ([aws-deploy.md](./aws-deploy.md)): `terraform plan`, check that it
**adds one policy and changes nothing else**, then `terraform apply`. Until it is applied, a purge stops with
"The server may not delete old file versions." and removes nothing that was not already removed.

## What the job does (13c-2)

`ingest.purge`, run by the normal worker (the one with the storage rights), for one file:

1. Lists every stored file that belongs to the original: the original, and each page's picture, thumbnail and
   figure crops. Calls `Storage.purge` on each.
2. Only then, in one database transaction: **closes the open candidates** as rejected with the reason "The source
   file was deleted." (with a history entry each), **deletes the page rows** (this removes the page text), marks the
   file `purged_at`, and writes the audit event `ORIGINAL_PURGED` with what was removed and kept.

It **keeps**: every question made from the file (nothing in a question points into an original or a page picture),
the accepted candidates and their decisions, the file's row (name, size, who, when) and the audit log.

Safe to repeat and safe to stop. If the cloud store refuses or the job crashes during step 1, the database is
unchanged and still names every file, so asking again finishes the job. A refusal for missing rights ends the job at
once as failed (the existing alarm for failed background jobs fires) with the sentence "The server may not delete
old file versions. Apply infra/aws/purge-rights.tf, then ask for the deletion again."

Around it (`purge.py`): `request_purge` checks the person is an Owner or admin (`PURGE_ORIGINAL`), that they typed the
file's exact name, that the file has finished (a file being made or read is refused), marks `purge_requested_at`,
queues the job and writes `ORIGINAL_DELETE_REQUESTED`. From then on the file takes no new reading or retry
(`INGEST_BEING_DELETED`). The storage dashboard leaves purged originals out, and a new upload is no longer reported
as a copy of a purged one.

Migration `0068`: two nullable columns on `ingest_files` (`purge_requested_at`, `purged_at`), the right for the app
role to set exactly those two, and `DELETE` on `ingest_pages` for the app role (row-level security still limits it to
its own coaching).

## Checked

- `Storage.purge` is tested against a fake bucket that keeps versions and delete markers, lists in pages, and
  can refuse (`tests/unit/test_storage.py`): every copy goes, a longer key that starts the same is not touched,
  repeating removes 0, a refusal raises `NotAllowed` and leaves the file in place.
- `terraform fmt -check` passes. The policy was **not** applied or tested against a real bucket.
- `tests/integration/test_ingest_purge.py` (13c-2) uploads and reads a real PDF, accepts one candidate into a
  question, purges the original, then reads **every question made from it**: unchanged. It also checks that the file,
  pictures and text are gone, the open candidate is closed, the audit events are right, the dashboard no longer counts
  them, a wrong name or a faculty member or another coaching's Owner is refused, a file still being made is refused,
  asking twice deletes once, and a refusal or a crash changes nothing in the database and asking again finishes.
