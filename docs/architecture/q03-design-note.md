# Q-03 Design Note: free rule checks on save

> Requirement **Q-03** (added by the owner on 2026-12-12). No migration, no new dependency, no web change.

## 1. Goal
Catch certain and likely mistakes instantly and for free, before a person sends a question for review
or pays for an AI run.

## 2. What already existed
Answer format, option count and ids, numerical format (two decimals, range order), matching mappings
and label checks were already findings. This adds only what was missing.

## 3. What is added
The codes in [question-findings.md](./question-findings.md#mistakes-seen-from-the-content-alone-q-03).
They are pure functions in `questions/rule_checks.py`, run by `validate_content`, so save, read,
submit, bulk actions, imports and AI outputs all see them.

## 4. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | Identical options are an **error** (blocks submit); same number, identical statements and a solution naming another option are **warnings** | No correct question has two identical choices; the others depend on wording |
| 2 | Letter case is significant, spacing is not | `mW` and `MW` differ |
| 3 | Only identical options or mappings stop an AI run (solve, verify, translate) | Verify exists to fix other mistakes, so they must still reach it |
| 4 | The solution check reads English only | It is a hint; a missed warning costs nothing |

Already published questions are unchanged: findings are computed on read, never stored.

## 5. Tests
`tests/unit/test_rule_checks.py`; `tests/integration/test_ai_solve_verify.py` (a refused run never reaches the model).
