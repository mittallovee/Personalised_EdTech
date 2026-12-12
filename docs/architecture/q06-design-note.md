# Q-06 Design Note: HTML with inline MathML export (QBG format)

> Requirement **Q-06** (added by the owner on 2026-12-12). No migration, no new dependency.

## 1. Goal
Turn published questions into one HTML page with native MathML that can be pasted into QBG software:
the reverse of the M9 equation converter (ADR-0029).

## 2. What it does
`POST /api/v1/questions/export/qbg` with up to 100 question ids returns the page; the button
**Export HTML** on a published question downloads one. Each question is followed by its solution
(correct answer and detailed solution), with anchors both ways. No script, style sheet, external font,
data attribute or image of an equation; pictures travel inside the page.

## 3. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | Our own LaTeX-to-MathML converter (`core/latexmathml.py`) | The same choice as ADR-0029, for the same reasons |
| 2 | An equation it does not know refuses the whole export and names the question | A wrong equation in an exported paper is worse than no paper |
| 3 | Owner and admins only, and audited (`QUESTIONS_EXPORTED`) | It takes questions with answers out of the bank |
| 4 | Published questions only; one with a correction in progress is refused | Only checked text leaves |
| 5 | Passage questions are refused for now | The passage would be missing |

## 4. Not included
"Effective approach" and per-option wrong-answer analysis (not stored; Q-05 adds the mistake each
wrong option targets), Word output, choosing many questions from the bank screen.

## 5. Tests
`tests/unit/test_latexmathml.py` (includes the M9 equation corpus),
`tests/integration/test_question_export.py`, `apps/web/tests/export.test.ts`.
The page has not been tried in the owner's QBG software.
