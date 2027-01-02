# M15 Design Note: the test paper creator

> Status: **Approved by the owner on 2026-12-26, with all the proposals (M15-D1 to D7); the JEE Main and NEET presets were checked against NTA's bulletins on 2026-12-28 (JEE Main 2021 split from 2022-24).** Built in slices 15a to 15e (26 Dec 2026).
> Requirement: **J-01** (test builder, planned for P3), brought forward at the owner's request; it grows the quick test
> builder of M14 14i (**L-10**). · ADRs 0005 (tenant isolation), 0016 (content format), 0020 (frozen revisions) · a new
> (Word copies with pandoc, slice 15e).
>
> Terms: a **pattern** (also "blueprint") is how many questions of each type a paper has and what they score. A **preset**
> is a ready-made pattern for a real exam. A **shortage** means the bank has fewer matching questions than asked for.

## 1. Goal

Make a test paper in one screen: choose the exam pattern, subjects, classes, chapters, difficulty and sources; look at the
drawn questions and swap any; download the paper, the answer key and the solutions as PDF or Word.

## 2. The screen, in order

1. **Pattern.** JEE Main, NEET, JEE Advanced or your own. For an exam: the year, and Paper 1, Paper 2 or both.
2. **What to test.** One or more subjects; Class 11, 12 or both; **full syllabus** or any number of chapters.
3. **How many from each chapter.** Split equally by default. Any chapter's number can be typed over; the others share
   the rest, and the screen shows how many are still to be placed.
4. **Question types.** The preset's rows (type, how many, marks right, marks wrong). Change any number, change a type,
   remove a row or add one. A changed preset is labelled "Custom".
5. **Difficulty and sources.** Easy, Medium or Hard, with the percentages shown and editable. Sources: **any** by
   default, or tick some.
6. **Preview.** Every question, with **Swap** (same chapter, type and difficulty) and **Remove**. Then **Save**. **Show** opens a question (or **Show all questions**) with its passage and its right answer marked, as
   the paper will print it (2027-01-01).
7. **Download.** Paper with answer key (PDF), solutions booklet (PDF), and an editable Word file.

## 3. Decisions for you

| ID | Question | Proposal |
|---|---|---|
| **M15-D1** | Which exam presets? | JEE Main 2025-27, 2022-24 and 2021 (split on 2026-12-28); NEET 2025-26 and 2021-24; JEE Advanced every year from 2020 to 2026, Paper 1, Paper 2 or both (section 4) |
| **M15-D2** | What does "equal" mean when it does not divide? | Each subject's total is split over its chosen chapters; the spare questions go to the chapters with the most questions in the bank |
| **M15-D3** | What are Easy, Medium and Hard? | Questions score 1 to 10: easy is 1-3, middle 4-6, hard 7-10. **Easy** paper 60/30/10, **Medium** 30/50/20, **Hard** 10/40/50 (percent easy/middle/hard) |
| **M15-D4** | What if the bank runs short? | Never fill silently. Say which chapter and type is short and by how many, and offer: take from the other chosen chapters, or allow a nearby difficulty |
| **M15-D5** | Repeat questions across papers? | By default, leave out questions used in your saved papers; a tick box allows them |
| **M15-D6** | Difficulty and concept tags are AI-made and unreviewed. Use them? | Yes, and the preview shows each question's difficulty so you can swap a wrong one |
| **M15-D7** | How are the Word and PDF files made? | PDF: the existing print page, laid out like the exam, saved from the browser. Word: a converter (pandoc) on the server, so equations stay editable in Word |

**How the places are laid out (2027-01-01):** each chapter keeps its number of questions (M15-D2), but which types
and difficulties it is asked for follows what it holds, so that chapters trade places before anything is called short.
A shortage is therefore reported only when no such trade could fill the paper.

## 4. Presets (per subject)

**JEE Advanced**, read from the official question papers on jeeadv.ac.in. Marks are right / wrong. "Multi" means one or
more options are correct and has part marks.

| Year, paper | Section 1 | Section 2 | Section 3 | Section 4 |
|---|---|---|---|---|
| 2026 P1 | 4 single (+3/-1) | 4 multi (+4/-1) | 4 numerical (+4/0) | 4 matching (+4/-1) |
| 2026 P2 | 4 single (+3/-1) | 5 multi (+4/-1) | 5 numerical (+4/0) | 4 numerical in 2 pairs (+2/0) |
| 2025 P1 | 4 single (+3/-1) | 3 multi (+4/-2) | 6 numerical (+4/0) | 3 matching (+4/-1) |
| 2025 P2 | 4 single (+3/-1) | 4 multi (+4/-2) | 8 numerical (+4/0) | none |
| 2024 P1 | 4 single (+3/-1) | 3 multi (+4/-2) | 6 integer (+4/0) | 4 matching (+3/-1) |
| 2024 P2 | 4 single (+3/-1) | 3 multi (+4/-2) | 6 integer (+4/0) | 4 numerical in 2 paragraphs (+3/0) |
| 2023 P1 | 3 multi (+4/-2) | 4 single (+3/-1) | 6 integer (+4/0) | 4 matching (+3/-1) |
| 2023 P2 | 4 single (+3/-1) | 3 multi (+4/-2) | 6 integer (+4/0) | 4 numerical in 2 paragraphs (+3/0) |
| 2022 P1 | 8 numerical (+3/0) | 6 multi (+4/-2) | 4 matching (+3/-1) | none |
| 2022 P2 | 8 single digit 0-9 (+3/-1) | 6 multi (+4/-2) | 4 single (+3/-1) | none |
| 2021 P1 | 4 single (+3/-1) | 6 numerical on 3 stems (+2/0) | 6 multi (+4/-2) | 3 integer (+4/0) |
| 2021 P2 | 6 multi (+4/-2) | 6 numerical on 3 stems (+2/0) | 4 single on 2 paragraphs (+3/-1) | 3 integer (+4/0) |
| 2020 P1 | 6 single (+3/-1) | 6 multi (+4/-2) | 6 numerical (+4/0) | none |
| 2020 P2 | 6 single digit 0-9 (+3/-1) | 6 multi (+4/-2) | 6 numerical (+4/0) | none |

2020 to 2022 were added on 2026-12-26 at the owner's request, read from the official papers on jeeadv.ac.in (each
subject's section boxes; Mathematics, Physics and Chemistry have the same pattern).

**JEE Main** and **NEET**: checked on 2026-12-28 against NTA's information bulletins (JEE Main 2021, 2023 Session 2 and 2027; NEET 2023 and 2026). The first version, taken from coaching websites, had JEE Main 2021 wrong: that year a wrong integer answer lost no marks, so 2021 is its own preset now.

| Preset | Per subject | Marks |
|---|---|---|
| JEE Main 2025-27 (Physics, Chemistry, Maths) | 20 single, 5 integer | +4/-1 |
| JEE Main 2022-24 | 20 single, then 10 integer of which the student answers 5 | +4/-1 |
| JEE Main 2021 | 20 single (+4/-1), then 10 integer of which the student answers 5 | integer +4/0 |
| NEET 2025-26 | 45 Physics, 45 Chemistry, 90 Biology, all single | +4/-1 |
| NEET 2021-24 | per subject 35 single, then 15 of which the student answers 10 | +4/-1 |

A section with a choice (JEE Main 2021-24, NEET 2021-24) has an **Answer any** number. The paper prints the choice and
counts only the answered questions in its maximum marks (fixed 2026-12-28).

## 5. What limits the first version

- **Biology:** the dataset has none, so a NEET paper has only Physics and Chemistry until Biology questions arrive.
- **Diagrams:** only text questions are loaded. Picture questions come after this screen (owner, 2026-12-26).
- **Paragraph pairs** (2024 and 2023 Paper 2, 2026 Paper 2 section 4, 2021 both papers): offered only when the bank has enough linked
  pairs; until then the row is drawn as ordinary numerical questions and says so.
- **Sources:** 50 names in the dataset; one of them ("Master folder (path not resolved)", 15,403 questions) says nothing
  and is shown as "Unknown source". Questions loaded before 2026-12-26 get their source name in a one-time update.
- **Hard papers:** about one question in eleven scores 7 or more, so a Hard paper on a few chapters may run short
  (M15-D4 then applies).

## 6. Build order (one pull request each)

| Slice | What | How it is tested |
|---|---|---|
| 15a | Drawing: chapter quotas, pattern rows, difficulty mix, sources, earlier papers; shortage report | Same seed, same paper; quotas add up; another coaching's questions never appear |
| 15b | The screen, steps 1 to 5, with the presets | Unit tests for the split; browser test makes a paper |
| 15c | Preview with swap and remove | A swap keeps chapter, type and difficulty band |
| 15d | Print layout: coaching name, instructions, sections, answer key, solutions | Browser test of the print page |
| 15e | Word download (ADR first) | The file opens and its equations are Word equations |

No new table is expected: a saved paper already keeps its recipe and the exact version of each question. The one-time
source-name update (section 5) is a small command run on the server.
