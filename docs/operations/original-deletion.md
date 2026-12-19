# Deleting an original for good (M13 13c, G-10)

Design: [m13-design-note.md](../architecture/m13-design-note.md) (M13-D3, D4). This page grows with each slice.
**Nothing in this page deletes anything yet** and the feature flag `original_deletion` does not exist yet:

| Slice | What it adds | State |
|---|---|---|
| 13c-1 | `Storage.purge(key)`: removes a file **and every old version** of it. The Terraform rights it needs | this change |
| 13c-2 | The job that purges an original, its pages and their text; the flag; the proof that questions survive | next |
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

## Checked

- `Storage.purge` is tested against a fake bucket that keeps versions and delete markers, lists in pages, and
  can refuse (`tests/unit/test_storage.py`): every copy goes, a longer key that starts the same is not touched,
  repeating removes 0, a refusal raises `NotAllowed` and leaves the file in place.
- `terraform fmt -check` passes. The policy was **not** applied or tested against a real bucket.
