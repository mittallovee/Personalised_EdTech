# ADR-0034: A one-time copy of a coaching's published dataset is read and written in two separate transactions, with no link left behind
- Status: **Accepted** (owner approved the M13 design, decisions M13-D5 to D9, 18 Dec 2026) · Date: 2026-12-26 · Requirement A-08 · Design note [M13](../m13-design-note.md) §5

## Context
The platform owner can give a coaching a one-time copy of another coaching's published questions and syllabus (A-08). Every table is
protected by row-level security per coaching (ADR-0005), and the copy must leave **no person's data** and **no link back** to the
source (M13-D7, D9).

## Decision
- **Two tenant contexts, never one.** The engine reads a chunk of the source inside a transaction scoped to the source coaching, keeps it
  in memory, then writes it inside a transaction scoped to the target coaching, through the same services a person uses (as the target's
  Owner, M13-D8). No session ever sees two coachings, so row-level security stays as it is and no new database role or policy is needed.
- **What is copied** is M13-D5: the latest published version of each question, the passages they sit under, their pictures (new files
  under the target's own keys), their syllabus labels and concepts, the syllabus tree, concepts with their aliases, other-language names
  and approved prerequisite links, and the exam names. Retired items are not copied; a merged concept is copied as the concept it was
  merged into. **Source (publisher) names and a question's source note are never copied** (M14-D6, owner answer 5, which replaces that
  part of M13-D5).
- **Matching by name.** A syllabus item, concept or exam whose name already exists in the same place in the target is used, not
  duplicated, so a coaching that already has the starter syllabus gets one tree. A label of a question that points at something not
  copied (retired) is left empty; the question arrives as a draft and its checks show the gap.
- **No link back.** The map from source ids to new ids lives only in memory during a run; nothing in the target stores a source id or a
  source user id. Codes are new (ADR-0011). Every question arrives as an unreviewed draft (M14-D14).
- M14's scope choices (subjects, chapters, types, with or without solutions) and the copying of registered labels (M14-D4) are added in
  14h, on top of this engine.
- The engine is a plain function the batch job (13f) calls; the taxonomy and questions modules each own the reading and writing of their
  own tables (`copy.py`, exported through `public.py`), and a small `datasetcopy` module only orchestrates.

## Consequences
+ Isolation is proven by the same rules as everywhere else; the tests of M13-D9 check counts, the absence of source user ids and
  foreign keys across coachings, and that the source is unchanged.
+ Copying again into the same target reuses its syllabus instead of duplicating it.
- A chunk is held in memory between the two transactions (200 questions and their pictures at most).
- Questions are copied, not shared: a later fix in the source does not reach the target (that is the point of "one-time").

## Alternatives considered
- **One transaction with a platform role that bypasses row-level security:** simpler code, but one bug could write across coachings.
- **A database function that copies rows directly:** fast, but it would skip the services' checks and audit events, and copy user ids.
