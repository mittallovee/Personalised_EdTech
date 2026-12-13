# Q-04 Design Note: past-paper trends

> Requirement **Q-04** (added by the owner on 2026-12-12). No migration, no new dependency.

## 1. Goal
Show how much each chapter and concept weighed in JEE Main, JEE Advanced or NEET, year by year.

## 2. What it counts
Published, not archived questions in the coaching's bank marked past-year, with the chosen exam and a
year. Each counts once for its chapter and once for its main concept. It reads the bank index, which
every change already keeps up to date.

## 3. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | One language at a time (the asked one, else English, else the most common) | A translation is a separate question with the same labels and would double the weight |
| 2 | Published only | A draft's labels are not yet checked by a person |
| 3 | Counts and share of the year, not marks | Marks per question are not stored |
| 4 | Any exam in the coaching's list, not only the three named | Exams are the coaching's own catalogue |

## 4. API and screen
`GET /api/v1/bank/trends?exam_id=&subject_id=&language=`; screen **Past papers**: two tables (chapters,
concepts) with a column per year. Every member who may open the bank may see it.

## 5. Limits
It is only as complete as the past papers in the bank, and the screen says so. Two copies of one
past question in one language count twice (the duplicate check is what prevents them).

## 6. Tests
`tests/integration/test_past_paper_trends.py` (counting rules, another coaching sees nothing),
`apps/web/tests/trends.test.ts`.
