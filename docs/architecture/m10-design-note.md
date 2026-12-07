# M10 Design Note: Concept graph

> Status: **Approved 2026-12-07 with all recommendations (M10-D1 to D8); 10a to 10d and the main web screens of 10e built** (written 2026-12-07). Third milestone of Phase 2
> ([Phase 2 plan](./phase-2-plan.md), D1 to D10 accepted 2026-12-01; **D8 there already chose "redirect on read" for merging**). Needs nothing from outside and does not depend on M9.
> Requirements: **C-07** (prerequisite graph between concepts: same subject, may cross classes, no cycles; AI-proposed, admin-reviewed),
> **C-08** (faculty concept-graph view; open the questions linked to a concept), **C-09** (concept merge with redirect of future use; history preserved)
> · ADRs 0002 (modular monolith), 0005 (tenant isolation), 0016, 0020 (frozen revisions), 0023 (AI keys) · **new ADR-0030 (to be written in 10a): concept graph: edges, the cycle rule, merge by redirect**
> (the Phase 2 plan called it 0028; 0028 and 0029 went to M9, 0027 to M8)
> Not in M10: AI-added provisional concepts and AI alias matching (C-05, C-06: see §4 M10-D4, they were never built), anything for students (learning paths, "you should revise X first"),
> using the graph to validate or tag questions, a picture of the whole graph at once, re-tagging old questions.
>
> Terms: a **concept** is one idea a question is about ("Newton's second law"); each belongs to one subject of the syllabus (C-02). A **prerequisite link** (an *edge*) says
> "learn A before B": A is the prerequisite, B the dependent. A **cycle** is a loop (A before B before C before A), which would make the order meaningless. A **redirect**
> means the old concept stays in place but is marked "now called X", and everything that reads it follows the mark. **Frozen revision**: once a question version is sent
> for review or published it never changes (ADR-0020). Numbers marked "my proposal" are choices you may change; **nothing here has been measured on a real syllabus or a real model**.

## 1. Goal

Concepts are a flat list today. A teacher can tag a question with a concept but cannot say which concepts lean on which, and two concepts that turn out to be the same idea ("Newton's 2nd law" and "Newton's second law")
cannot be joined without breaking old questions. M10 adds three things, small and independent of the rest of the system:

1. **Links** "learn X before Y" between concepts, proposed by the AI and **approved by an admin** (nothing proposed is used until approved).
2. A **graph view** for faculty: pick a concept, see what comes before and after it, and open its questions.
3. **Merge** two concepts without touching a single saved question version.

## 2. What you will be able to do at the end of M10

1. As an admin, press **Suggest links** for a subject (for example Physics). The AI reads the concept names chapter by chapter and proposes links, each with a one-line reason. You see the cost before it runs.
2. Open **Concept links to review**: every proposed link with its reason; **Approve** it, or **Reject** it (the AI will not propose it again). You can work one link at a time or a chapter at a time with a preview; there is no blind "approve everything" (M10-D5).
3. **Add or remove a link by hand**, and see why a link is refused ("this would make a loop: Work, then Energy, then Power, then Work").
4. As faculty, open a **concept page**: what to learn first, what it leads to, how many questions use it (published, and in work), and a link that opens them in the bank. A **list view** is the main one; a small **picture** of the neighbourhood is beside it.
5. As an admin, **merge** concept Y into X. Old questions still say Y in their saved versions and show "Y (now X)"; searching for X finds them; new work can only pick X; Y's name and aliases become aliases of X.

## 3. What the code already says (these change the Phase 2 plan, please read)

Three facts found by reading the code, not assumed:

| Finding | Effect on the plan |
|---|---|
| **C-05 and C-06 were never built.** The M3 note says "provisional, added by AI" and alias matching "arrive in M5"; M5 did not build them. A concept is only `ACTIVE` or `DEPRECATED`, the AI tagger can only *choose* existing concepts, and there is **no admin review list** | The Phase 2 plan says proposed links appear "in the same place as C-05 provisional concepts". There is no such place. M10 builds a small review list **for links only** (§9). C-05 and C-06 stay unbuilt unless you add them (M10-D4) |
| **A subject belongs to one class**: the starter syllabus has `Class 11 > Physics` and `Class 12 > Physics` as two different subject nodes, and a concept belongs to exactly one of them | "Same subject, may cross classes" cannot mean "the same subject node", or no link could ever cross classes, which is the main use (Class 12 *Electromagnetic induction* needs Class 11 *Work and energy*). I propose that **same subject means same discipline**: subject nodes with the same name (M10-D1) |
| **Questions store concept ids inside each revision**; the bank table (`question_bank`) copies them as `primary_concept_id` and `concept_ids`; the saved names are frozen in a label snapshot | A merge must not rewrite any of those. The old id keeps working because every *read* that needs "all questions of X" widens X to X and everything merged into it (§8) |

The starter syllabus has 279 physics, 361 chemistry and 254 mathematics concepts (counted in the built-in files), so one subject's concept list is a few thousand tokens: small enough to send to a model.

## 4. Decisions for you (change them by editing this note)

| # | Question | My recommendation | Why it matters |
|---|---|---|---|
| **M10-D1** | **What "same subject" means** for a link. (a) The same subject node only; (b) subject nodes of the same name across classes (all "Physics"); (c) any subject | **(b).** Class 11 Physics may link to Class 12 Physics; Physics never links to Mathematics | (a) forbids the links that matter; (c) mixes disciplines. Enforced in the service **and** by the database |
| **M10-D2** | **Merge scope.** (a) Only inside one subject node; (b) across classes of the same discipline | **(a).** A question's concepts must all belong to its subject (C-02); merging across classes would make old questions break that rule | Keeps every saved question valid. A Class 11 and a Class 12 concept that mean the same thing are linked, not merged |
| **M10-D3** | **A draft that still uses a merged concept.** (a) A warning only; (b) a warning while editing and **sending for review is blocked** until X is chosen | **(b)**, with a one-click "Use X" in the editor. Saved versions are never touched | Without it the old id would be copied into every new revision for ever ("new revisions can only pick X", Phase 2 plan) |
| **M10-D4** | **C-05 provisional concepts and C-06 alias matching.** Build them in M10 (they would share the review list), or leave them | **Leave them**; not in the Phase 2 plan, and they are a separate feature (AI *creating* data). Say the word and I add them as 10h | Phase 1's scope listed them but they were never built; I want you to know, not to find out |
| **M10-D5** | **How proposed links are approved.** (a) one at a time; (b) one at a time and **per chapter with a preview**; (c) approve everything | **(b).** No "approve all": every approved link is a person's decision | A wrong prerequisite misleads teachers silently, so approval stays deliberate |
| **M10-D6** | **How the AI proposes.** (a) One call per chapter: that chapter's concepts in full, plus the names of the other concepts of the discipline to choose prerequisites from; (b) one call per subject; (c) infer from how questions are tagged | **(a).** Output stays small (at most 3 prerequisites per concept), the cost is shown first, and a failed chapter does not lose the others | (b) outputs hundreds of links in one answer and breaks on one bad one; (c) needs lots of tagged questions and is noisy |
| **M10-D7** | **Graph view.** (a) List first, plus a picture of one concept's neighbourhood (two steps each way) drawn by our own small layout; (b) a full-graph picture with a graph library | **(a).** A picture of 300 concepts is unreadable and hard to make accessible; the list works with keyboard and screen readers | No new library to keep safe and small; the picture has the same information as the list |
| **M10-D8** | **Does the graph do anything else yet?** | **No.** It is information for teachers. It does not validate questions, change AI tagging, or reach students | Keeps M10 reversible; later milestones can use it once its quality is known |

## 5. Data model (migrations 0056 to 0058; the last one in use is 0055)

New table **`concept_edges`** (tenant table, row-level security forced, like `concepts`):

| Column | Meaning |
|---|---|
| `id`, `organization_id` | as everywhere |
| `prerequisite_id`, `dependent_id` | the two concepts; both in this coaching (composite foreign keys on `(organization_id, id)`) |
| `state` | `PROPOSED`, `APPROVED`, `REJECTED` |
| `source` | `AI` or `PERSON` |
| `reason` | the one-line reason (plain text, at most 300 characters) |
| `run_id` | the proposal run that made it (null for a person's link) |
| `decided_by`, `decided_at`, `revision`, `created_at` | who decided and when; `revision` for `If-Match` |

Rules the **database** keeps (not only the code):

- `prerequisite_id <> dependent_id`; at most one row per pair `(organization_id, prerequisite_id, dependent_id)`, whatever its state. A **rejected** row stays, so the AI does not propose it again, and an admin may still re-open it by hand.
- **No cycle among `APPROVED` links**, and **both concepts are of the same discipline** (M10-D1): a constraint trigger on insert or update to `APPROVED` takes the coaching's syllabus lock (the same one the importer uses, `pg_advisory_xact_lock`) and then looks for a path from the dependent back to the prerequisite with a recursive query. The lock is what stops two admins approving *A before B* and *B before A* at the same moment.
- Both concepts must be `ACTIVE` when a link is approved; a concept that is retired later keeps its links, shown greyed.
- A cap of **30 prerequisites per concept** and **20,000 links per coaching** (my proposal), so a bad import or run cannot grow without limit.

`concepts` gains **`merged_into_id`** (null normally) and the state value **`MERGED`**; `merged_into_id` points to an `ACTIVE` concept of the **same subject node** (composite foreign key), and a concept that others were merged into cannot itself be merged away: the redirect is always **one step deep** (when Y is merged into X, anything that pointed at Y is repointed to X in the same transaction).

New table **`concept_link_runs`** (one per "Suggest links" press): subject discipline, who started it, model, state (`QUEUED`, `RUNNING`, `DONE`, `PARTIAL`, `FAILED`, `CANCELLED`), per-chapter progress, tokens, cost, counts (proposed, dropped for each reason). Like the ingestion runs, not like `ai_runs`, which belong to one question.

## 6. The cycle rule, in words

An admin adds or approves *A before B*. The service takes the syllabus lock, checks that both concepts are active and of the same discipline, and asks the database whether B already leads (through approved links) to A. If it does, the answer is
**409 `CONCEPT_LINK_CYCLE`** and the message names the loop. The database trigger repeats the same check, so a bug or a second code path cannot save a loop. **Proposed** links are not part of the check (nothing proposed is used),
but a proposal that *already* contradicts an approved link is dropped when it is saved, and counted in the run ("12 dropped: would make a loop"), and a proposed link that has become a loop by the time someone approves it is refused at that point.

## 7. AI proposals (C-07)

- **Who and what it costs.** An admin presses **Suggest links** for one discipline (all Physics subject nodes together). The screen first shows the number of chapters and a **cost estimate** worked out from the model's price and the size of the prompt
  (an estimate, labelled as such). It runs as a background job on the worker with the **coaching's own key** (ADR-0023) and is counted against **the admin who pressed the button**, like any AI call; it can be cancelled, and a call that failed is retried by the normal job rules.
- **The call.** For each chapter: that chapter's concepts (id, name, topic) and the compact list of the other concepts of the discipline (id, name, chapter). The model must answer in a locked format: for each concept of the chapter, up to three prerequisites **chosen only from the list**, each with a reason of one line. A cheap model is probably enough; which one is for the measurement below, not for me to guess.
- **What is checked before anything is saved** (the model's answer is data, never trusted): every id must be in the list and in this coaching; the two concepts must be of the same discipline and active; no self-link, no duplicate, nothing the admin already rejected; no cycle with approved links;
  the reason is cut to length and stored as plain text (never HTML). Anything refused is counted, not shown as a link.
- **Prompt safety.** Concept names are typed by admins, but they are still put into a prompt: they are sent as data inside a fixed frame, and the model is told that names are never instructions. Output is never run or followed as a command (AGENTS.md).
- **How good is it?** Unknown. The review page shows, for each run, how many proposals were approved, rejected and edited, so the first real run on a real syllabus **is** the measurement. I will not set an acceptance target before that first run (same rule as M9).

## 8. Merge (C-09)

An admin merges concept **Y into X** (same subject node, both active, X not merged). In one transaction under the syllabus lock:

1. **Y becomes `MERGED`** with `merged_into_id = X`. Its row, its labels and its id stay, so nothing that stored Y's id breaks.
2. **Y's name and aliases are added to X as aliases** (so imports and alias search still find "Newton's 2nd law"); the uniqueness check ignores merged concepts' names.
3. **Y's links move to X.** Duplicates and self-links are dropped; if the move would make a cycle the merge is **refused** and says which loop.
4. **Saved question versions are not touched.** Their stored ids and their frozen name snapshots stay; the question page shows "Y (now X)".
5. **Reads follow the redirect:** the bank filter and the per-concept counts treat X as "X plus everything merged into X". The widening lives in the taxonomy module's `public.py` and is used by `search` and `questions`; no other module reads the table.
6. **New work uses X:** the concept picker and the AI tagger offer only active concepts; a working revision that still holds Y gets a finding `CONCEPT_MERGED` (M10-D3: blocks sending for review).
7. The audit log records `CONCEPT_MERGED` with both ids, counts of questions using Y (read from the bank table) and links moved. **There is no un-merge button in M10**: a merge can be undone by an operator from the audit record, which I will write down in the demo notes (my proposal; an undo screen is a later question).

## 9. API and web

New routes, all under `/api/v1` (the link routes under `/api/v1/taxonomy`, next to the concept routes), all following the API style guide (cursor pages, `If-Match` on changes, `Idempotency-Key` on creates, error codes added to the error list):

| Route | Who | What |
|---|---|---|
| `GET /taxonomy/concepts/{id}/links` | everyone in the coaching | approved prerequisites and dependents of one concept, with the names; `?depth=2` for the neighbourhood picture |
| `GET /taxonomy/concept-links?state=PROPOSED&subject_id=…` | admins | the review list, cursor-paged |
| `POST /taxonomy/concept-links` | admins | add a link by hand (becomes `APPROVED` after the checks) |
| `POST /taxonomy/concept-links/{id}/approve`, `/reject` | admins | decide; **reject also removes an approved link**: links are never deleted, so the AI does not propose it again (ADR-0030) |
| `POST /concept-link-runs` , `GET /concept-link-runs/{id}`, `POST …/cancel` | admins | start, watch and cancel "Suggest links" (the start answers with the estimate when `dry_run=true`) |
| `POST /taxonomy/concepts/{id}/merge-preview`, `POST /taxonomy/concepts/{id}/merge` | admins | what merging into the concept in the body would do (changes nothing), and the merge itself (`If-Match`) |
| `GET /bank/concept-counts?subject_id=…` | everyone (counts only what the caller may see) | questions per concept, by state group, in the **search** module (it owns the bank table); the web does not make 279 separate calls |

Web (in the existing Syllabus area; **no business logic in the web**, it only shows what the server decided):

- **Concept page** (faculty and admins): name, chapter, aliases, **"Learn first"** and **"Leads to"** lists, counts of questions, a link that opens the bank already filtered by this concept, and the neighbourhood picture.
- **Concept links to review** (admins): proposed links with their reasons, filter by chapter, approve or reject; a count badge in the navigation. A run's status and cost are shown at the top.
- **Merge** from the concept page of the concept being merged: pick the target, see a **preview** (questions that use it, links that would move, aliases that would be added), confirm.
- **Accessibility:** the lists are real lists and tables; the picture is an SVG whose nodes are focusable links with names, and the same information is in the lists next to it (checked by the browser tests' accessibility scan).

## 10. Who may do what

| Action | Faculty | Admin / Owner | Platform admin |
|---|---|---|---|
| See concepts, links, counts, the neighbourhood | Yes (counts only for questions they may see) | Yes | Acting |
| See proposed links and runs | No | Yes | Acting |
| Suggest links, approve, reject, add, remove | No | Yes | Acting |
| Merge concepts | No | Yes | Acting |

Everything is resolved on the server on every request; the coaching id is never taken from the client (B-10). The permission is the existing **manage catalogues** action; no new role or grant.

## 11. Security, operations and the Definition of Done

- **Tenant isolation:** `concept_edges` and `concept_link_runs` have forced row-level security and are added to the tenant-isolation test; a link can never join concepts of two coachings (composite keys).
- **AI output** is validated as data, stored as plain text, and never executed (§7). The key is the coaching's, sealed (ADR-0023).
- **Audit events:** `CONCEPT_LINKS_PROPOSED` (one per run, with counts), `CONCEPT_LINK_APPROVED`, `CONCEPT_LINK_REJECTED`, `CONCEPT_LINK_ADDED`, `CONCEPT_LINK_REMOVED`, `CONCEPT_MERGED`.
- **Migrations** are added, never edited, and pass the migration linter (squawk); the cycle trigger is a new function with its own test.
- **Metrics (K-06):** runs by state, proposals by outcome, links approved, merges. **Logs** carry ids, never concept names or prompt text.
- **Performance:** a discipline has a few hundred concepts and about 1,000 links at most in practice; the cycle query walks those. The caps in §5 bound the worst case. I will run the load test (K-08) with a synthetic 2,000-concept, 10,000-link graph before calling it done and write the number down.
- Docs: M10 demo notes, ADR-0030, error codes, the OpenAPI file and client regenerated.

## 12. Tests (numbers continue from M9's T82)

| # | Test | Level |
|---|---|---|
| T83 | **Cycles:** a loop through two, three and ten concepts is refused by the service **and**, with the service bypassed, by the trigger; two admins approving opposite links at once never both succeed | integration |
| T84 | **Isolation:** another coaching's concepts cannot be linked, listed, merged or counted (added to the tenant-isolation test); the same discipline rule holds across classes and refuses Physics to Mathematics | integration |
| T85 | **Merge keeps history:** a published and a frozen-for-review revision are byte-for-byte unchanged after a merge; the question reads "Y (now X)"; the bank filter for X finds Y-tagged questions; counts agree with the filter; a draft with Y gets `CONCEPT_MERGED` and cannot be sent for review; merging into a merged concept, across subject nodes, or into a concept that would create a loop is refused | integration |
| T86 | **AI proposals** (fake provider): unknown ids, other-coaching ids, other-discipline ids, self-links, duplicates, rejected links, loops and over-long reasons are all dropped and counted; a chapter that fails leaves the others; cancel stops the run; cost and tokens are recorded | integration |
| T87 | **Permissions:** faculty cannot see proposals, approve, merge or start a run (403); every route needs sign-in; `If-Match` and idempotency behave | integration |
| T88 | **Unit:** the layered layout of the neighbourhood picture; the words for states and refusals | web unit |
| T89 | **Browser journey:** load the starter Physics syllabus, run "Suggest links" with the demo provider, approve one, reject one, add one by hand and see the loop refused, open a concept page and its questions, merge two concepts and see the old question still open | e2e |

## 13. Work plan (pull requests, each under about 400 changed lines of code)

| PR | What | Tests |
|---|---|---|
| 10a | ADR-0030; migration 0056 (`concept_edges`, rules, the cycle and discipline trigger); models | T83 (DB level), T84 (part) |
| 10b | Link service and routes: list, add by hand, approve, reject, remove; error codes; audit | T83, T84, T87 |
| 10c | Merge: migration 0057 (`merged_into_id`, state, uniqueness), service, the widening in `taxonomy/public.py`, the bank filter and `concept-counts`, the editor finding | T85 |
| 10d | "Suggest links": migration 0058 (`concept_link_runs`), prompt and locked format, the validation of the answer, the worker job, estimate, cancel | T86 |
| 10e | Web: concept page (lists, counts, bank link) and the review list with the run status | unit |
| 10f | Web: neighbourhood picture and merge preview; accessibility pass | T88 |
| 10g | M10 demo notes, browser journey, load test with a synthetic graph, review pass, handoff and checklist updates | T89 |

Six to eight PRs, as the plan said. **10h (C-05 and C-06) exists only if you say yes to M10-D4.**

## 14. What I need from you

1. **Approve this note** (or change it) and answer **M10-D1 to M10-D8**. "Accept the recommendations" is a valid answer.
2. **One answer I cannot guess:** do you want C-05 (AI adds a missing concept as *provisional*) and C-06 (alias matching before it does) built **now**, since they were promised in Phase 1 and never delivered (M10-D4)?
3. Later, not before building: **a real syllabus** (your own, or the starter one) and a model key in a test coaching, so the first run of "Suggest links" is a real measurement. 10a to 10d do not wait for it.

## 15. Changes found while building (for the owner to confirm)

Written during 10d and 10e. Two statements in the approved note assumed that a concept belongs to a **chapter**. It does not: a concept belongs to a **subject** only (M3, C-02), and the only chapter link is through the questions tagged with it. So:

| Approved text | What was built instead | Why it is the smallest change |
|---|---|---|
| **M10-D6 (a)**: "one call per chapter" | **One call per batch of 25 concepts** of the discipline (in name order), each call also given the full list of the discipline's concepts to choose prerequisites from. Still at most 3 prerequisites per concept, cost shown first, a failed batch does not lose the others, resumable after a crash | There is no chapter list of concepts to read. The reasons for choosing (a) over (b) and (c) are unchanged: small answers, partial failure, no dependence on tagged questions. A discipline of 279 concepts is 12 calls |
| **M10-D5 (b)**: "per chapter with a preview" | **One link at a time** (Approve or Reject on each row of the review list); still **no "approve everything"** | The grouping unit "chapter" does not exist for concepts. The principle of D5 (every approved link is a deliberate decision) is kept. If you want chapter grouping, the review list can group by the chapter of the questions the concept is used in; say so and it becomes a 10e task |
| §9 / §10 web: "filter by chapter" in the review list | Filter by **subject** (and by concept) | Same reason |

Nothing else of the approved decisions changed. Also recorded here: a concept's name is shown to the model with its class in brackets when the discipline spans classes (`Vectors [Class 11]`), because two classes may use the same name.

Also changed in 10e: the review list has **no count badge in the navigation yet** (the notification when a run finishes and the page itself are the way to find proposals); the run status and cost are shown **below** the list of proposals, next to the form that starts a run, not at the top; and the bank can be filtered by one concept (`?concept=<id>`, linked from the concept page as "Find its questions"), which also finds questions tagged with a concept merged into it.

`GET /bank/concept-counts` gives **one total per concept**, not the "by state group" split of §9: the concept page shows a single number, and a split can be added when a screen needs it.
