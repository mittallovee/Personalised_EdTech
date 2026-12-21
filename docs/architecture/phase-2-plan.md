# Phase 2 Plan: Ingestion at scale & content intelligence

> Status: **Decisions D1 to D10 accepted by the owner on 2026-12-01 (all as recommended).** Planning only: **nothing in this plan is built yet.**
> First milestone: [M8 design note](./m8-design-note.md) (approved by the owner on 2026-12-01; the second-factor and AI-quality parts are built).
> Second milestone: [M9 design note](./m9-design-note.md) (approved 2026-12-02; built, not yet run on real papers).
> Third milestone: [M10 design note](./m10-design-note.md) (approved 2026-12-07; built, not yet run on a real syllabus or model).
> Fourth milestone: [M11 design note](./m11-design-note.md) (approved 2026-12-12; built 2026-12-17, not yet run with a real model).
> Fifth milestone: [M12 design note](./m12-design-note.md) (approved 2026-12-13; the spike comes first).
> Sixth milestone: [M13 design note](./m13-design-note.md) (approved 2026-12-18; storage and deletion 13a to 13c built, copy not yet; **phone OTP and the lawyer gate (K-15) dropped by the owner on 2026-12-21**, M13-D16).
> Added by the owner on 2026-12-20: [M14 design note](./m14-design-note.md) (Master coaching, the first dataset, usage labels, families, a quick test builder; approved 2026-12-21, 14a in progress).
> Follows Phase 1 sign-off ([phase-1-signoff.md](../operations/phase-1-signoff.md)). Phase plan row:
> [02-phase-plan.md](../product/02-phase-plan.md) §2. Requirements: the 17 rows marked P2 in
> [01-requirements.md](../product/01-requirements.md), plus the "tuned in P2" half of G-05.
> Same rule as M4 and M6: each milestone gets its **own design note, which you approve before I build it**.
> This page decides the order, the gates and what I need from you; it is not a design of each feature.
>
> Terms: a **milestone** is a slice of the phase with its own checks; an **ADR** (architecture decision record) is a
> short, dated file recording a technical decision and why; a **feature flag** is an on/off switch so unfinished
> or legally gated code can ship switched off; **DLT** is India's registry for business SMS senders and their
> message templates; **pgvector** is a PostgreSQL add-on that stores and searches number-lists ("embeddings") that
> represent the meaning of a text.
>
> Numbers in sections 7 and 8 are **my estimates, not measurements or quotes.** Where the plan needs a number I
> cannot know yet, it says how we will measure it.

## 1. Goal

Phase 1 lets a coaching get questions into a reviewed bank. Phase 2 makes that **faster, cheaper and smarter** for a
coaching with thousands of questions:

1. **Ingestion at scale:** a paper, its answer key and its solutions arrive as separate files and are joined
   automatically; old `.doc` files and Word/web equations work; handwriting quality is measured and tuned; AI cost per
   page goes down where the numbers justify it.
2. **Content intelligence:** a concept graph (what must be learned first), "find similar" search by meaning, AI variants
   and AI diagrams, and a dashboard that shows whether the AI is actually helping.
3. **Working at volume:** bulk edit and bulk submit, a stricter review option, a storage dashboard with safe deletion
   of originals, and copying a coaching's dataset to another coaching.
4. **Sign-in beyond email:** mobile OTP login, and two-factor sign-in for platform admins.

## 2. What is in and what is not

| In Phase 2 | Not in Phase 2 (stays where the phase plan put it) |
|---|---|
| A-08, B-03, B-12, C-07, C-08, C-09, D-06, D-17, E-03, F-04, G-02, G-07, G-08, G-10, H-11, H-12, H-16, and measuring/tuning handwriting (G-05) | Export for download (P3, K-15 gate), saved views and comments (P3), anything for students (P4: student OTP is a *different* feature from B-03, which is for faculty) |
| B-06 self-service password reset **rides on B-03** (it needs a channel to send a code); I treat it as part of the OTP milestone | Test builder, papers, PDF export (P3) |

## 3. Why this order

Five rules decide the sequence:

1. **Measure before optimising.** G-08 (reuse layouts to cut AI cost) is only worth building if the real cost per page is
   high. Phase 1 left "extraction quality and cost on real papers" as an owner-run measurement (`qbank ingest-measure`).
   Until it exists, G-08 is a *conditional* item (decision D5).
2. **Legal gates last.** G-10 (delete originals) and A-08 (copy to another coaching) cannot be switched on before a
   lawyer confirms the privacy review (K-15). I build them behind a feature flag and finish them late, so the
   review has time to happen.
3. **Start long waits now.** OTP needs an SMS provider and DLT registration, which takes the owner days to weeks
   and is not code. The *work* is scheduled late; the *paperwork* should start today (D2).
4. **Cheap and certain first.** Items with no outside dependency and clear value come first, so the team learns
   from real use before the hard AI items.
5. **Risky AI items get a spike and a go/no-go.** Diagrams (H-12) and, to a lesser degree, variants have no proven
   quality bar. They get a small experiment on real physics examples before the full build.

## 4. Milestones

Sizes are in pull requests (PRs) of about 400 changed lines, like M6 (11 PRs). Proposed names continue the M-numbers.

| M | Name | Requirements | What you can do at the end | Needs from outside | Est. PRs |
|---|---|---|---|---|---|
| **M8** | Trust & volume basics | E-03, D-17, B-12, H-16 | Turn on "reviewer must differ from author"; edit or submit up to 100 questions at once; platform admins sign in with an authenticator app; see per operation, model and prompt how often AI output is accepted or corrected | Nothing | 8 to 10 |
| **M9** | Ingestion at scale | G-07, G-02, D-06, G-05 (tuning), G-08 (if D5 says yes) | Upload a paper plus key plus solution files and see them paired (fixable); upload old `.doc`; paste or import MathML and Word equations; read handwriting quality numbers per sample | Real sample papers with keys (D4 of M6, still open) | 9 to 12 |
| **M10** | Concept graph | C-07, C-08, C-09 | AI proposes "learn X before Y" links, admins approve; faculty see a graph and open questions per concept; two concepts can be merged without losing history | Nothing | 6 to 8 |
| **M11** | Find similar & variants | F-04, H-11 | "Find similar" by meaning next to the existing text search; ask AI for up to 10 variants of a question, each a new reviewed question linked to the source | Embedding-capable provider key (D4) | 8 to 10 |
| **M12** | Diagrams (spike, then build) | H-12 | Ask AI to draw or edit a diagram for a question; result is a reviewable draft asset, never an overwrite | A go/no-go from you after the spike (D6) | 3 (spike) + 6 to 8 |
| **M13** | Storage, coaching copy, OTP | G-10, A-08, B-03, B-06 | Storage dashboard and safe deletion of originals; one-time copy of a dataset to another coaching; log in with a mobile OTP and reset a password by OTP | **K-15 lawyer sign-off** for G-10 and A-08; **SMS provider + DLT** for B-03 | 10 to 14 |

Total about 45 to 60 PRs, similar in size to Phase 1's M1 to M7 together. The M8 to M12 order after M8 is not strict:
M10 can swap with M9 if you want the graph earlier (it has no dependency on ingestion). M13 splits in three
independent parts (storage+delete, copy, OTP), each starting as soon as *its own* gate opens.

```text
M8 ──► M9 ──► M10 ──► M11 ──► M12 ──► M13
 (free)  (needs sample   (free)   (needs     (spike    (G-10/A-08: lawyer)
          papers)                 embedding  first)    (B-03: SMS + DLT)
                                  key)
```

## 5. Milestone notes (what is hard, what I would decide)

These are previews of each design note, with the decisions I would propose. Anything unclear gets asked then, per
AGENTS.md ("don't guess on product behaviour").

### M8: Trust & volume basics

- **E-03** is an organisation setting, **off by default**, enforced **on the server** at the review transition (never
  trusted from the browser). Risk: a one-person coaching with the setting on can never publish. The screen warns
  and the owner role cannot lock itself out (proposal: the setting is ignored while the coaching has fewer than two
  people able to review).
- **D-17** is one endpoint that applies an action to a list of questions. Each item goes through the *same service* as the
  single-question action, so grants, locks and review rules still apply. The answer lists success or reason per item
  (no all-or-nothing). Idempotency key, cap of 100 (my proposal), one audit event per item.
- **B-12** is TOTP (the 6-digit authenticator-app code, RFC 6238) plus one-time recovery codes. The secret is stored
  encrypted with the existing `secretbox`. No vendor and no cost. Applies to **platform admins only** (the
  acting-as-coaching power is the dangerous one). An ADR records recovery rules (what happens when an admin loses the phone).
- **H-16** reads data we already record (H-15: model, prompt version, input revision, output). The open question is
  "accepted/corrected": to compute it, we must know whether a person changed an AI-filled field afterwards. If the data
  to tell this apart is not there for old runs, the dashboard starts counting from the day it ships, and says so.

### M9: Ingestion at scale

- **G-07 pairing.** New link table between files (paper, key, solution). Pairing proposed from filenames and
  content (the numbering of the key matching the numbering of candidates); faculty can fix it with two clicks. Answers
  from the key file attach to candidates **as suggestions**, never as the final answer (human review stays; H-15).
- **G-02 legacy `.doc` and Word equations.** Needs a converter (LibreOffice, headless) **inside the sandbox**. This is the
  "option B" parked in M6's D1. It is a large program reading untrusted files, so it amends ADR-0024 (new ADR-0026) with
  time and memory limits, and it needs more memory than a one-GB sandbox allows comfortably (see section 8).
- **D-06 MathML.** Two jobs: paste/import MathML, and convert Word's own equation format so DOCX equations stop being
  "kept as a picture and flagged". Conversion quality has to be **evaluated on your papers** (the requirement says so).
  Output is LaTeX in the existing format (ADR-0016); never raw HTML.
- **G-05 tuning** is mostly measurement: run `qbank ingest-measure` per sample type (printed, scanned, photo,
  handwritten), record the numbers, then adjust prompts. Targets are set from the first measurement, not guessed now.
- **G-08 adaptive layouts** depends entirely on the numbers (D5). If cost per page is already small, skipping it
  is the right engineering answer.

### M10: Concept graph

- Edges only inside one subject (may cross classes), **no cycles**: checked in the service under the existing taxonomy
  lock and again by a database check; a test tries to create a loop through three concepts.
- AI-proposed edges start as "proposed" and appear in the admins' in-app review list (same place as C-05
  provisional concepts). Nothing proposed is used until approved.
- **C-09 merge** is the delicate part: "redirect of future use; history preserved". Published revisions are immutable
  (ADR-0020), so I propose: old revisions keep pointing at the old concept; the old concept is marked "merged into X"
  and every *read* resolves through the redirect; new revisions can only pick X. See D8.
- Web: a graph picture is hard to make accessible; the screen also has a plain list view (keyboard and screen reader).

### M11: Find similar & variants

- **F-04** adds the `pgvector` extension (ADR-0004 and ADR-0008 already planned it; **I must confirm RDS PostgreSQL 17
  offers it in us-east-1, where the app runs**, a one-hour check at the start). Embeddings are stored per question revision with the
  model name and size, in a tenant table with forced row-level security like every other tenant table.
  Search is **hybrid**: the existing text/typo search stays; "find similar" is an extra. Suggestions are evidence only; a
  person decides (duplicate policy, spec-v1). Tests must prove no coaching can ever see another coaching's neighbours.
- Embeddings come from a provider through the existing adapter interface and the **coaching's own key** (ADR-0023). A new
  AI operation "embed". Anthropic has no embedding service as far as I know (verify), so a coaching with only an
  Anthropic key would need a second key; the screen says so plainly.
- Size: a 1,536-number embedding is about 6 KB per question; 100,000 questions would be about 600 MB, too much for the small database
  disk and memory. I propose a smaller embedding (for example 768 numbers stored in half precision, about 1.5 KB each, about
  150 MB per 100,000 questions) and an exact search up to about 50,000 questions per coaching before adding an index (D4).
- **H-11 variants** reuse the translation mechanism (H-08): a variant is a **new question with its own code**, a
  "variant of" link to the exact source version, its own review, primary concept kept. Maximum 10 per request (the
  spec-v1 proposal P-24), mixed targets per group, one instruction text. Never auto-published.

### M12: Diagrams

- The spec says the **representation is still open** (vector, code-drawn, raster) and that **no quality has ever been
  evaluated**. So M12 starts with a **3-PR spike**: 10 to 15 real physics diagrams (free-body, circuits, ray optics,
  graphs) generated by candidate approaches and judged by you; output is a short report and a go/no-go.
- My leaning, to be tested: the AI writes **SVG or a small drawing description** that our code validates and draws, rather than a
  raster image model (labels and vector arrows are often wrong in raster models, and text stays editable).
- Security rule from AGENTS.md ("never execute content from AI output"): an SVG can contain scripts and links. Output
  goes through an **allow-list sanitiser** (no script, no external references, no `foreignObject`), is stored as a
  private asset candidate, shown as an image only, and tested with malicious samples.
- A generated diagram is **never evidence that the question is right**; units, directions and scales need a human check (spec-v1).
  It never overwrites an extracted source figure or a published version's asset (a new asset and a new revision instead).

### M13: Storage, coaching copy, OTP (three independent parts)

- **G-10** follows [privacy-review §6](../product/privacy-review-dpdp.md) exactly: per file, by an admin, with a warning;
  removes the stored object **and all old S3 versions** and page pictures; questions survive; audit event; the privacy
  notice says **backups keep the file until they expire** (up to 6 months in R2). Storage dashboard first (read-only,
  safe to ship early), deletion behind a feature flag **off until the lawyer confirms**.
- **A-08 one-time copy.** A platform-admin action that runs as a background job; new codes for everything; **no users,
  sessions, keys, audit rows or other personal data**; no ongoing link. Open decisions: what exactly counts as the
  "educational dataset" and whose consent is needed (D7). Tests: counts match, no foreign key crosses coachings, an
  isolation test over the target, the source is unchanged.
- **B-03 + B-06 OTP.** A short-lived code sent to a verified phone number; linking to an account follows ADR-0015
  (verified linking, never auto-merge by phone). Needs: SMS provider, DLT entity, sender ID and template approval,
  per-number and per-IP rate limits, a cost cap per day (SMS pumping/fraud is a known abuse), and a decision on what
  happens when numbers are recycled by carriers. The vendor choice is a new ADR.

## 6. Gates and dependencies

| Gate | Blocks | Who | Lead time (my guess) |
|---|---|---|---|
| Sample papers with keys uploaded and measured | M9 tuning and the G-08 decision | **Owner** | days |
| Lawyer confirms privacy review (K-15) | G-10 deletion switched on, A-08 copy switched on | **Owner** | weeks |
| SMS provider chosen, DLT entity and template approved | B-03, B-06 | **Owner** | days to weeks |
| Embedding-capable key in at least one coaching | F-04 on a real coaching | Owner | minutes |
| Spike judged by you | M12 build | **Owner** | one session |
| Your approval of each milestone's design note | each build start | **Owner** | per milestone |
| `pgvector` available on RDS 17 (us-east-1) | M11 | Me, first hour of M11 | hours |

## 7. Exit criteria for Phase 2

Phase 2 counts as done when all of these hold. Numeric targets are **proposals** that I will fix in each design note
once a baseline exists; a target missed is reported, not hidden.

| Area | Check |
|---|---|
| Pairing (G-07) | On the golden set of papers with keys, the share of questions paired to the right answer, measured, with a target proposed after the first run (I would aim near 90%); every wrong pairing can be fixed by hand |
| Legacy and equations (G-02, D-06) | A `.doc` and a Word-equation sample each become reviewable candidates; failures show a reason; conversion runs only in the sandbox with no network |
| Handwriting (G-05) | Per-sample-type numbers recorded in the sign-off page; prompt changes show a score before/after (K-14) |
| Graph (C-07 to C-09) | No cycle can be saved (test); merge keeps old published revisions readable; admin review list shows AI-proposed edges |
| Similar search (F-04) | On a labelled set of near-duplicate pairs, "found within the top 5" is measured (target proposed ~90%); a cross-coaching test proves no leakage |
| Variants and diagrams (H-11, H-12) | Variants and diagrams always arrive as unreviewed drafts with provenance; malicious SVG samples are all neutralised |
| Bulk and review (D-17, E-03) | 100-item bulk action completes with per-item results and respects grants (tests); with E-03 on, an author cannot approve their own question |
| Security (B-12, B-03) | Platform admin cannot sign in without the second factor; OTP rate limits and daily cost cap tested |
| Storage and copy (G-10, A-08) | Deletion removes object, versions and pictures (test against the S3 adapter); copy test shows no personal data and no cross-coaching key; **both stay flagged off until K-15 is confirmed** |
| Platform | All Phase 1 checks stay green (`ruff`, `mypy`, `lint-imports`, `pytest`, web lint/typecheck/test/build, `make openapi-check`, browser journeys); migrations pass squawk; tenant-isolation test covers every new table; docs and demo notes per milestone |

## 8. Cost and infrastructure

- **AI cost** is paid by each coaching to its provider (ADR-0023) and tracked in the ledger. New spending: embeddings (cheap,
  my guess a few dollars for 100,000 questions, to be measured), variants (about like translation per question), diagrams
  (unknown: the spike measures it). The budgets (H-06) apply to all new operations.
- **Server size.** Today: `t4g.small` (2 GB) with swap, database `db.t4g.micro` (1 GB). Two Phase 2 items strain it:
  LibreOffice in the sandbox (G-02) and a vector search over many questions (F-04). I would **measure on the real server
  in M9 and M11 before changing anything**. A move to `t4g.medium` costs roughly US$8 to 12 more a month with the night stop (my
  estimate; ADR-0025 lists the always-on figure). Decision D3.
- **SMS** (B-03) is a new running cost per message plus DLT registration fees; I will not quote them: it is provider-specific.
- **Backups, monitoring, night stop** are unchanged. New tables (embeddings, graph, files links) are covered by the
  existing restore-drill row/policy comparison once added to its list.

## 9. Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| Phase 1 measurements never done (sample papers, ai-smoke, restore drills) | Phase 2 builds on extraction quality and on backups that are still untested | They stay on the owner checklist; M9 and M13 are the first things that need real numbers; I will stop and say so if they block |
| Lawyer review takes longer than M13 | G-10 and A-08 ship switched off | Flag-gated by design; nothing else waits |
| SMS provider/DLT delays or fraud (SMS pumping) | OTP slips; unexpected bills | Start paperwork now; daily cost cap and rate limits are part of the design |
| LibreOffice parses hostile files | Largest new attack surface (K-17) | Same sandbox rules, extra time/memory limits, malicious-sample tests, ADR-0026 |
| Embeddings and graph strain the small database | Slow search for a large coaching | Smaller vectors, exact search first, load test (K-08) on the server before and after |
| AI diagrams look right but are physically wrong | Teaching wrong content | Spike with you as judge, never auto-attached, human check required, labelled as AI-made |
| Bulk actions bypass rules by accident | Permission or review rules skipped | Bulk calls the same service as the single action; tests compare both paths |
| Scope creep from "just one more AI feature" | Phase never ends | Each milestone design note lists "Not in this milestone"; PRs stay under ~400 lines |

## 10. Likely new ADRs

| ADR | When | Subject |
|---|---|---|
| 0028, 0029 | M9 | Legacy Word conversion in the sandbox (amends 0024); equations converted by our own converter (planned as 0026) |
| 0027 | M8 | Platform-admin two-factor and recovery rules |
| 0030 | M10 | Concept graph: edges, cycle rule, merge by redirect (was planned as 0028; 0028 and 0029 went to M9) |
| 0031 | M11 | Embeddings: pgvector, provider operation, dimensions, tenant rules |
| 0032 | M12 | Diagram output format and sanitising (after the spike) |
| 0033 | M13 | SMS/OTP provider, limits, cost cap |
| 0034 | M13 | One-time dataset copy: what is copied, consent, audit |

## 11. Decisions for you

| # | Question | My recommendation | Why it matters |
|---|---|---|---|
| **D1** | **Order of milestones** (section 4) | Accept M8 to M13 as written | M8 is free of outside dependencies and starts immediately |
| **D2** | **Start SMS provider and DLT registration now?** (B-03) | **Yes, start now**, in parallel; I list what is needed once you choose to go ahead | It is the longest wait and is not code |
| **D3** | **Server size** for LibreOffice and vector search | Keep `t4g.small` until measured in M9/M11; decide then | Avoids paying for capacity we may not need |
| **D4** | **Embeddings:** provider key and size | Use the coaching's own key (OpenAI or Google), reduced size (about 768, half precision), exact search first | Cost and disk; Anthropic alone cannot do this |
| **D5** | **G-08 adaptive layouts:** build or skip | **Decide after the real cost per page is measured** (the Phase 1 open item); skip if it is already small | A cost optimisation for a cost not yet seen |
| **D6** | **Diagrams:** do the spike first, build only after your go/no-go | Yes, spike first | Quality is unproven; the spec says so |
| **D7** | **Coaching copy (A-08):** what is copied, and whose consent | Taxonomy, current published question versions, their passages and diagrams; **not** drafts, prompts, glossary, AI settings, uploads, originals, users. Platform admin runs it **only on written request of both owners**, logged | Ownership of content between two businesses is a business and legal question, not mine to guess |
| **D8** | **Concept merge:** re-tag old questions, or redirect on read | Redirect on read; old published revisions untouched; new revisions use the target | Published versions are immutable (ADR-0020) |
| **D9** | **Gated features:** may I build G-10 and A-08 flagged off before the lawyer confirms? | Yes, flagged off, and flags cannot be turned on without your explicit word | Lets the review take its time without stalling the phase |
| **D10** | **Anything to add or drop** (for example pull B-03 forward, or drop H-12 until later) | none | Your call: you know the coaching's priorities |

## 12. What happens next

1. You answer D1 to D10 (a short list of letters is fine) or change this page.
2. I write the **M8 design note** (E-03, D-17, B-12, H-16) in the same format as M6's, and stop for your approval.
3. After approval, M8 is built in small PRs, with tests, docs and demo notes, as in Phase 1.

Nothing in Phase 2 starts before step 1 and an approved design note.
