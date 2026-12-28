# M16 Design Note: past-year papers of JEE Main and JEE Advanced

> Status: **Accepted, 2026-12-28.** The owner chose D1 (coaching copies, tagged) and asked Claude to settle the rest;
> D2 to D7 are the recommendations below, for the owner to review. Scope widened the same night to NEET past papers.
> Requirements: **C-13** (source catalogue, "PYQ paper"), **D-15** (PYQ exam, year, date, shift, paper code),
> **F-01** (bank filter "PYQ"), **L-03/L-04** (extras and flags), **L-07** (loader pattern) · ADRs 0005 (tenant
> isolation), 0016 (content format), 0035 (extras and labels).
>
> Terms: a **PYQ** is a question from a past exam paper. A **shift** is one sitting of JEE Main (two a day).
> A **bundle** is one paper made ready to load: a `paper.json` plus its figure pictures.

## 1. Goal

Every JEE Main and JEE Advanced paper in the Master bank, **word for word**, each question labelled with its exam,
year, date, shift (Main) or paper (Advanced), number in the paper and official answer, so that one paper can be pulled
up again and its questions reused in a test paper or copied into a variant. A suspected error in a paper is
**flagged, never corrected**.

## 2. How a paper becomes a bundle (outside the app)

The papers are pictures in PDFs (NTA prints every question as an image), so they are typed, not converted:

1. **Parse** the official PDF: question ids, types, sections, stem and option images, option ids (NTA format).
2. **Attach the official key**: NTA maps question id to correct option id, so the key needs no guessing.
3. **Type** each question into content blocks (ADR-0016): text, LaTeX equations, tables, figures cropped from the page.
   The typist also works the question out and notes whether the official answer agrees.
4. **Second check** by a different reader, character by character against the page, before the paper counts as done.
5. **Validate** every question with the bank's own validator; build the bundle.

The bundles and the papers stay out of this repository (AGENTS.md §3: no real content in the repo).

## 3. What the loader does (`qbank load-pyq`)

`qbank load-pyq --bundle DIR [--dry-run]`, in the Master, as its Owner, through the same services as the editor:

- **Exam** "JEE Main" / "JEE Advanced" found or added (C-13). **Source** of kind `PYQ_PAPER`, one per paper, e.g.
  "JEE Main 2026 (02 Apr Shift 1)" or "JEE Advanced 2026 Paper 1".
- Each question a **draft** with `metadata`: `is_pyq`, `exam_id`, `exam_year`, `exam_date`, `exam_shift`,
  `paper_code`, `source_id`, `source_note` (D-15), and the syllabus labels the loader can match by name (§4).
- **Notes** (extras, L-03): `src.name` (the source name: the test paper creator's source filter then offers each paper),
  `src.pyq.question_no`, `src.pyq.section`, `src.pyq.official_id`, `src.pyq.option_ids`, `src.pyq.marks`,
  `src.pyq.text_source`, `src.pyq.answer_source`, `src.pyq.checked`.
- **Flags** (L-04), note-only so they never block: `flag.pyq_suspect` (the question looks wrong), `flag.pyq_answer_doubt`
  (our working disagrees with the official key), `flag.pyq_key_bonus` / `flag.pyq_key_dropped` (the official key gave
  marks to all or dropped it), `flag.pyq_tags_unmatched`.
- **Re-runnable**: each question is remembered by `pyq:<exam>:<date>:<shift>:<official id>` in `dataset_ids`, so a
  second run skips it. Never publishes.

## 4. Decisions for you

| ID | Question | Proposal |
|---|---|---|
| **M16-D1** | Some years have only coaching or memory-based copies (Main 2022-2024, Jan 2025, Jan 2026) | **Decided by the owner:** use NTA's own copy wherever one exists; otherwise load the coaching copy, name it in `src.pyq.text_source` and add the note-only flag `pyq_coaching_copy` ("wording may differ from NTA's paper"). The same rule holds for NEET |
| **M16-D2** | Hindi too? | English only for now; NTA's Hindi copy can be added later as a translation (L-06 families) |
| **M16-D3** | Solutions? | Answers only, from the official final keys. No coaching solutions (they are not the paper, and are someone else's work) |
| **M16-D4** | Syllabus labels | The typist proposes class, subject, chapter, topic, concepts, difficulty and Bloom; the loader matches them by name in the Master catalogue and leaves anything unmatched blank with `flag.pyq_tags_unmatched` and the proposed names in a note |
| **M16-D5** | Suspected errors | Note-only flags (§3): the question stays as printed and can still be used; you review them with the bank's flag filter. **Amended 2026-12-28:** when the answer comes from a coaching copy and the check disputes it, `pyq_answer_doubt` is stored as a *blocking* flag, so `publish-loaded` leaves that question as a draft until someone reviews it (a wrong key is worse than a missing one). Answers from NTA's or IIT's final keys stay note-only |
| **M16-D6** | Publish? | Load as drafts; publish with the existing `qbank publish-loaded` once a paper's labels are complete |
| **M16-D7** | Bold words in a question | The content format has no bold (ADR-0016), so bold words become plain text |

## 5. Build order (one pull request each)

| Slice | What | How it is tested |
|---|---|---|
| 16a | This note | review |
| 16b | `qbank load-pyq`: exams, sources, drafts, notes, flags, figures, dry run, re-run | integration tests on a synthetic bundle (no real paper in the repo) |
| 16c | Bank filter by source (pull up one paper), if the test paper creator's source filter is not enough | API + web tests |

Loading into the live database is the owner's step, after the bundles are checked.
