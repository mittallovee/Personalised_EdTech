# Q-05 Design Note: misconception tags on wrong options

> Requirement **Q-05** (added by the owner on 2026-12-12). No migration, no API shape change.

## 1. Goal
Each distractor names the mistake it targets.

## 2. Shape
An option may carry `misconception`: text of at most 200 characters, beside `id` and `content` (or
`mapping`). The content schema version stays 1: the field is optional and older questions are valid
as they are.

## 3. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | Free text, not a fixed list | A trap is specific to its question; a fixed list can be added later |
| 2 | Never required | Existing questions must not become unfinished |
| 3 | Once one wrong option has a tag, the others get a warning; a tag on a correct option too | Finds half-done work without blocking |
| 4 | Removed from the question before a model is asked to solve it | Only wrong options are tagged, so tags would give the answer away |
| 5 | Not part of the duplicate check, search or student preview | It is about the question, not of it |

## 4. Not included
AI suggestions of tags; showing them in the Q-06 export (add once both are merged).

## 5. Tests
`tests/unit/test_misconceptions.py`, `apps/web/tests/misconception.test.ts`.
