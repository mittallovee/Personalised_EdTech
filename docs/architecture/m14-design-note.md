# M14 Design Note: Master coaching, the first dataset, usage labels, families and a quick test builder

> Status: **Approved by the owner on 2026-12-21, and M14-D14 decided the same day (copies arrive as drafts); M14-D11 was changed by the owner: the Master's AI work is done from the Claude Code chat (section 9). 14a is built (PR 232).** Added by the owner on 2026-12-20/21, after M13 was approved
> ([Phase 2 plan](./phase-2-plan.md) gets one new row). Requirements: **L-01 to L-10** (new, in [01-requirements](../product/01-requirements.md)); it uses
> **A-08** (M13's one-time copy) and builds the first slice of **J-01** (test builder, P3) early.
> · ADRs 0005 (tenant isolation), 0009 (AI adapters), 0012 (file storage), 0016 (content format), 0020 (frozen revisions), 0023 (AI keys), 0027 (platform-admin second factor)
> · M3 (questions), M4 (review and duplicates), M6 (uploads), M11 (variants), M13 (copy) design notes · **new ADR-0035 (extras and labels), written with slice 14c.**
> Not in M14: writing answer keys and solutions (that is your work, using the flags), an AI check of all 68,000 questions, a concept graph from the dataset, anything for students, real PDF/Word export of papers
> (J-01 proper), MathML, syncing a copy with the master, reading the Google Drive files (they use the upload that exists, section 11).
>
> Terms: a **master coaching** is the one coaching the platform owner runs; the others copy from it. A **flag** here is a named problem on one question ("no answer"). An **extra** is one free key-value pair on a question
> (`src.paper = "WT07"`). A **registered label** is an extra whose key the app knows (type, allowed values, a place on the screen). A **family** is a question plus everything made from it (translations, variants).
> **Dry run** means doing all the work except writing. **Idempotent** means running it twice gives the same result as once. **S3 staging** is a private folder in your bucket where big files wait to be read by the server.

## 1. Goal

1. **A coaching that is yours.** On first run the app creates one **Master coaching**, and your platform-admin login is its **Owner**. It has every normal option (syllabus, review, AI keys, storage). You manage its questions and syllabus there.
2. **The dataset in it.** All 68,112 questions of `D:\qbank2` are loaded **with flags** so you can filter, correct, add answers and solutions, and **publish what is good**. Later batches (Zoology, Botany, more Physics, Chemistry, Maths) arrive the same way.
3. **Sharing.** Other coachings get an independent copy of what you publish, with scope choices you set each time (M13's copy).
4. **Richer labels, families and a quick test.** More labels on a question (time, calculator, skills, misconception, and more), counts of its translations and variants, and a small **test builder** so you can make a paper from the bank and see it work.

## 2. What the code and the dataset already say (these shape the plan)

| Finding | Effect on the plan |
|---|---|
| **The platform admin belongs to no coaching.** `create-platform-admin` makes a user and a platform role only; the admin works "in" a coaching through an acting context (A-06). A coaching is created with an Owner by `create_organization` | The Master is a normal `organizations` row with a new `is_master` mark, and your login also gets an OWNER membership in it. Whether one person may be both a platform admin and a member is **checked in 14a first**; if the sign-in cannot, the fallback is that your session opens already acting in the Master |
| **A question's labels live in its revision.** Changing one sends a published question back to DRAFT and into review again (E-04) | Correcting 20,000 estimated times must not mean 20,000 re-reviews. So the new usage labels are **not** in the revision (M14-D4) |
| **Content has five block kinds and no bold or italic** (ADR-0016); inline maths is `\( … \)` | The dataset's Markdown must be converted. Of the first 30,000 stems: about 10,300 use `*italic*`, 6,700 use `^sup^`, 4,900 use `~sub~`, 2,400 use `**bold**`, 12,000 point at a picture (`asset:`), 1,200 hold a table. `^x^` and `~x~` become LaTeX (`k~B~` becomes `\(k_{B}\)`); bold and italic are dropped; tables become table blocks |
| **Publishing needs a primary concept, class, subject, chapter, topic, difficulty and Bloom** (E-07) | Only **22,056** dataset questions name a concept (336 distinct concepts); 46,056 name none. Class is missing on 12,474 (10,313 of those can take the class of their chapter). So the first publish covers fewer questions than the 53,640 the dataset calls verified, until concepts are filled (section 8) |
| **Answer rules are limits** (integer 0 to 999, numerical 0.00 to 999.00 with two decimals, no negatives) | Dataset answers outside them are **flagged, never changed** (owner answer 7). Measured: integer answers 6,454 in 0 to 9, 1,680 in 10 to 999, 26 outside, 160 not numbers, 723 missing; numerical answers 7,121 whole numbers (written as `5.00`), 2,608 with up to two decimals, 7 with more, 171 outside the limits, 578 not numbers, 829 missing |
| **Variants and translations are links.** `question_links` (kind `TRANSLATION` or `VARIANT`) points a new question at one source version; each question has at most one source. Variants are made only by AI (M11) | Counting is a query over this table. A family is found by following the source chain to its first question. A hand-made variant does not exist yet (M14-D8) |
| **AI today:** four adapters (Anthropic, OpenAI, Google, OpenRouter), each coaching enters **its own** keys (encrypted, write-only), models are listed live from the provider, operations are TAG, TRANSLATE, SOLVE, VERIFY, EMBED, VARIANTS. **LiteLLM is not used** (ADR-0009 keeps it as a later option inside an adapter) | The Master has its own keys and pays for its own AI. A coaching that receives a copy pays for its own. See section 9 for what this means for "use the Claude subscription" |
| **Test builder, papers, PDF export are Phase 3 (J-01)** and do not exist | The quick test (14i) is a small slice made now: choose, preview, print. It is not J-01 |
| **The AWS deploy exists** (ADR-0025: one server, RDS, a private S3 bucket; deployed 2026-11-29/30) | Testing on AWS is possible (section 10). The server's role cannot read a staging folder yet: one more Terraform file you apply |
| **Dataset facts** (read-only look at `qbank.bin`) | 68,112 questions; 53,640 `VERIFIED` and 14,472 `HELD` by the dataset's own checker; 4,642 have no answer; 24,672 have a solution; 99 chapters, 489 topics; 1,612 passages; 119,032 pictures; 1,184 marked as duplicates; marks are +4 and −1 on every question. Tags were set by keyword rules ("needs teacher review") |

## 3. Decisions (the owner's answers of 2026-12-21 are marked; the rest are my recommendations: change any by editing this note)

| # | Question | Decision | Why |
|---|---|---|---|
| **M14-D1** | **The Master coaching** *(owner: yes)* | One row marked `is_master` (a database rule allows only one). Created by `qbank create-platform-admin` in the same step, and by `qbank ensure-master` for an install that already has an admin (yours). Your login is its **OWNER**. It cannot be suspended or deleted; your authenticator-app second factor (ADR-0027) still applies. Name "Master bank", editable by you | "Whenever the app is first run" means the bootstrap step. A command for existing installs is needed because you have already created your admin |
| **M14-D2** | **What loads, and in what state** *(owner: load everything as drafts, publish the ones that pass)* | **All 68,112** are loaded as **DRAFT** with their flags. A separate, explicit command `qbank publish-loaded --batch N` publishes those with **no blocking flag**, a valid answer and a passing checklist. It runs the normal steps as the Master's Owner (you), and every step's note says **"owner's batch decision, not a person's review of this question"**; each also gets the extra `qc.basis = owner_batch` so a later "review these again" filter finds them. Nothing is ever published by the loader on its own | The platform's rule is that AI output alone is not verification. Here **you** are the human who decides, once, for a batch, in writing. That is allowed by "platform admin may approve their own edits" (spec-v1), and it is **recorded as what it is** |
| **M14-D3** | **Syllabus from the dataset** *(owner: yes)* | Subjects Physics, Chemistry, Mathematics; the dataset's 99 chapters and 489 topics become the Master's syllabus nodes (class from the chapter); its 336 concept names become concepts under the right chapter. You edit them afterwards like any syllabus. 98 questions with no subject, and any with no chapter, load with a flag | One syllabus to start from instead of an empty tree. `nta_main_unit` and `jee_adv_section` are kept in the load report only |
| **M14-D4** | **Where the new labels live** | **Not in the revision.** One table of **extras** (section 5) holds both free pairs and **registered labels**. Registered labels can be changed at any time **without sending the question back to review**, are audited, filterable, shown on the question screen, and **copied** with a question. Free pairs, flags and anything starting `src.` or `qc.` are **never copied** | "Describes what the question is" (text, answer, solution, syllabus place) stays in the frozen revision. "Describes how to use or judge it" (time, calculator, skills) changes often and must not need re-review |
| **M14-D5** | **Flags** | A flag is an extra whose key starts with `flag.`, value `{reason, severity}`. **Blocking** flags stop Submit and Publish (a new finding `OPEN_BLOCKING_FLAG`, level `incomplete`); **note** flags only show. Resolving a flag **deletes** it (audited). The loader's flags are in section 6 | Deleting a key is the owner's own words ("delete some key value when corrected") |
| **M14-D6** | **Copy and the Master** | Extras that are not registered labels, all flags and the source paper/publisher names are **not** copied (owner answer 5). A copy lets you choose, each time, **subjects, chapters, question types, with or without solutions**; the choice is saved in the batch and shown to the target Owner with counts before they Accept (M13-D6). Published questions only (M13-D5) | Per-copy scope is the "permission": you decide what each coaching gets, and the receiving Owner sees it before it lands |
| **M14-D7** | **Strong type mapping** *(owner: strongly map, use AI to understand structure)* | Section 6. Code does everything it can read directly; **AI is used only for what code cannot decide** (section 9). A question the loader cannot map is loaded with a blocking flag, never guessed | AI is slow, costs money and can be wrong; the dataset already carries passage links and tables for most questions |
| **M14-D8** | **Hand-made variants** | Add a button **"Save as variant"**: it makes a draft copy of the question linked as a `VARIANT` (the link exists), so you can create modified questions yourself, not only by AI. A translation of a variant is allowed (its source is the variant) | You said modified questions must be countable and usable in tests; the dataset's own "modified" questions and your later edits need a way to be linked |
| **M14-D9** | **Pictures and storage** *(owner: AWS S3)* | Pictures go through the **same checks as an upload** (real image bytes, metadata stripped, re-encoded; ADR-0012) into the Master's folder in the private bucket. Formats the app refuses (SVG, GIF and others) are loaded with a flag. A copy to another coaching copies the picture file inside S3 (cheap and fast; about US$0.60 for 119,000 pictures, my estimate from list prices, to verify) so each coaching owns its files and deleting is safe. The 2.8 GB costs well under US$0.10 a month | Independent files make deletion and ownership simple, and the money is small |
| **M14-D10** | **Quick test builder scope** *(owner: enough for a first run)* | Section 8. Published questions only, one question per family, seeded randomness, saved as a frozen list, **print view** (browser "Save as PDF") with answer key. Behind a flag `test_builder` (off by default, K-12) | Real PDF and Word export waits for J-01 |
| **M14-D11** | **Who does the AI work on the Master** *(owner: from the Claude Code chat, no API key)* | The Master's cleaning, checking, solving, translating and tagging is done **by Claude in this chat**, as **work packets** (section 9): a command writes a **packet** of questions to a file, Claude reads it and writes a **corrections file**, a command applies the file through the normal services with its source recorded. No API key and no AI cost in the app. The in-app AI pass (14g) stays as the automatic option for when you add a key; it writes the **same corrections format**. **Limits, said plainly:** a Claude subscription cannot be called by the app, so the chat can only do what a person with Claude does at a desk: hundreds of questions a session, not 68,000 at once, within your subscription's usage limits; it works on **files**, never directly on your AWS server (Claude is never given AWS keys) | Your wish, and the safest route: every change still goes through the app's own rules and audit, and the same file can be applied on the AWS server by uploading it |
| **M14-D12** | **Limits** *(owner: flag)* | Answers outside the default limits are flagged `flag.answer_out_of_limits` (blocking) and kept as they are. You may later raise the Master's limits (D-03) and re-run the checks | Never changing a number silently |
| **M14-D13** | **Who may build a test** | Owner and admins of a coaching. A grant for faculty can come later | Smallest rule that works for you |
| **M14-D14** | **Do copies from the Master arrive as drafts?** | **Decided by the owner on 2026-12-21: drafts (option A).** M13-D9 (approved) says a copied question arrives as an **unreviewed draft** in the target. For a Master copy that means the target Owner must submit and approve thousands, 100 at a time (D-17). Option A: keep M13-D9 (safe, slow). Option B: Master copies arrive **published**, because you already stand behind them. Chosen: **A**; revisit when you copy to a real coaching | A change to an approved decision should be yours to make, not mine |

## 4. Part 1: the Master coaching (14a)

- Migration: `organizations.is_master boolean not null default false` with a **unique index where true** (at most one). `create-platform-admin` calls the same function as `ensure-master`; both are safe to repeat (nothing happens if it exists). The bootstrap writes audit events.
- Tests: the Master exists after the bootstrap; calling again changes nothing; a second Master is refused by the database; the Master cannot be suspended; your login signs in, passes the second factor, and works in the Master without the acting switch; **another coaching still cannot read a single Master row** (isolation test over every table the Master owns).

## 5. Part 2: labels, extras and flags (14b, 14c)

**Table `question_extras`** (tenant table, forced row-level security like every other): `organization_id`, `master_id`, `key` (lowercase, dots, at most 60), `value` (JSON, at most 4 KB), `source` (`PERSON`, `LOADER`, `AI`), `batch_id`, `set_by`, `set_at`. Primary key `(organization_id, master_id, key)`; an index on `(organization_id, key)` and a text index of the value for filters. About 15 pairs on 68,000 questions is about one million rows, which is small for PostgreSQL.

**Registered labels** (a short list in code, each with a type, allowed values, a size limit and whether it is copied). Proposed first set:

| Key | Meaning | Values | In the dataset |
|---|---|---|---|
| `time.est_s` | Estimated seconds to solve (used to size a test) | whole number 10 to 3600 | 67,992 questions |
| `calc.use` | Calculator intensity | `LOW`, `MEDIUM`, `HIGH` | 67,992 (792 high) |
| `skills` | What the question trains (up to 5 short tags) | free tags; the screen suggests tags already used | 25,817 |
| `misconception` | The wrong idea this question exposes (up to 500 characters). Q-05 (one tag per wrong option) is a different, later feature | text | none yet |
| `ncert.based` | Taken from or close to the textbook | `YES`, `NO`, `UNKNOWN` | none yet |
| `exam.level` | The exam it is pitched at | `MAIN`, `ADVANCED`, `BOTH`, `NEET`, `OTHER` | 67,992 (42,395 main, 17,452 advanced, 8,145 both) |
| `answer.basis` | Why we believe the answer | `SOURCE_KEY`, `HUMAN_CHECKED`, `AI_SOLVED`, `UNKNOWN` | the loader sets `SOURCE_KEY` |
| `steps.typical` | Number of steps in the solution (up to 30) | whole number | none yet |
| `syllabus.year` | The syllabus version it belongs to, for example `2024-25` | text | none yet |

More you may want later, not built now: time-sensitive facts (constants or current data), a calibrated difficulty from real attempts (needs students, Phase 4), prerequisite skills (the concept graph of M10 already covers prerequisites).

**Free keys.** Anything else, in a namespace: `src.*` (where it came from: paper, publisher, original number, the dataset's own tag source and confidence, its skills and concepts text), `qc.*` (how it was checked), `tmp.*` (yours, to delete later).

**What the API does** (all behind the existing grants; the Master's Owner can do all of it):
- `GET /questions` gets filters `extra=key:value`, `has_extra=key`, `flag=name`, `no_flag=name`; the bank list shows flag chips; the question screen has an **Extras** panel (registered labels as proper fields, free pairs as a list you can add to and delete from).
- `PUT /questions/{id}/extras/{key}` and `DELETE …` for one question (audited as before and after).
- `POST /extras/delete` with a **filter** deletes one key from every question that matches (for example: remove `flag.tags_unreviewed` from all in a chapter). It first answers a **count and a sample** (`dry_run=true`) and needs the count typed back. **One audit event per call** with the filter, the key and the count (my proposal: extras are working notes, so one row per call, not per question).
- **Row-level security and a registry test:** two coachings, every endpoint, no leakage; an unknown key outside a namespace is refused; a registered key with a wrong type is refused.

**New finding.** `OPEN_BLOCKING_FLAG` (level `incomplete`) joins the findings of M3, so Submit and Publish refuse while a blocking flag is open. This applies to every coaching but only matters where flags exist.

## 6. Part 3: structure facts and the type mapping (14d, 14e)

**Structure facts** are columns computed when a version is frozen or published and by a one-off backfill, **not** typed by hand and not extras (they follow the content): `option_count`, `statement_count` (multiple statement), `list_rows` and `list_cols` (matching, so "4×4" or "4×5"), `passage_group` and `passage_position`, `has_picture`, `has_solution`, `char_count`. **Built in 14d-1:** they live as columns of the bank index (`option_count`, `statement_count`, `list_rows`, `list_cols`, `has_picture`, `char_count`), which is already rebuilt inside every change and by `qbank reindex-bank` (the backfill; run it once after deploying), and the bank list filters on them (`option_count`, `statement_count`, `list_rows`, `list_cols`, `has_picture`, `char_count_min`, `char_count_max`). `passage_group` and `passage_position` come with the loader (14f). They are filterable and the test builder uses them (for example "matching 4×5 only", "statements with three or four statements"). Findings stay computed, as in M3.

**Mapping** (from the dataset's `question_type`, a rough check on the real data in brackets):

| Dataset type (count) | Becomes | Rule and what is flagged |
|---|---|---|
| SCQ (31,551) | Single correct, 4 options | Answers 1 to 4 become options A to D. Fewer than 4 options, an empty option or duplicates: `flag.options_issue` (blocking) |
| MCQ (10,704) | Multiple correct | `1,3` becomes `A,C` |
| INT (9,043) | Integer 0 to 999 | Never "single digit" unless the Drive files say so. Outside, not a number or missing: `flag.answer_out_of_limits` or `flag.no_answer` (blocking) |
| NUM (11,314) | Numerical | Whole numbers are written with two decimals (`5` becomes `5.00`). More than two decimals are **kept and flagged**, never rounded |
| PARA (2,915) + 1,157 others sitting in a passage | Passage-based group | The passage record and children in order, from the dataset's passage link (2,276 PARA have it). Without a link: grouped by AI if possible, else `flag.passage_unlinked` (blocking) |
| MM (1,735) | Matching | The table in the stem becomes left and right items; the four options decode ("P S T R" means I to P, II to S …). A rough count finds a clean table in about half; the rest are pictures or other layouts: AI pass, else `flag.shape_unparsed` (blocking) |
| STMT (623) | Multiple statement | The statements are split from the stem; my rough pattern finds few, so most need the AI pass. Count stored in `statement_count` |
| AR (227) | Assertion and reason | Straight mapping (always 4 options) |

**Questions that came from PDFs** (the dataset keeps a picture of the printed page for them: 39,294 pictures of role `PRINTED`) have garbled typed text and no worked solution. They load with the **picture as the question content**, the typed text kept in `src.text_md`, and `flag.text_garbled` (blocking). They cannot be published until someone retypes them, or the vision extraction of M6 runs on them. **The exact rule for their options is decided on the 500-question dry run** (14e) and stated in the load report.

**Flags the loader sets.** Blocking: `flag.no_answer`, `flag.options_issue`, `flag.answer_out_of_limits`, `flag.text_garbled`, `flag.passage_unlinked`, `flag.shape_unparsed`, `flag.picture_refused`. Note only: `flag.no_solution` (43,440), `flag.tags_unreviewed` (all: the tags came from keyword rules), `flag.no_class`, `flag.no_subject`, `flag.formatting_lost` (bold and italic dropped), `flag.possible_duplicate` (the dataset's own 1,184), `flag.held_by_checker` (the dataset's 14,472 `HELD`, with its reasons).

## 7. Part 4: families of translations and variants (14d, 14j)

- **What you see.** Every question read and every bank row gets `translation_count`, `variant_count`, `languages` (the languages that exist **as published questions** in its family) and `family_size`. The screen shows "3 variants, Hindi, Tamil", each a link.
- **Family.** Follow the single source link up to the first question; it is stored as `family_root` on the question when it is linked, and filled for old links by a backfill job. A translation of a variant and a variant of a translation both stay in the same family.
- **Filters.** `has_variants=true`, `has_translation=hi`, `family_size>1`, `origin` (`ORIGINAL`, `MODIFIED`, `VARIANT`, `TRANSLATION`; the loader sets `MODIFIED` on dataset questions, a hand-made or AI variant is `VARIANT`).
- **In a test** (section 8): you choose the **language** (use the Hindi translation where a published one exists), and whether a **variant may stand in** for an original. The rule **one question per family in a paper** (a question and its own variant never both appear) is always on.
- Only **published** translations and variants are used. A translation made from an older version of its source still works and shows the "source updated" notice already in the app.

## 8. Part 5: the quick test builder (14i, behind the flag `test_builder`)

1. **Ask.** A form: name, subject (one or more), chapters (optional), a number per **question type**, difficulty range, exam level, language, "variants may stand in", total time (default: the sum of `time.est_s`, else 3 minutes a question), marking (default +4 and −1, taken from the dataset's own papers; each type's default can be changed on the form).
2. **Pick.** The server draws **published** questions, **one per family**, with a **seed** (the same request gives the same paper; "Draw again" changes the seed). If the bank has too few, it says which type is short and by how many. It never silently lowers a rule.
3. **See.** Preview of the paper, swap one question for another matching one, remove one.
4. **Save.** A **test** with its items, each pointing at the **published version used** (so a later edit never changes a saved test). Tables `tests` and `test_items`, tenant tables with forced row-level security.
5. **Print.** A print view (question paper, then answer key, optional solutions) using the **same renderer** as everywhere (equations typeset, pictures from the authorised endpoint); you use the browser's "Save as PDF". Passages stay together with their children.
- Tests: the same seed repeats; one question per family; only published; no other coaching's question is ever drawn; a short bank gives a clear message; a saved test does not change when a question is later edited; the print view of a hostile question is inert.
- The dataset gives plenty to test with once concepts are filled: the first publish covers about the 22,000 that already name a concept (section 9 raises that).

## 9. Part 6: the loader, AI, and how AI works here (14e, 14f, 14g)

**The loader** is a command run on the server (`qbank load-dataset --source <folder> --batch N [--dry-run] [--limit 500]`), reading the SQLite file and the picture archives that you placed in S3 staging (section 10). It writes only through the **same services as the screens** (never raw SQL into question tables), as the Master's Owner, in chunks, with a batch id, and is **idempotent**: each question is remembered by its dataset id (`src.id`), so a second run updates nothing it already made and a crash can be resumed. The **dry run** writes nothing and prints a report: counts per type, per flag, per mapping rule, the pictures refused, what could not be converted. **No real content is ever put in git or in tests; the tests use small made-up fixtures.**

**Order of the first real run:** (1) a 500-question dry run on your PC, you read the report; (2) a real 500-question load on your PC; (3) the same on AWS; (4) everything; (5) `publish-loaded` for what passes.

**How AI is used here (your question).**
- **No LiteLLM.** There is one small internal interface, `AIProvider`, and **one adapter per provider** written against each provider's own official SDK or web API: **Anthropic, OpenAI, Google, OpenRouter** (which itself reaches many other models). Adding a provider is writing one adapter.
- **Keys are per coaching.** Each coaching types **its own** key (encrypted, write-only), enables the models it wants from the provider's **live** list, and sets a monthly budget per person. Every call is metered and recorded (model, prompt version, input, output, cost); AI output is never counted as human review.
- **Operations that exist:** tag, translate, solve, verify, embed (find similar), variants. Translating or making variants never changes the original: each result is a **new question with its own code**, linked to its source, that goes through the normal review.
- **Your Claude subscription** (claude.ai or Claude Code) **cannot be used by the app**: the app calls the API, which needs an API key from a separate pay-as-you-go account. **If you add a key later, put it into the Master's AI keys screen, never into chat.** Until then the AI work is done from the chat (next point).
- **Work from the chat (M14-D11, slice 14m).** (1) `qbank master export-packet --where flag=no_answer --chapter … --limit 50` writes a **packet**, a JSON file of up to 50 questions with their content, flags and labels (from the local Master, or straight from the dataset file by its question id). (2) Claude reads it and writes a **corrections file**: per question, the fields to change (answer, solution, options, concept, class, Bloom, labels), flags to resolve, and a translation to create, each with a short reason. (3) `qbank master apply-corrections file.json --dry-run` shows what would change; without `--dry-run` it applies each item **through the same services as the screens** (so every rule, finding and audit event applies), sets `qc.by = claude-chat` and `answer.basis = AI_SOLVED` (never `HUMAN_CHECKED`), and **never publishes**. Corrections are keyed by the dataset's own question id (`src.id`), so **the same file can be applied on your PC and, uploaded to S3 staging, on the AWS server**. A correction to a published question makes a new draft version, as any edit does. I work in the order you choose (one chapter at a time, or the 4,642 with no answer first) and report how many I did and how many I am unsure of; unsure ones get a note flag, not a guess. Throughput is limited by your subscription, so expect progress in sessions, not one run.
- **What the AI pass (14g) does, and only for what code could not decide:** assigns a **primary concept** (and fills missing class and Bloom) to the 46,056 questions without one, using the Master's concept list; reads **matching and statement** shapes from the stem or the picture when parsing failed; groups the 639 passage questions with no link; proposes the type of a question whose label looks wrong. It uses the existing TAG operation plus one new locked prompt `structure-v1` (the operation lists widen by migration, as M11 did). Results are **proposals you apply**, as translations are. **Measured first on 200 questions** (cost, share right by your eye), and you see the total cost before the full run. I will **not quote a price** until that measurement.

## 10. Part 7: AWS, S3 and how you test (14k)

- **Storage.** Pictures and, if you wish, a copy of `qbank.bin` live in the **private bucket** that exists. The loader reads from a **staging folder** (`staging/dataset/`) and the server's role needs read access to only that folder: a **new Terraform file** `infra/aws/dataset-staging.tf` that you plan and apply, like `purge-rights.tf`. The folder is emptied by you after the load.
- **Upload.** From your PC, with the AWS command-line tool: `aws s3 cp` of `qbank.bin` and the seven picture archives (2.8 GB). It takes as long as your upload speed allows (a few minutes to an hour). I write the exact commands in the runbook `docs/operations/master-dataset.md`.
- **Rehearsal on your PC first**, with the sample, then on AWS: the same command through Session Manager on the server, as a one-off container. The server is small (`t4g.small`, database `db.t4g.micro`), so I measure the load's speed and the database's disk and memory on the 500 sample and **say so before the full run**; re-encoding 119,000 pictures is hours of work on a small server, which is fine as a background batch but must not run during your day tests.
- **To test the whole path on AWS:** apply the Terraform file, upload, run the 500-question load, open the app as yourself, filter by flag, publish a handful, switch on `test_builder`, make a test, print it. The runbook lists what you should see at each step, as the deploy runbook does.
- **Before it:** the pgvector check on the live database (already on your list) and a backup that you have restored at least once (K-16), since the Master will hold real work.

## 11. Part 8: sharing and later Drive files (14h, and no new code for the Drive files)

- **Sharing (14h)** builds **on M13's copy engine (13e to 13g)**: the platform admin starts a copy **from the Master** to a coaching, chooses the scope of M14-D6, you Approve (as the source Owner), the target Owner Accepts. 14h adds the scope choices and the label copying rules. It waits for 13e to 13g and for the lawyer's answer (K-15) before it is switched on (`dataset_copy`).
- **Drive files** (many PDF and Word files, other subjects): upload them in the **Master** coaching with the existing upload (M6, M9: PDF up to 50 MB, Word and legacy Word, many files at once), review the candidates side by side, accept them as drafts. Nothing new is built for that. **Set aside** a few sessions for their syllabus (Zoology and Botany nodes) in the Master. When you have the link: I can try to read it with the connector I have, or you download the folder and upload it through the app; large folders are better uploaded by you.

## 12. Slices (about 12 pull requests of up to 400 changed lines; migration numbers are taken when each merges)

| Slice | What | Needs |
|---|---|---|
| **14a** | `is_master`, bootstrap and `ensure-master`, the sign-in check, tests, docs | nothing |
| **14b** | Registered labels and the registry; labels in question read/write; the editor panel | 14c |
| **14c** | `question_extras`, service, API (one, delete one, delete by filter with dry run), filters, `OPEN_BLOCKING_FLAG`, audit, ADR-0035, RLS tests | nothing |
| **14d** | Structure-fact columns with backfill; `family_root`; counts and filters on read and list; "Save as variant" | 14c |
| **14e** | Loader part 1: reader, Markdown to blocks, type mapping, flags, the **dry run and report**, made-up fixtures | 14c, 14d |
| **14f** | Loader part 2: writes (syllabus, concepts, passages, questions, pictures through the storage layer, extras), resumable, `publish-loaded` | 14e |
| **14g** | In-app AI pass (only if you add a key): `structure-v1`, the 200-question measurement, proposals you apply; writes the corrections format of 14m | 14f, 14m, an API key |
| **14m** | **Work from the chat:** `export-packet`, `apply-corrections` (dry run, services only, source recorded, never publishes), the corrections format, tests, a short guide (built: the two commands are top-level, `qbank export-packet` and `qbank apply-corrections`; guide in `docs/operations/master-dataset.md`) | 14f |
| **14h** | Sharing scope and the label copy rules (built: the scope is kept with the copy in `dataset_copies.scope`, the counts the Owners see follow it, a scoped copy brings only the chosen branch of the syllabus with what is above and below it, and registered labels travel while flags and `src.`/`qc.`/`tmp.` notes stay) | 13e to 13g |
| **14i** | Quick test builder: tables, API, screen, print view, flag `test_builder` | 14d |
| **14j** | Web: flag chips and filters in the bank, family counts and links (14j-1 built: the bank list takes `extra`, `has_extra`, `flag` and `no_flag` like the question list, each row carries its flags, and `GET /api/v1/bank/flags` counts the flags in use; all for admins and the Owner only) | 14c, 14d |
| **14k** | Runbook `master-dataset.md`, `dataset-staging.tf`, the AWS rehearsal notes | 14f |
| **14l** | Browser journey: load sample, filter, publish, build a test, print | 14i, 14j |

Order I would build: 14a, 14c, 14b, 14d, 14e, 14f, 14m, 14k, 14i, 14j, 14l, 14h, and 14g only if you add a key. M13 carries on in parallel; the two use different modules, but **migration numbers are given at merge time** so they never clash.

## 13. Tests, in short

| # | Proves |
|---|---|
| T1 | The Master exists once, is repeatable, cannot be suspended, and no other coaching sees any of its rows |
| T2 | Extras: types and sizes enforced, delete-by-filter needs the dry run and the typed count, one audit event per call, two-coaching isolation |
| T3 | A blocking flag stops Submit and Publish; resolving it lets them through; a registered label change never sends a published question back to review |
| T4 | Registered labels are copied, free keys and flags are not (against M13's copy) |
| T5 | Each mapping rule of section 6 on made-up examples, including every flagged case; a number is never rounded |
| T6 | Markdown to blocks: sub and superscripts, tables, pictures, a hostile `<script>` and `\href` stay inert text |
| T7 | The loader run twice changes nothing the second time; a crash in the middle resumes; no real content in the repository |
| T8 | `publish-loaded` publishes only questions with no blocking flag, records "owner's batch decision" on every step, and sets `qc.basis` |
| T9 | Families: counts, `family_root`, translation of a variant, "one per family" in the builder |
| T11 | Corrections: a dry run changes nothing; an applied file goes through the services (a bad answer is refused, a finding is raised); the source and `answer.basis` are recorded; nothing is published; applying twice is harmless |
| T10 | The test builder: same seed same paper, only published, short bank message, a saved test frozen against later edits, isolation, print view safety |

## 14. Risks

| Risk | Why it matters | What I do |
|---|---|---|
| **Wrong answers published** | Keyword-tagged data with unreviewed answers reaches other coachings | Only your explicit batch command publishes; each is marked `qc.basis = owner_batch`; blocking flags; copies only published; you can re-review by that mark |
| **Few questions can be published at first** | Only 22,056 have a concept | The AI pass (needs a key) or your own assignment in bulk; the builder still has enough to test |
| **The small server is slow or full** | 1 GB database memory; 119,000 pictures to re-encode | Measure on the 500 sample first; run the load at night (the server stops then, so I will tell you the hours); resumable |
| **Dataset formatting loses information** | Italic and bold dropped; some MM/STMT unparsed | Flags `formatting_lost` and `shape_unparsed`; counts in the report; nothing guessed |
| **Extras grow without rules** | Anyone can add keys forever | Namespaces, size limits, delete-by-filter, and a screen listing keys with counts |
| **Copying is switched on too early** | Same legal gate as M13 | Same flag `dataset_copy`, off until you say so |

## 15. What I need from you (besides approving this note)

1. ~~**M14-D14**~~ decided: drafts.
2. **Nothing for the chat route.** An Anthropic API key (a pay-as-you-go account, not the subscription) is needed only for the in-app AI pass 14g, if you ever want it.
3. **Apply** `dataset-staging.tf` and **upload** the files when 14k is ready; I give you the commands.
4. When you have the Drive link, say which subjects first.
5. A **restore test** of a backup (K-16) before the Master holds real work.
