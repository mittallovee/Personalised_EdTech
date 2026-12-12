# Q-08 Design Note: template numericals

> Requirement **Q-08** (added by the owner on 2026-12-12). Migration 0061 (after Q-07's 0060).

## 1. Goal
Write a physics numerical once with value ranges and an answer formula; make many versions with
calculated answers.

## 2. How it works
A template is an ordinary numerical or integer draft whose text holds `[[name]]`. Beside it are
the range of each name and the formula. **Preview** shows values and answers; **Make these
drafts** creates them. A seed makes the drafts the same as the preview.

## 3. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | The formula is parsed and worked out in `core/formula.py`, never run as code | It is user input |
| 2 | `Decimal` throughout, including the trigonometry | No floating point for answers |
| 3 | Numerical answers are rounded to 2 places, exact mode; integer types keep only whole results | The formats of D-07; other rounding can be edited on the draft |
| 4 | A text with placeholders cannot be sent for review (`TEMPLATE_PLACEHOLDER`) | A template is not a question a student could answer |
| 5 | Each version is a normal draft and goes through review | A formula can be wrong |
| 6 | At most 6 names, 50 versions at a time, 10,000 values per name | Bounded work per request |

## 4. Limits
Versions read alike, so the duplicate check (D-16) may hold them back at review; change the wording
or confirm they are distinct. Versions are not linked back to the template in the data (only in the
audit log). Units, ranges as answers and formulas over more than one answer are not covered. 
version is not written into the copy of an image.

## 5. API
`GET` and `PUT /api/v1/questions/{id}/template`, `POST /api/v1/questions/{id}/template/versions`.

## 6. Tests
`tests/unit/test_formula.py`, `tests/integration/test_question_templates.py`,
`apps/web/tests/template.test.ts`.
