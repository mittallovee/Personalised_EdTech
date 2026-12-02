# M9 Design Note: Ingestion at scale

> Status: **Approved by the owner on 2026-12-02 with all recommendations (M9-D1 to M9-D7). Built in the cloud session: 9a to 9j (see §12, with the deviations listed there); not yet run against real papers, a real model or the real server (§12 "Not verified").** Second milestone of Phase 2
> ([Phase 2 plan](./phase-2-plan.md), D1 to D10 accepted 2026-12-01; **D5 there says G-08 is decided after the real cost per page is
> measured**). Starts after M8 is merged.
> Requirements: **G-07** (answer-key and solution files paired to the paper), **G-02** (legacy `.DOC`, converted in the sandbox),
> **D-06** (MathML paste and import), **G-05** (handwriting: measure and tune), **G-08** (adaptive layout patterns: **conditional**, §3 M9-D6)
> · ADRs 0007, 0009, 0016, 0020, 0023, **0024** (sandbox) · **new ADR-0028 (written in 9a): legacy `.doc` conversion in the sandbox**; the equation converter is decided in 9c and recorded as **ADR-0029**
> (the Phase 2 plan listed one ADR as 0026; 0027 is taken by the second factor, so these are 0028 and 0029)
> Not in M9: original deletion and the storage dashboard (G-10, M13), semantic duplicates (F-04, M11), AI diagrams (H-12, M12), a second
> extraction engine, anything for students.
>
> Terms: **sandbox** is the locked-down container that opens uploaded files (no network, read-only, own database login; ADR-0024).
> **LibreOffice** is a free office program; run without a screen it can turn `.doc` and `.docx` into PDF. **OMML / MathML** are the two XML
> ways equations are written (Word's own, and the web standard). **Golden set**: pages whose right answers a person fixed, to score the AI with.
> Numbers marked "my proposal" are choices you may change; I have **not** measured anything on real papers yet.

## 1. Goal

Today a coaching uploads a paper and gets candidates; the answers on them are only what the page itself printed. In real use the **answer key
and the solutions are separate files**, old papers are `.doc`, Word papers carry equations, and some pages are handwritten. M9 makes the pipeline
cope with all of that and **tells you honestly how well it does**: more of the work done by AI, every doubtful match still visible, nothing published.

## 2. What you will be able to do at the end of M9

1. Upload a **paper, its answer key and its solution file** (together or one after another). They are **grouped**: the screen shows
   "Paper / Key / Solutions" with the evidence ("both say *JEE Main 2024 Shift 1*"), and you can drag a file to another group or role.
2. On each candidate, see the **key's answer and the solution beside what the page printed**, with where each came from (file, page). A
   disagreement or a missing answer is flagged. **One click** copies the key's answer into the question; a preview first for "use all
   that agree". Unmatched key lines and unmatched questions are listed, never dropped.
3. Upload a **legacy `.doc`**: it is converted to a PDF **inside the sandbox** and then read like any PDF.
4. **Paste MathML** (from a web page or Word's "Copy as MathML") into an equation box, or import a Word file whose equations are Word's own,
   and get **LaTeX** (the format questions already use); anything that cannot be converted is kept as a flagged picture, as today.
5. Run `qbank ingest-measure` per kind of sample (printed, scanned, photo, handwritten) and see **numbers per kind**, including **cost per page**,
   in the sign-off page. That is the evidence for the handwriting tuning, and for deciding G-08.

## 3. Decisions for you (change them by editing this note)

| # | Question | Recommendation | Why it matters |
|---|---|---|---|
| **M9-D1** | **`.doc` approach.** (a) LibreOffice turns it into a PDF in the sandbox, the vision model reads the pages; (b) a text-only converter (loses tables, equations, pictures); (c) refuse `.doc` and ask for `.docx` | **(a)** | Faculty have many old `.doc` papers; (a) keeps layout and equations. The cost is a big program that reads hostile files (§7) |
| **M9-D2** | **Sandbox size.** LibreOffice needs more memory and image space than the 1 GB / 1 CPU sandbox and the small server comfortably give | Keep **1 GB** for rendering PDFs and pictures; run LibreOffice only through a **separate, even more limited** step (own time limit, 1.5 GB, one at a time). **Measure on the real server first (9b)**; if it does not fit, move the server to `t4g.medium` (about US$8 to 12 more a month with the night stop, my estimate) | The AWS box has 2 GB for everything. I will not guess |
| **M9-D3** | **Equations: which converter?** (a) our own small converter, Word's OMML to LaTeX through the standard MathML in between (b) a conversion program such as Pandoc (c) LibreOffice's own rendering to PDF and reading the picture | **A short evaluation first (9c) on 30 equations from your papers; I pick the best that scores well and write it up in ADR-0029.** Default if none is good enough: (c) for `.doc`, and for `.docx` keep today's flagged picture | The requirement says "conversion needs evaluation"; I will not pick on a hunch |
| **M9-D4** | **What a key's answer does.** (a) Only a **suggestion** next to the page's own printed answer, copied in by a click; (b) filled in automatically when the key is clear | **(a).** "Use all that agree" is one button with a preview | Human QC stays authoritative (H-15); a mis-matched key must never silently become the answer |
| **M9-D5** | **How files are grouped.** (a) AI proposes a group from each file's title, header and what it contains, a person can fix it; (b) the person always groups by hand | **(a), and the person can always fix it** (the spec says pairing is not a prerequisite for processing) | Saves the most work; a wrong group is visible and cheap to fix |
| **M9-D6** | **G-08 adaptive layouts: build or not.** Phase 2 D5: decide after the real cost per page is measured | **The M9 plan ends with a measurement (9j) and a go/no-go on this page; G-08 is not in the 9a to 9k list.** Rule of thumb I propose: build it only if **page reading is more than about a third of a coaching's AI spend** *and* the measured cost per page is **at least about 3 times** that of the cheapest model that scores as well. Otherwise a cheaper model or Economy mode for known layouts is a better first step | Avoids building a cache for a cost nobody has seen |
| **M9-D7** | **Sample papers.** Needed before tuning: at least 2 papers each with a separate key (one with solutions too), one `.doc`, one `.docx` with equations, one handwritten page, one phone photo | You upload them in a test coaching (the M6 sample set can be extended). **9a to 9h do not wait for them; 9i and 9j do** | Without them nothing can be measured |

## 4. Modules and where the risk sits

| Piece | Where | Risk |
|---|---|---|
| Groups and roles | `modules/ingestion` (new `groups.py`, `grouping.py`) | A wrong match must be visible, never silent; groups never cross coachings |
| Key and solution reading | `ingestion/extract` (schema and prompt **v2**), `ingestion/pairing.py` | The prompt change moves every score: it needs its own golden-set run (K-14) before merging |
| `.doc` conversion | `ingestion/render/legacy.py`, the sandbox compose service | The largest new attack surface (K-17): needs ADR-0028 and a threat-model section |
| Equations | `ingestion/render/equations.py` (sandbox, OMML) and `questions` paste endpoint (MathML text) | Untrusted XML: no external entities, size and depth limits; output only LaTeX the renderer already accepts |
| Measurement | `ingestion/golden*.py`, `qbank ingest-measure` | Reports must not claim accuracy beyond the sample |

The import rule of M6 stays: only `render/` opens documents; the API process only sniffs the first bytes and stores.

## 5. Data (migrations 0051 onwards; each table has `organization_id`, forced RLS, composite tenant keys)

| Table or change | Holds |
|---|---|
| `ingest_groups` | One paper and its related files: coaching, label (read from the files, editable), created by (AI or a person), revision |
| `ingest_group_files` | `group_id`, `file_id` (a file is in at most one group), **role** `PAPER`, `KEY`, `SOLUTIONS`, `MIXED` or `OTHER`, `source` (`AI` or `PERSON`), the **evidence** (short text and the page it came from), who changed it last |
| `ingest_key_entries` | One line read from a key or solution page: file, page, the **printed question number** and section, the answer text or solution text, confidence, the run that read it |
| `ingest_candidates` + columns | `printed_number` and `section` (what the page printed, as text), `key_entry_id` (the paired entry), `pairing` (`NONE`, `MATCHED`, `CONFLICT`, `AMBIGUOUS`), `key_answer` and `key_solution` as **suggestions** (never written into `content`) |
| `ingest_files.kind` | gains `DOC`; a new `ingest_files.converted_from` text for the conversion step (kept so the original stays the evidence) |
| `golden_sets.kind` | `PRINTED`, `SCANNED`, `PHOTO`, `HANDWRITTEN`, `OTHER`, so scores can be reported per kind |

Pairing never edits an upload, a page picture or what the model read: it only adds links and suggestions, so everything stays traceable.

## 6. How each piece works

### 6.1 Reading keys and solutions (G-07)

- **Extraction prompt v2** asks, per page, what it is (`QUESTIONS`, `ANSWER_KEY`, `SOLUTIONS`, `MIXED`, `OTHER`), the **printed number** of each
  question, the paper's **title or code** if a header shows one, and, on key and solution pages, the **entries** (number, answer or solution text).
  A key is a table or a list; both are read. The model is told never to compute an answer. One more output field per question, and the page
  reading still goes through the same orchestrator, budget and ledger (H-15).
- **Roles** come from what the pages say (the majority of a file's pages) and are shown with the evidence. A file with pages of both kinds is `MIXED`.
- **Grouping** (D5): files uploaded in one batch, or within an hour by one person, are compared by paper title/code, subject and numbering range.
  Two files with the same title where one reads as a paper and one as a key form a group. **Numbers alone never join files**: "question 1 appears in
  two papers" is exactly the case the spec warns about. Anything doubtful stays ungrouped and says why.
- **Matching** is deterministic and cheap, done after the readings, with no AI call: within a group, a candidate gets the key entry with the same
  printed number and section. `MATCHED` needs exactly one entry; two entries with different answers is `CONFLICT`; none is `NONE`; a number
  that appears twice in the paper is `AMBIGUOUS`. Where the page also printed an answer and it **differs** from the key, that is shown as a conflict
  too. Keys without a paper line and papers without a key are listed in the group.
- **Correcting** a role or moving a file to another group re-runs matching **for that group only**, keeps every person's edits to candidate content,
  and keeps old suggestions in the history so a correction can be understood later (spec: "visible provenance").

### 6.2 Legacy `.doc` and equations (G-02, D-06)

- `sniff` learns the old Word header (a 512-byte-aligned "compound file", bytes `D0 CF 11 E0 A1 B1 1A E1`). That header is shared with old Excel
  and PowerPoint files, so **the sandbox checks the file really is a Word document** before converting, and refuses the others plainly.
- The conversion runs **only** in the sandbox, as a separate job with its own limits (time 120 s, memory, one at a time, a fresh empty profile
  folder in memory, macros and links off, **no network**), and produces a PDF that then goes through today's PDF path. The original stays the evidence.
- **MathML paste** (an equation box on the question screen): the text goes to an API endpoint that parses it with `defusedxml` (already a dependency, and what the Word reader uses; no entities, no
  external files), at most 20 KB and a fixed depth, converts to LaTeX, and **checks the LaTeX with the same validator the editor uses**. If conversion fails the
  person is told which part and the box stays as typed.
- **Word's own equations (OMML)** in a `.docx`: converted in the sandbox by whichever converter M9-D3 chooses; on failure the equation is kept as a flagged picture, as today.

### 6.3 Measuring (G-05, and the evidence for G-08)

- Golden sets get a **kind**. `qbank ingest-measure` prints per kind: questions found against expected, field-level agreement, the share of
  handwritten pages flagged, and **tokens, calls and cost per page** (separately for reading and for everything else), so a number never claims more than it measured.
- The sign-off page gets a table of measured numbers per kind and model. **Targets are set after the first run**, not before (my proposal:
  I then propose a floor per kind, and a prompt or model change must show it did not get worse on the same sets before it merges, as K-14 already requires).
- A page that the model marks `handwritten` stays flagged for review. Tuning means changing the wording, the picture size and the model, one thing at a time, with the score before and after in the PR.

## 7. The sandbox and the threat model (K-17)

LibreOffice is a large program that opens files made by strangers, so this is the highest-risk part of M9 and is **not** done until:

1. **ADR-0028** is written (done in 9a) and the [uploads threat model](./threat-model-uploads.md) has a section for it (macros, external links, embedded OLE objects,
   `file://` and `http://` references, decompression bombs, a document that never finishes).
2. The conversion step runs with: no network (already true), a read-only filesystem except a small in-memory scratch folder, all capabilities dropped,
   a CPU and memory cap, a wall-clock kill, **headless with macros and links switched off**, and a fresh user profile per run.
3. Tests with hostile samples (T79): a `.doc` with a macro, with an external link, an OLE object, a huge page, an endless table, a corrupted header, an
   old Excel file renamed `.doc`; each ends as a plain failure of that one file, the container is unharmed, and no network call is attempted.
4. The memory and time are measured **on the real server** (D2) and written in the demo notes.

## 8. Who may do what

| Action | Faculty | Admin / Owner | Platform admin |
|---|---|---|---|
| Upload files, see the group of their own files, move a file between the groups of their own files | Yes | Yes (everyone's) | Acting |
| Use a key's answer on a candidate they review | Yes | Yes | Acting |
| Change a group's label, merge or split groups of others | If granted *edit others' questions* | Yes | Acting |
| Paste MathML | Yes (anyone who can edit the question) | Yes | Acting |
| Measure, mark golden sets | No | Yes | Acting |

Everything is resolved on the server on every request, as everywhere (B-10).

## 9. Web

**Uploads** gains a group view (Paper, Key, Solutions, with the evidence and a "Move to…" menu); **Extraction review** shows the key's answer and the
solution under the page's own answer, a coloured state (matched, conflict, none, ambiguous), and the "Use the key's answer" button with a preview for
"use all that agree"; the question editor's equation box gets "Paste MathML". All through `/api/v1` with the generated client; no matching rules in the web.

## 10. Tests that prove M9 (continuing the T-numbers: M8 ended at T74)

| # | Test | Type |
|---|---|---|
| T75 | **Reading v2:** the schema accepts page kinds, printed numbers, key and solution entries; a page that is only a key creates entries and no candidates; prompt injection in a key page is data | integration (fake provider) |
| T76 | **Matching:** exactly one entry matches; a duplicate number is `AMBIGUOUS`; two different answers `CONFLICT`; the page's own answer that differs from the key is flagged; the same number in two unrelated papers never joins them | integration |
| T77 | **Grouping and correction:** AI proposal from titles; a wrong group is moved and only that group is re-matched; a person's candidate edits and old suggestions survive; tenant isolation of every new table (automatic) | integration |
| T78 | **Use the key:** one click writes the answer into the question through the same checks as a typed answer; "use all that agree" previews and skips conflicts; permissions; a stale candidate cannot be applied twice | integration |
| T79 | **Hostile `.doc`:** the list in §7 point 3; an old Excel file renamed `.doc` is refused; nothing leaves the sandbox | integration (sandbox) |
| T80 | **MathML:** a table of known inputs gives known LaTeX; entities, a 10 MB string, a deep nest and a non-MathML document are refused; the result passes the editor's validator | unit and integration |
| T81 | **Measurement:** the harness reports per kind and cost per page on the fake provider; a prompt change shows before and after (K-14) | integration |
| T82 | **Browser journey:** upload a made-up paper and its key together (demo provider), see the group, review a candidate with the key's answer, correct a wrong pairing, use the key | e2e |

**What cannot be tested in CI:** how well the real models read keys, equations and handwriting on real papers. That is measured by you on your
samples (D7) with `qbank ingest-measure`, and reported honestly in the sign-off page.

## 11. Hardening items due with M9

K-17 (ADR-0028, threat-model section, hostile-sample tests); K-14 for the v2 prompt; K-06 metrics for conversion time, failures and group states; the
restore drill gains the new tables automatically (it compares policies and rows); the security checklist and the sandbox section of `aws-deploy.md`
are updated with the measured memory.

## 12. Work plan (pull requests, each under about 400 changed lines of code)

| PR | What | Tests |
|---|---|---|
| 9a ✅ | ADR-0028; threat-model section (§6 of the uploads threat model, U19 to U27); `.doc` sniff (header only) behind the flag `ingest_legacy_doc`; `ingest_files.kind DOC` (migration 0051) | T79 (part) |
| 9b ✅ | LibreOffice in the sandbox image, the conversion step with its limits, measured on the server; `.doc` to PDF to pages | T79 |
| 9c ✅ | Equation evaluation: 30 samples, the three converters, a short written result; choose in ADR-0029 | evaluation notes |
| 9d ✅ | MathML paste endpoint and the OMML path in the sandbox (whichever 9c chose); web "Paste MathML" | T80 |
| 9e ✅ | Extraction prompt and schema **v2** (page kind, printed number, title, key entries) with the golden-set before/after | T75, T81 (part) |
| 9f ✅ | Groups: tables, roles, AI proposal, the routes to read and correct them | T77 |
| 9g ✅ | Matching and the suggestion fields; re-matching on correction | T76 |
| 9h ✅ | "Use the key's answer" and "use all that agree" | T78 |
| 9i ✅ | Web: group view and the key beside the candidate | unit |
| 9j ✅ | Golden-set kinds, per-kind report with cost per page, the sign-off table; **the G-08 go/no-go note** | T81 |
| 9k ✅ | M9 demo notes ([m9-demo.md](../operations/m9-demo.md)), T82 journey, review pass | T82 |

**What differs from the plan above (all built as the recommendations said, except these):**

- **Visibility of groups:** admins (`MANAGE_INGEST`) see every group, faculty only their own uploads. The note said `EDIT_OTHERS`; ingestion has its own permission and that is the one used.
- **Grouping is by title only** (the cleaned printed title), not by title plus an upload time window: a window grouped unrelated files and split related ones.
- **Two key lines that disagree are AMBIGUOUS, not CONFLICT.** CONFLICT is only "the key and the page's own printed answer disagree"; with two disagreeing key lines no line is picked at all.
- **Equations (9c, ADR-0029):** our own converter won on a 43-equation corpus we made (not from your papers; D7 is still open). For `.doc`, equations are read from the PDF by the vision model, not converted.
- **Migrations:** 0051 (kind DOC), 0052 (key entries and page kind), 0053 (groups), 0054 (pairing), 0055 (golden-set kind). M8's second-factor migration is 0049 and the AI quality one 0050; the local session's 0048 is still to merge (see the handoff note).
- **9d** pastes MathML through a stateless `POST /api/v1/equations/from-mathml` (anyone who may write questions), not through the question save, so the editor can show the result before it is kept. It does not run the editor's validator on the result; the question's normal checks run when it is saved.
- **9j** reports per kind and prints the sign-off table, but "reading as a share of a coaching's AI spend" (the first G-08 condition) is read by a person from the usage page; there is no code for it. The table in [m9-measurements.md](../operations/m9-measurements.md) is empty.

**Not verified (say so, do not assume):** the sandbox Docker image with LibreOffice was never built (no Docker where this was written) and CI has not run (it runs on pull requests); LibreOffice time and memory were not measured on the real server (a tiny local `.doc`: about 0.5 s, about 174 MB; not representative); the hostile `.doc` samples of T79 (macro, link, OLE object, huge page, endless table) are not written, only the individual controls are tested; prompt `extract-v2` has no real-model golden score (K-14); the Semgrep community rules could not be fetched here.

9a to 9d and 9e to 9i are independent strands (a `.doc` strand and a keys strand); I would build the keys strand first because it helps every upload, and the
`.doc` strand next. **9j needs your samples (D7).**

## 13. What I need from you before 9a starts

1. **Approve this note** (or change it) and answer **M9-D1 to M9-D7**. "Accept the recommendations" is a valid answer.
2. **Sample papers** (D7), whenever you can: they decide how useful 9i and 9j are, but nothing before 9i waits for them.
3. M8 merged first (this milestone builds on its two-factor sign-in and the review rules it adds).
