# Q-02 Design Note: syllabus coverage map

> Requirement **Q-02** (added by the owner on 2026-12-12). No migration, no new dependency.

## 1. Goal
Show where the bank is thin.

## 2. What it shows
For one subject: a row per active concept (including those with no question) and a column per
difficulty, with a choice of format. Thinnest concepts first. `GET /api/v1/bank/coverage`.

## 3. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | Published, not archived questions only | The map is of the usable bank |
| 2 | By main concept | Counting other concepts too would count a question twice |
| 3 | One language at a time (English by default) | A translation is not new coverage |
| 4 | Read from the bank index | Kept up to date by every change |

## 4. Limits
Questions with no difficulty count in the total but in no column. No target numbers, so nothing is
called "enough".

## 5. Tests
`tests/integration/test_coverage_map.py`, `apps/web/tests/coverage.test.ts`.
