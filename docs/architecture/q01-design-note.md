# Q-01 Design Note: two-model answer check

> Requirement **Q-01** (added by the owner on 2026-12-12). Migration 0059.

## 1. Goal
Two different AI models solve a question on their own. An answer that disagrees with the stored key
goes to a person.

## 2. How it works
`POST /api/v1/questions/{id}/answer-checks` with two model ids runs SOLVE twice (ordinary runs, marked
as tests so they can never be applied; budget, cost and history as usual), compares each answer with
the key and records one `answer_checks` row. Reviewers see open disagreements under **Review** and
close them with a note.

## 3. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | No fallback model in these runs | A fallback could make both answers come from one model |
| 2 | The two model names must differ | "Two different models"; refused before anything is paid for |
| 3 | A disagreement is listed; the question's state is not changed | A model can be wrong; only a person moves a question (H-04) |
| 4 | One disagreement lists it, even if the other run failed | A doubt goes to a person |
| 5 | A later check never closes an earlier disagreement | Re-running until a model agrees must not clear it |
| 6 | An unreadable answer or key counts as disagreeing | The same |
| 7 | Numerical: the model's answer must lie wholly inside what the key accepts | Matches how a student's answer is marked |

## 4. Not in this change
Checking is started by a person, one question at a time, because it costs two paid runs. Running it
automatically for every question (on submit, or in bulk through the job queue) needs the owner's
decision on spending.

## 5. Permissions
Starting: anyone who may use AI and open the question. Listing and closing: people who may see the
review queue. Row-level security keeps each coaching to its own checks. Audit: `ANSWER_CHECKED`,
`ANSWER_CHECK_RESOLVED`.

## 6. Tests
`tests/unit/test_answer_compare.py`, `tests/integration/test_answer_checks.py`,
`apps/web/tests/answer-check.test.ts`.
