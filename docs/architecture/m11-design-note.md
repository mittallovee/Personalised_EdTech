# M11 Design Note: Find similar and variants

> Status: **Approved by the owner on 2026-12-12, with all the recommendations (M11-D1 to D10). Built: 11a to 11j: the demo notes ([m11-demo.md](../operations/m11-demo.md)) and the browser journey (T99, with the demo provider).** (written 2026-12-08). Fourth milestone of Phase 2
> ([Phase 2 plan](./phase-2-plan.md), D1 to D10 accepted 2026-12-01; **D3 there: keep the `t4g.small` server until M11 measures; D4: the coaching's own key, a smaller embedding, exact search first**).
> Requirements: **F-04** (semantic "find similar" search, P2), **H-11** (AI variant generation: count, mixed target type and difficulty, instructions, keeps the primary concept, P2)
> · ADRs 0002 (modular monolith), 0004 and 0008 (they already planned pgvector for Phase 2), 0005 (tenant isolation), 0020 (frozen revisions), 0023 (AI keys)
> · **new ADR-0031 (to be written in 11a): embeddings: pgvector, the embedding operation, size, tenant rules** (reserved in the Phase 2 plan)
> Not in M11: searching by typing a sentence and finding questions by its meaning (M11-D6 explains why), an approximate-search index (only if measured to be needed, M11-D3), using "similar" to block or merge
> questions, similar *concepts*, anything for students, a bigger variant tool (picking concepts, uploading pictures, generating diagrams: that is M12).
>
> Terms: an **embedding** is a list of numbers (here 768) that a model computes from a text so that texts with similar meaning get lists that are close together; "find similar" means
> "find the questions whose list is closest to this one". **pgvector** is a free PostgreSQL extension that stores such lists and measures closeness. **Half precision** means each number takes
> 2 bytes instead of 4 (slightly less exact, half the size). **Exact search** compares the question with every candidate (simple, always right); an **index** (HNSW) skips most of them to be faster, but
> may miss a close one. A **variant** is a new question that tests the same idea as an existing one (other numbers, other wording, another type, another difficulty). **Frozen revision**: once a version is sent
> for review or published it never changes (ADR-0020). Numbers marked "my proposal" are choices you may change; **nothing here has been measured with a real model or a real bank**.

## 1. Goal

Today a teacher can find questions by words (and typos) and the system warns about copies that look the same on the page. Two things are missing:

1. **"Find similar".** From any question: "show me other questions about the same thing", even when the words differ ("A block slides down a smooth incline" versus "A box moves down a frictionless slope").
   It helps to avoid writing what already exists, and to find questions to compare or replace.
2. **Variants.** From a good question: "make me up to 10 more like this", each one a **new draft question** with its own code, linked to the source, that goes through the normal review. Nothing is published by the AI.

Both reuse what exists: the AI operations, the coaching's own keys, the cost shown first, the ledger and budgets, the translation link, the question review workflow, the bank filters and their visibility rule.

## 2. What you will be able to do at the end of M11

1. An admin picks an **embedding model** (for example OpenAI `text-embedding-3-small`) under the AI settings and switches **Find similar** on. The screen shows the cost of embedding the current bank *before* it starts ("about 12,400 questions, at most US$0.30") and the progress after ("9,100 of 12,400 ready"). New and edited questions are picked up automatically in the background.
2. On any question page and in the bank, press **Find similar**: up to 20 questions of your coaching that you may read, closest first, each with a short preview, its code and state, and a plain word for how close it is ("very close", "close", "related"). It is **evidence for a person**, never a decision: it does not block, merge or delete anything.
3. The existing **duplicate check** (same text, near-same text) is unchanged and still the thing that gates QC. Find similar is a separate list next to it.
4. On a question, press **Make variants**: choose how many (1 to 10), optionally how they differ (type, difficulty, in groups, for example "3 numerical at difficulty 4, 2 multiple choice at difficulty 2"), and write one instruction ("use different units", at most 500 characters). You see the **cost first**, press Start, and when it is done you see each proposed variant beside the source. Tick the ones you want and **Create drafts**; each becomes a draft question of yours, linked "variant of <source, version N>", with the source's primary concept. The others are discarded.
5. The source question shows **"Variants"** (a list of the questions made from it) and a variant shows **"Variant of Q-123, version 4"**, and a notice if the source has since published a newer version (the same notice translations have).

## 3. What the code already says (these shape the plan, please read)

| Finding | Effect on the plan |
|---|---|
| **There is no embedding call anywhere.** The `AIProvider` interface has `list_models` and `generate_structured` only; the OpenAI adapter's model list even **filters embedding models out** | A second, small interface `Embedder` (`embed(texts, model, dimensions)`) next to `AIProvider`, implemented by the providers that offer embeddings. Embedding models are listed in the catalogue with a **kind** (M11-D2) |
| **The model catalogue and operation settings have fixed lists.** `ai_operation_settings.operation` and `ai_runs.operation` are `CHECK (… IN ('TAG','TRANSLATE','SOLVE','VERIFY'))`; `ai_models` has `supports_json` etc. but no notion of "this model embeds" | A migration widens both checks (`EMBED`, `VARIANTS`) and adds `ai_models.kind`. Existing rows are untouched |
| **`question_links.kind` allows only `'TRANSLATION'`** (check constraint, migration 0041); the row has a required `language`; `target_master_id` is unique, so a question has **at most one source** | A migration widens the check to include `'VARIANT'`. A variant's `language` is its own language. One source per question stays true for variants (the variant is a *new* question, so it has exactly one source). A **translation of a variant** would need a second link: not supported in M11 (the translation of a variant is made from the variant, which is itself a normal question) |
| **The bank already has everything a neighbour search must respect.** `bank_index` (one row per question: state, privacy, archived, concepts, text) and `_conditions`, the visibility rule that decides what a given person may see | "Find similar" joins the embeddings to `bank_index` and applies **the same `_conditions`**, so a private draft is never offered to someone who may not open it (the rule the duplicates finder already follows) |
| **Duplicates are found by trigram text similarity** (`NEAR_SIMILARITY = 0.75`, tuned on 20-odd made-up pairs) | Not replaced. Meaning-similarity has its **own** thresholds and its own labelled sample, and **none of it is measured on real questions** (§12) |
| **Translations are created by `create_translation`**: reads the source with `read_for_ai`, refuses if the revision moved (`OUT_OF_DATE`), calls `create_question`, then `add_link`, and writes an audit event | Variants use the same pattern in a new function `create_variant` in the questions module's AI-facing file; the AI module never touches question tables (`public.py` only) |
| **Metered calls exist** (`reserve_call` → `make_call` → `settle_call` / `release_reservation`) and budgets are per person | The embedding and variant calls go through the same metering; who is charged for **background** embedding is a decision (M11-D5) |
| **The server database is a 2 GB-class machine** (`t4g.small`); Postgres 17 locally and on RDS | pgvector must exist on RDS PostgreSQL 17 in us-east-1, where the app runs,. **I check this in the first hour of 11a** and tell you before writing more (§13, "if pgvector is missing") |

## 4. Decisions for you (change them by editing this note)

| # | Question | My recommendation | Why it matters |
|---|---|---|---|
| **M11-D1** | **Size and storage of an embedding.** (a) 1,536 numbers, 4 bytes each (about 6 KB a question); (b) **768 numbers in half precision** (`halfvec(768)`, about 1.5 KB); (c) 256 numbers | **(b).** About 150 MB per 100,000 questions plus overhead; OpenAI and Google models can return 768 numbers directly (they are trained to be cut short), so we ask for 768 rather than cutting ourselves | (a) would not fit comfortably in the small disk and memory (Phase 2 plan, D4); (c) loses too much to trust. The size is stored with every vector, so changing it later means re-embedding, never guessing |
| **M11-D2** | **Which provider embeds, and whose key.** (a) the coaching's own key and any provider that offers embeddings; (b) one platform key for everybody | **(a)**, as ADR-0023 says for every AI call. From my knowledge (to be checked in 11a against the providers' documents): **OpenAI** (`text-embedding-3-small`, can return 768 numbers) and **Google** (`gemini-embedding-001`, can return 768) offer embeddings; **Anthropic does not**; OpenRouter is not used for embeddings in M11. A coaching with only an Anthropic key sees a plain message: "Find similar needs an OpenAI or Google key; add one under AI keys" | (b) would make the platform pay for and see every coaching's questions. The catalogue gets a **kind** (`CHAT` or `EMBEDDING`) so the chooser only offers embedding models for this setting and never offers an embedding model for tagging |
| **M11-D3** | **Exact search or an index.** (a) exact only for now; (b) HNSW index from the start | **(a).** Exact search over a coaching's 768-number half-precision vectors (50,000 questions is about 77 MB to read) is expected to take tens to a few hundred milliseconds; **I will measure it** with a synthetic bank of 50,000 and 100,000 made-up vectors in 11c and write the number down. Add an index only if the measured number is too slow, as a separate small change with its own ADR note | An index is approximate (it can miss a close question) and, combined with per-coaching row-level security, needs care to not return too few results. Not worth it before it is needed |
| **M11-D4** | **What text is embedded.** (a) stem and options (what the duplicate check compares); (b) also the solution; (c) also labels (concept names, chapter) | **(a), with the question's own stem and option text only.** Equations as their written form. No solution (it is long and moves the meaning towards the method), no labels (similarity of tags is what the bank filters are for). At most 2,000 characters sent (cut at a word); the cut is noted in the row | Smaller and cheaper; "find the same question" is the use. One text per question means a question is one row. (b) can be added later by re-embedding |
| **M11-D5** | **Who pays for background embedding**, since budgets are per person. (a) the admin who switched Find similar on; (b) the person whose save triggered it; (c) a separate coaching-wide embedding cap | **(a) with (c)'s guard:** embedding is charged to the admin who switched the feature on (their ledger rows say "embedding"), and there is **one monthly cap for embedding in the coaching** (my proposal: US$5, the admin may change it); when the cap or that admin's budget is reached, new questions wait ("not searchable by meaning yet", shown on the question) and nothing else breaks | Embedding is cheap (about US$0.02 per million tokens for the small OpenAI model, so the whole of a 100,000-question bank is roughly US$0.40 at 200 tokens each; **a price I have not verified, the screen shows the provider's own price from the model list or the admin's overlay**), but it runs unattended, so it needs a visible owner and a ceiling |
| **M11-D6** | **What "find similar" starts from.** (a) a question; (b) a question **and** typed text ("search by meaning") | **(a) only.** The spec says "find similar", and a typed query needs a provider call per search (cost, delay, the typed text leaves the server) that the text search does not. If you want (b), it is a small add-on (11i): one call per press, never per keystroke, charged to the person | Keeps M11 small and every search free and instant |
| **M11-D7** | **How closeness is shown.** (a) a percent; (b) three plain words | **(b)**: "very close", "close", "related", from cut-offs I set on a small labelled sample and **have not measured with a real model** (the first real run is the real measurement). Ranking is by the exact distance; the words only label it. The distance number is available for an admin in the API, not in the screen | A percent from a model looks more precise than it is, and teachers will argue with "63%" |
| **M11-D8** | **Which questions are embedded and found.** (a) everything not archived, including private drafts; (b) published and submitted only | **(a).** Private drafts are **embedded** (so the author's own "find similar" on a draft works) but only **found by** people who may see them (the bank's visibility rule). Archived questions are not embedded (an archive removes the row) | Drafts are where "does this already exist?" matters most. Note: the draft's text goes to the embedding provider with the coaching's own key, exactly as AI tagging already does; the admin is told this on the switch-on screen |
| **M11-D9** | **How variants are asked.** (a) one request to the model for all N variants; (b) **one request per variant**, grouped under one "variant request" the person sees as one thing | **(b).** Each variant is validated alone, so one bad answer loses one variant, not ten; cost is N small requests, shown before starting (the lesson of M10: do not put many answers in one output). A request is at most 10 variants in total (plan, P-24), in groups of "how many, type, difficulty", one instruction text | (a) hits the output limit and loses everything on one bad answer |
| **M11-D10** | **What happens to a variant.** (a) it is created as a draft question immediately; (b) it is **proposed**, and a person creates drafts from the ones they tick | **(b)**, as translations are today ("nothing is created until a person applies"). Created drafts are the person's own, private until they submit, start at DRAFT, go through the normal review, and are **never published by the AI**. Their primary concept is the source's (if that concept was merged meanwhile, the redirect's target); other labels follow the same rule the translation uses (copied, then the usual checks show what is missing) | Keeps the bank free of unreviewed AI questions and the person responsible for each one that enters it |

## 5. Data model (migrations 0062 to 0064; 0061 is taken and 0058 is the current head)

**0062: operations, model kind, link kind (widening only).** Idempotent and lint-friendly: `NOT VALID` then `VALIDATE` in an `autocommit_block`, as in M10.

- `ai_operation_settings.operation` and `ai_runs.operation` allow `EMBED` and `VARIANTS` (the old check dropped and a wider one added; existing rows are valid under both).
- `ai_models` gains `kind text NOT NULL DEFAULT 'CHAT' CHECK (kind IN ('CHAT','EMBEDDING'))` and the admin's `overlay_kind`. (A `dimensions` column was planned; no provider's list says which sizes a model can return, so it is left out, see ADR-0031.) The model refresh sets `kind` from the provider's list (OpenAI: names with `embedding`; Google: models that support `embedContent`); an admin's overlay can correct it.
- `question_links.kind` allows `'VARIANT'`.

**0063 (built in 11b): `ai_embedding_settings`**, one row per coaching: on or off, the model, the monthly cap in US dollars and the admin charged. The two tables below therefore take 0064 and 0065.

**0064: the embeddings table** (and the extension). `CREATE EXTENSION IF NOT EXISTS vector` runs as the owner role (the same way `pg_trgm` was added in 0030). New tenant table **`question_embeddings`**, row-level security **forced**, a policy on `organization_id`, and the table is added to the tenant-isolation test:

| Column | Meaning |
|---|---|
| `organization_id`, `master_id` | primary key together; composite foreign key to `question_masters (organization_id, id)`, `ON DELETE CASCADE` (a deleted question loses its vector) |
| `text_hash` | SHA-256 of the exact text that was embedded; if it is unchanged after an edit, nothing is re-embedded and nothing is paid for |
| `model_ref` | the `ai_models.id` that made the vector; `model_id`, `dimensions` are copied in, so a vector is never compared with one of another model or size (the search filters on them) |
| `embedding` | `halfvec(768)` (a fixed size in 0063; a different size would be a new column in a later migration, by an ADR note) |
| `truncated` | whether the text was cut at the limit (M11-D4) |
| `embedded_at` | when |

**As built in 11c:** there is no `revision_id` column: the job reads the text from the bank row (the shown revision), and `text_hash` (of the model and the exact text sent) is what decides whether anything is due, so a revision id would add nothing. Migration 0064 also gives `ai_embedding_settings` two columns, `spent_period` and `spent_usd`, so the monthly cap (M11-D5) is checked under that row's lock: an estimate is added when a call is reserved and corrected to the real cost when it is settled. The job is `search.embed_question` (the table lives in the search module), queued by every bank write (`save_entry`) with the key "question and hash", so repeated saves of the same text queue one job and a changed text queues a new one.

**Measured in 11c (T95, made-up vectors, exact scan, no index; a developer machine, so expect the `t4g.small` server to be a few times slower):** 50,000 vectors take **83 MB** and a search **about 0.03 to 0.05 s**; 100,000 take **158 MB** and **about 0.05 to 0.06 s** (0.09 s with one CPU core). That supports M11-D3 (no index for now) and Phase 2 plan D3 (keep the server) until a real bank says otherwise.

There is **one row per question** (the bank's shown revision), not one per historical revision as the Phase 2 plan sketched: older revisions are never searched, and a row per revision would multiply the storage by the number of edits. If you prefer one per revision anyway, say so (it changes only this table and the cleanup).
**No vector index in M11** (M11-D3). Grants: the app role reads and writes (the worker role works through it); `qbank_ingest` has nothing.

**0065: variant requests** (the grouping of M11-D9). `variant_requests` (tenant table, forced RLS): `id`, `organization_id`, `source_master_id` (composite FK), `source_revision_id`, `source_version_number`, `requested_by`, `model_ref`, `instruction` (at most 500 characters, plain text), `groups` (JSON: list of `{count, question_type, difficulty}`; validated, total at most 10), `state` (`QUEUED`, `RUNNING`, `DONE`, `PARTIAL`, `FAILED`, `CANCELLED`), counts, token and cost totals, timestamps. Each variant is an `ai_runs` row (operation `VARIANTS`, with `variant_request_id` and `variant_index` as two new nullable columns, composite FK) holding the proposed content in `result`, as the translation run does; **applying** one calls `create_variant` and marks it `APPLIED`. Nothing in these tables is the only copy of a question: a created draft is an ordinary question.

## 6. Embedding the bank (F-04)

- **When.** `sync_bank` already runs on every change to a question, in the same transaction, and works out the text of the shown revision. After it, if the coaching has Find similar switched on, it queues one job `embed.question` (key = the question id, so many quick edits become one job). The **job**, not the save, calls the provider, so a provider outage never slows or fails a save: the question simply shows "not searchable by meaning yet" until its job succeeds (retried with backoff, as other jobs are).
- **What the job does.** Re-reads the question (never trusts the queued text), builds the text (M11-D4), takes its hash; if the stored row has the same hash, model and size, it stops. Otherwise it reserves the cost (M11-D5), asks the provider's `embed` for **768 numbers**, checks the answer (a list of exactly 768 finite numbers; anything else is a failed attempt and counted, the bad text is never logged), writes the row in the question's own coaching context (row-level security applies to the worker's write as well), and settles the cost.
- **Backfill.** Switching the feature on (or changing the model) queues **batches of 100 questions** as jobs, resumable, with a progress row ("9,100 of 12,400"), cancellable, and a **dry run that shows the cost first**. A command `qbank embed-backfill --organization … [--dry-run]` does the same for an operator, like `reindex-bank`.
- **As built in 11e:** the run is recorded on the settings row (migration **0065**: `backfill_run`, start, end and `backfill_problem`), not a separate progress table; progress is counted live (questions with text, not archived, against those with a vector from the chosen model). `POST /ai/embedding/backfill` defaults to `dry_run=true`; batches are the job `search.embed_backfill`, one provider call per 100 questions. A cap, a budget or a refusal stops the run and `GET /ai/embedding` shows why (`last_stop`). `DELETE /ai/embedding` works only while the switch is off (`EMBEDDING_STILL_ON`). The `qbank embed-backfill` command is **left out**: the admin button does the same, and the deployed server has no admin session to charge from the command line. The variant requests table therefore takes migration **0066**.
- **Changing the model** keeps the old vectors until the new ones exist (a question with only an old-model vector is searched against the old model's vectors only, which are never compared with new ones). The search says "N questions are still being prepared" while both exist.
- **Switching it off** stops the jobs; the vectors stay (and stay private to the coaching) until an admin presses **Delete embeddings**, which removes them.
- **What is never done:** the key is the coaching's, sealed (ADR-0023); the text is sent as data only; nothing from the provider's answer is stored except the numbers; **an error never contains the question text or the key**.

## 7. Find similar (F-04)

`GET /api/v1/bank/similar?master_id=…&limit=20` (default 10, at most 20), in the **search** module, which owns the bank table (it reads the vector table through the questions module's `public.py`, or the vector table lives in `search`; I put it in `search` because it is only a search index, see ADR-0031).

1. Resolve the coaching and the person on the server (never from the client). The caller must be able to read the question (the same check as opening it).
2. Take the question's vector (if it has none: answer `409 EMBEDDING_NOT_READY` with a plain sentence, or `409 FIND_SIMILAR_OFF` when the feature is off).
3. Find the closest by cosine distance among **the same coaching's vectors with the same model and size**, joined to `bank_index` with the bank's **visibility conditions** (not archived, not the question itself, private only if the person may see it), `ORDER BY distance, master_id LIMIT n`. Exact scan; a statement timeout like the duplicates finder (`SearchTimedOut` becomes the same friendly 503-style answer).
4. Answer: code, state, preview, language, type, difficulty and the **closeness word** (M11-D7). Also marks which of them are *already* an exact or near duplicate of the question (so the screen does not show them twice) and which are *variants of it or its source* (shown as such).

**As built in 11d:** the cut-offs are cosine distance below **0.10** for "very close" and below **0.25** for "close" (`search/similar.py`), first values from made-up examples, not measured with a real model. The answer also says `other_model` when the question's own vector was made by a model that is no longer the chosen one. Marking *variants* in the list waits for the variant links (11g).

It is **evidence only**. It cannot approve, reject, merge, archive or change anything; the duplicate decision flow is unchanged.

## 8. Variants (H-11)

**The request** (`POST /api/v1/questions/{id}/variant-requests`, `dry_run=true` returns the estimate): the source (the person must be able to read it and to create questions), a model (an enabled chat model that returns structured answers, as for translation), 1 to 10 variants in total as groups `{count, question_type?, difficulty?}` (omitted = like the source), one instruction text (at most 500 characters). Refused with plain sentences: more than 10, a type the question cannot become (for example a question with a picture asked to become a numerical one is allowed only if its content supports it, otherwise a clear message), a source that is not readable.

**Per variant (one request to the model each, M11-D9):** the model gets the source question (without its labels, as translation does) as data between markers, the groups' target for this variant, and the instruction text, also as data. The instruction **cannot** override the format or the rules; the system part says so, and the answer is checked as data anyway. What comes back is a whole question (`content_json`) which must:

1. have the **shape the question validator accepts** (the same `validate_content` the editor uses, no new errors), for its **own** type;
2. keep the **language** of the source (a variant does not translate);
3. not be **identical** to the source (same duplicate key is dropped and counted as "same as the source") nor, optionally, to an earlier variant of the same request;
4. carry **no labels from the model**: labels (class, subject, chapter, concept, exam, year, PYQ flag) are **copied from the source by the server** and the primary concept is kept (M11-D10). A model cannot attach a different concept, mark a variant as a past-year question, or give it a source of its own.

A variant that fails is dropped and counted by reason (like M10's "Not saved: …"); the others are kept. Each variant's cost is recorded in the ledger by its run id; the request shows the total.

**As built in 11f:** migration **0066** makes `variant_requests` and **`variant_items`** (one row per variant: target, state `PENDING`/`RUNNING`/`PROPOSED`/`DROPPED`/`FAILED`/`APPLIED`, reason, proposed content, cost, the ledger reservation) instead of `ai_runs` rows: a variant has no question revision of its own, and the request is what the person sees. The prompt is the module's own (`variants_prompt.py`, version `variants-v1`, like M10's "Suggest links"), not a prompt-library entry, so admins cannot edit it yet. Drop reasons: `NOT_JSON`, `WRONG_FORMAT`, `LANGUAGE_CHANGED`, `LABELS_FROM_MODEL`, `FAILS_CHECKS` (an error the source does not have), `SAME_AS_SOURCE`, `SAME_AS_ANOTHER`. A budget, key or model refusal stops the rest of the request (`error_code`); the requester is notified (`VARIANTS_PROPOSED`) when it ends. The job is `ai.variants`.

**Applying:** `POST /api/v1/variant-requests/{id}/apply` with the list of variant indexes the person ticked. For each: `create_variant` (read the source again; refuse with `OUT_OF_DATE` if the source revision the run read has changed, as translation does; `create_question` as the person; `add_link(kind VARIANT)` with the **source version number**; audit `QUESTION_VARIANT_LINKED`). Idempotent (`Idempotency-Key`; applying twice never creates twice). **Nothing is published, submitted or reviewed by this**: the new drafts sit in the person's own drafts. They are embedded and become findable like any question.

**As built in 11g:** `POST /variant-requests/{id}/apply` with `{"items": [1, 3]}` answers a status per variant (`APPLIED`, `OUT_OF_DATE`, `NEEDS_REVIEW`, `NOT_PROPOSED`) and the draft made; idempotency comes from the variant's own state (a kept variant returns the draft made the first time), so no `Idempotency-Key` is needed. `GET /questions/{id}/variants` lists the variants the caller may open, and a question read has `variant_of` (source, version, "source updated"), like `translation_of`. The link's language is the source's.

**Source read:** the source can be of any state the person may read. A variant is made from the source's **shown revision**, and the link names its **version number**, so "the source changed since" is worked out when read (the translation notice, reused). A variant whose source is **archived or deleted** keeps its link (the link is history).

## 9. API and web

New routes, all under `/api/v1`, following the API style guide (cursor pages, `If-Match` where something is changed, `Idempotency-Key` on creates, new error codes added to the error list):

| Route | Who | What |
|---|---|---|
| `GET /bank/similar?master_id=…&limit=` | anyone who may read the question | the neighbours (§7) |
| `GET /ai/embedding` , `PUT /ai/embedding` (`If-Match`) | admins | the switch, the model, the monthly cap, the counts ("ready", "waiting", "out of budget") |
| `POST /ai/embedding/backfill` (`dry_run=true` for the cost), `POST /ai/embedding/backfill/cancel`, `DELETE /ai/embedding` | admins | prepare the whole bank, stop, and delete all vectors |
| `POST /questions/{id}/variant-requests` (`dry_run`), `GET /variant-requests/{id}`, `POST /variant-requests/{id}/cancel`, `POST /variant-requests/{id}/apply` | people who may use AI and create questions | §8 |
| `GET /questions/{id}/variants` | anyone who may read the source | the questions made from it that the caller may see; the question page also shows "Variant of…" using the existing question read |

Web (the screens only show what the server decided; no logic in the web):

- **Question page:** a **Find similar** panel (list with the closeness words, each linking to its question; a clear sentence when it is off, not ready, or the model is missing), a **Make variants** panel (groups, instruction, **Check the cost**, **Start**, progress, then the proposed variants shown **beside the source** with checkboxes and **Create drafts**), a **Variants** list, and the "Variant of … (source updated)" line.
- **Bank list:** a **Find similar** action per row (opens the same list for that question).
- **AI settings:** a **Find similar** section: the model chooser (embedding models only, with the "needs an OpenAI or Google key" sentence), the monthly cap, the cost of the whole bank and progress, **Delete embeddings**, and the disclosure of M11-D8.
- **Accessibility:** real lists, the closeness as text (not colour alone), the progress as a status region, the side-by-side view reading in order for a screen reader; checked by the browser tests' accessibility scan.

## 10. Who may do what

| Action | Faculty | Reviewer / QC | Admin / Owner | Platform admin |
|---|---|---|---|---|
| **Find similar** on a question they may read | Yes | Yes | Yes | Acting |
| Switch embedding on, choose model and cap, backfill, delete vectors | No | No | Yes | Acting |
| **Make variants** (needs "use AI" and "create questions") | If granted | If granted | Yes | Acting |
| Apply variants (create drafts) | The requester only | the requester only | the requester, or an admin for any request of the coaching | Acting |
| Read a variant request and its cost | The requester | the requester | Yes (all) | Acting |

The coaching, the person and their rights are resolved on the server on every request (B-10). No new role or grant: this reuses "use AI", "create questions" and "manage AI settings".

## 11. Security, operations and the Definition of Done

- **Tenant isolation (the part the plan says tests must prove):** `question_embeddings` and `variant_requests` have forced row-level security, are in the tenant-isolation test, and the neighbour query never relies on the application alone: it runs inside the coaching's database context, so even a query that forgot its `WHERE` returns only that coaching's vectors. A test seeds two coachings with **identical** questions and checks each sees only its own neighbours, through the API and with the application's condition removed (T91).
- **Visibility:** a neighbour is returned only if the person may read it (private drafts, archived) (T91).
- **Prompt injection:** a question's text and the instruction are data between markers with the closing marker escaped, as in M10; the model's answer is validated against the question schema and the server **copies the labels itself** (§8). A hostile question cannot make a variant carry another concept, and cannot make the AI create, submit or publish anything: the only thing an AI answer can do is be a proposal that a person ticks.
- **Cost control:** every call is reserved, settled and in the ledger; the estimate is shown first; the monthly embedding cap (M11-D5); a request is at most 10 variants; only one variant request per question per person at a time (my proposal).
- **Privacy:** question text goes to the provider the coaching chose, with their key, and the screen says so before switching on. Logs carry ids and counts, **never question text, vectors or prompts**.
- **Audit events:** `EMBEDDING_ENABLED`, `EMBEDDING_CHANGED`, `EMBEDDING_BACKFILL_STARTED`, `EMBEDDINGS_DELETED`, `VARIANT_REQUEST_STARTED`, `QUESTION_VARIANT_LINKED`.
- **Migrations** are added, never edited, and pass the migration linter; `CREATE EXTENSION` is the one statement that needs the owner role.
- **Metrics (K-06):** embeddings made, failed, waiting; find-similar latency; variant requests by state; variants proposed, dropped (by reason) and applied. **Server size (D3):** the synthetic measurement (§12, T95) is the evidence for keeping `t4g.small` or not.
- Docs: M11 demo notes, ADR-0031, error codes, the OpenAPI file and client regenerated, security checklist and handoff updated.

## 12. Tests (numbers continue from M10's T89)

| # | Test | Level |
|---|---|---|
| T90 | **Embedding job** (fake embedder): a saved question gets one 768-number vector; an unchanged text is not embedded or charged again; an edited one is; a wrong-sized, empty or non-finite answer fails the attempt and stores nothing; a provider outage leaves the save working and the question marked not ready; the cost is reserved, settled and in the ledger; the monthly cap and the admin's budget stop new embedding without breaking anything else | integration |
| T91 | **Isolation and visibility:** two coachings with identical questions never see each other's neighbours (through the API, and with the app's `WHERE` removed); another coaching's id returns not found; a private draft is not offered to someone who may not read it; an archived question is never offered; the table is in the tenant-isolation test | integration |
| T92 | **Find similar results:** known synthetic vectors give the expected order and closeness words; the question itself is excluded; vectors of another model or size are never compared; "not ready", "off" and "no model" give their own plain errors; limits are enforced; a timeout is a friendly error | integration |
| T93 | **Backfill:** the dry run shows the cost and changes nothing; batches resume after a worker restart; cancel stops; changing the model keeps old vectors until new ones exist; **Delete embeddings** removes every vector of that coaching and only that coaching | integration |
| T94 | **Variants (fake provider):** at most 10 in total; groups validated; each variant checked by the question validator; a wrong shape, a changed language, a copy of the source and a model-supplied label are dropped and counted; one failure leaves the others; hostile text in the question and the instruction does not change the format or the labels; the primary concept is the source's (or the merge target); **apply** creates drafts of the requester only, links `VARIANT` to the exact version, is idempotent, refuses `OUT_OF_DATE`, and never submits or publishes; cost per variant recorded; cancel stops the rest | integration |
| T95 | **Speed and size:** a synthetic bank of 50,000 and then 100,000 made-up 768-number vectors; the exact search for a question is timed through the API and the table size is read from the database; the test fails only above a generous limit, and **the real numbers go into the demo notes** (this is the evidence for D3 and M11-D3) | integration (slow, marked) |
| T96 | **Permissions:** faculty cannot switch on, change the model, backfill or delete; a person without "use AI" cannot make variants; only the requester (or an admin) applies; every route needs sign-in; `If-Match` and idempotency behave | integration |
| T97 | **Unit:** the closeness words, the cut-off at a word, the text hash, the estimate arithmetic (exact decimals, no floats), the variant groups validation | unit |
| T98 | **Web unit:** the Find similar list, the variant side-by-side with ticking, and the settings panel's states (off, no key, preparing, ready) | web unit |
| T99 | **Browser journey (demo provider):** switch Find similar on and see the cost first; prepare the bank; open a question and see similar ones; make 3 variants, tick 2, create drafts, open one and see "Variant of …" | e2e |

## 13. Work plan (pull requests, each under about 400 changed lines of code)

**First hour of 11a: the pgvector check.** I check that RDS PostgreSQL 17 in us-east-1, where the app runs, offers the `vector` extension (and which version; `halfvec` needs 0.7 or newer) with the AWS documentation tools, and that the local and CI Postgres images have it (the repository uses `postgres:17`, which does **not** include pgvector, so the compose file and CI switch to the `pgvector/pgvector:pg17` image). **If it is missing or too old**, I stop and tell you before writing more: the fallback is ordinary arrays with a plain `float4[]` column and the exact search done in SQL (slower, bigger, no extension), which is workable up to a few thousand questions per coaching, or a Postgres upgrade/other host. That would be your decision.

| PR | What | Tests |
|---|---|---|
| 11a | ADR-0031; the pgvector check; local and CI database image; migration 0062 (operation checks, model `kind`, link kind); catalogue lists embedding models; `Embedder` interface with the fake and demo providers | T97 (part) |
| 11b | OpenAI and Google embedders; the AI settings for `EMBED` (model, cap, the switch); the "needs an OpenAI or Google key" message; estimate | T96 (part), T97 |
| 11c | Migration 0064 (`question_embeddings`, forced RLS); the `search.embed_question` job from the bank write; the text builder and hash; metering; synthetic-speed test | T90, T91 (part), T95 |
| 11d | `GET /bank/similar`: query, visibility, closeness words, error codes | T91, T92 |
| 11e | Backfill (jobs, progress, dry run, cancel, delete) and the `embed-backfill` command | T93 |
| 11f | Migration 0064 (`variant_requests`, run columns); the `VARIANTS` operation: prompt, validation, labels copied by the server; estimate | T94 (part) |
| 11g | Apply: `create_variant`, link kind `VARIANT`, audit, routes (start, watch, cancel, apply, list variants) | T94, T96 |
| 11h | Web: Find similar panel, bank action, AI settings section | T98 (part) |
| 11i | Web: Make variants (groups, cost, progress, side-by-side, create) and the "Variants / Variant of" display; **optional** typed "search by meaning" if you answer M11-D6 with (b) | T98 |
| 11j | M11 demo notes with the measured speed and size, the browser journey, review pass, handoff and checklist updates, regenerate the OpenAPI file and client | T99 |

11b is in two pull requests (the two embedders; then the settings and the switch), and the cost estimate moves to 11e, where the dry run is.
Each embedding call takes at most 100 texts. Neither embedder has been run against the real service yet.

Ten PRs at most, as the plan said (8 to 10). If M11-D6 stays (a), 11i is part of 11h and 11j.

## 14. What I need from you

1. **Approve this note** (or change it) and answer **M11-D1 to M11-D10**. "Accept the recommendations" is a valid answer.
2. **Before the first real use, not before building** (the code is written and tested with fake providers, which prove the plumbing, not the quality):
   - an **embedding-capable key** (an OpenAI or Google key) in a test coaching, so the closeness words and the cost can be checked on real text;
   - a **real bank of a few hundred questions** (made-up or your own) to see whether "very close" and "close" mean what a teacher thinks;
   - one real run of **Make variants** on a question you know well, to judge the quality of what comes back (the prompt has no real score yet, as for "Suggest links").
3. **Confirm D3 afterwards:** the speed and size numbers I will write into the demo notes tell us whether the `t4g.small` server stays.
4. **One thing I cannot guess:** is it acceptable that a draft's text goes to the embedding provider (with the coaching's own key) for a coaching to use Find similar (M11-D8)? AI tagging already does this, but this one runs automatically on every save once switched on.
