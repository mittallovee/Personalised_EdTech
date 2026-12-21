# ADR-0035: Labels, flags and working notes are "extras" kept outside the question's text
- Status: **Accepted** (owner approved the M14 design note on 2026-12-21, M14-D4 and M14-D5) · Date: 2026-12-21 · Requirements L-02, L-03 · Builds on [ADR-0005](./0005-tenant-isolation.md) and [ADR-0020](./0020-review-workflow-bound-to-a-frozen-revision.md)

## Context
The first dataset (68,112 questions) brings facts that are not the question's text: estimated time, calculator use, skills, where it came from, how it was checked, and problems to fix later ("no answer key"). The owner wants to filter on them, correct them in bulk and delete the temporary ones. If they lived in the revision, every label change would freeze or change the question's text and its ETag, and a published question could not be labelled without a correction.

## Decision
1. **One table, `question_extras`**: one row per coaching, question and key (`key`, JSON `value` up to 4 KB, who set it and from where: `PERSON`, `LOADER` or `AI`, and a batch id). Coaching-owned, forced row-level security (ADR-0005).
2. **Outside the revision.** Writing an extra never creates a revision, never changes an ETag and never needs a correction. It is audited (`QUESTION_EXTRA_SET`, `QUESTION_EXTRA_DELETED`) with the old and new value instead.
3. **Three kinds of key, nothing else.** *Registered labels* (a short list in code with a type and limits), *flags* (`flag.<name>` with `{"blocking": bool, "note": text}`), and *free notes* under `src.`, `qc.` and `tmp.`. Any other key is refused (`EXTRA_KEY_UNKNOWN`), so a typo cannot hide a label. The database repeats the key shape and the 4 KB limit as checks.
4. **What travels with a copy.** Registered labels are copied with a question (M13 copy engine, 14h); flags, `src.*`, `qc.*` and `tmp.*` never are.
5. **Who.** Admins and the Owner (and a platform admin acting in the coaching) may read and change extras. Faculty may not, for now; the web shows flag chips to admins first.
6. **A blocking flag stops Submit and Publish** through the finding `OPEN_BLOCKING_FLAG` (added with the filters, slice 14c part 2).

## Consequences
- A million rows for the first dataset is small for PostgreSQL; filters use an index on `(organization_id, key)` and, later, a text index on the value.
- Labels are not versioned: only the audit trail keeps the history. If a label ever must be frozen with an approval, it moves into the revision by a new ADR.
- A key added to the registry later needs no migration; a change of a label's type needs a data fix first.
