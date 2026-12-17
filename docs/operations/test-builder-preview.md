# Test Builder preview (J-01)

This feature branch advances J-01 ahead of the older phase plan. It is a local/staging
preview, not a production release or a change to the remaining roadmap.

## Apply the patch to an existing checkout

On a fresh work branch based on `6f2e1b9`, run `git apply --check /path/to/test-builder.patch`,
then `git apply /path/to/test-builder.patch`. If you instead use the extracted source tree,
you do not need to apply the patch.

## Try it locally

1. Start the source tree with the usual `cp .env.example .env` and
   `docker compose up --build`. On an existing local environment, restart with
   `docker compose up --build -d` to apply the migration. Use a disposable development
   database or staging copy first; do not point this preview at production.
2. Sign in to a coaching with published questions and open **Test Builder**.
3. Create a paper. You can add your own sections or start from **JEE Main Physics**
   (20 single-correct and 5 numerical). Review the instructions and marking policy.
4. Find published questions by text, subject, chapter, topic, concept, exam and year,
   previous-year status, difficulty, format, language, or solution availability; add them in order or pick from the current page
   with a seed. Reorder or remove questions and set a target for each section. If using exact
   difficulty quotas (levels 1–10), fill in only the levels wanted; the quota sum must equal
   the section target when there is one. Save partial drafts as needed, but publish only when
   the chosen questions match the distribution.
5. Save the draft. A user with the publish grant (or a coaching admin/owner) can
   publish it. Open its version and select Student paper, Answer key, or Worked
   solutions. Choose **Print / Save as PDF**. Share the resulting student PDF,
   not the authenticated print page, which can switch to teacher layouts. Click
   **Download Word (.docx)** for an editable copy of the selected layout. Embedded diagrams
   travel with the document. Unsupported equation structures appear in the Word file as
   clearly labeled editable LaTeX; use the PDF print view when you need their rendered form.
6. Edit and publish a second version. Version 1 keeps its original ordering,
   question content, passage revisions, marks and hash.

## Design and boundaries

- The existing bank API supplies search and filter counts. The publish endpoint
  independently verifies every selected master against the active coaching and the
  current, unarchived published revision. A bank change after save is refused, not
  silently substituted. The draft's revision is required via `If-Match`.
- Owners, admins and users with the edit-others grant can open coaching drafts;
  other faculty can open only their own. The publish grant is separate. Database
  tables enforce coaching row-level security. The application role cannot update
  or delete saved versions.
- Seeded picking is scoped to the displayed bank page; the immutable snapshot
  is the final selection record. It is not a global random blueprint solver.
- Variant policies use explicit variant and translation ancestry. They do not infer
  conceptual duplicates across unrelated questions. Counts show the filtered published
  bank, not a guarantee that every result fits the current question family policy.
- Section count, format, and optional difficulty-distribution rules are enforced. Automatic
  balancing and student delivery are not included. Bank counts are source-filter counts, not a
  guarantee that quota, duplicate, or family rules can all be satisfied together.
  No integrations, provider calls, production rollout or QBG changes are part of this build.
- The migration follows base commit `6f2e1b9` (head `0062`). If the separate embedding
  migration lands first, reconcile the migration head during integration, then rehearse it
  on staging. Never edit an already-applied migration.

## Checks

- `cd services/api && uv run pytest tests/unit/test_paper_builder.py`
- With disposable PostgreSQL: `uv run pytest tests/integration/test_papers.py tests/integration/test_every_tenant_table_is_isolated.py`
- `pnpm --filter @qbank/web test`
- `pnpm --filter @qbank/e2e e2e tests/test-builder.spec.ts` against a running local stack.

### Preview verification

The dedicated feature and role tests were run against disposable PostgreSQL 16.
The Chromium smoke test covered creating a paper, selecting a published question,
saving, publishing, and confirming that the student layout hides the worked solution.
The web test suite, production web build, type checks, generated API contract and
migration safety linter were also run. A wider backend trial was not fully green:
provider/OIDC, metrics and tracing failures also reproduced on the unmodified base
in this environment. This isn't a production sign-off.


### Word and difficulty verification

`pytest tests/unit/test_paper_word.py tests/unit/test_paper_builder.py` verifies editable
equations, diagram deduplication, answer and solution isolation from student output, and exact quotas.
`tests/integration/test_papers.py` checks Word access controls and historical exports against a
migrated database. `apps/e2e/tests/test-builder.spec.ts` also exercises a rejected quota,
a successful publish, and the browser download.
