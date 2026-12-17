# Q-07 Design Note: reviewer routing

> Requirement **Q-07** (added by the owner on 2026-12-12). Migration 0060 (after Q-01's 0059).

## 1. Goal
Route review items by subject, show wait times and reviewer speed, flag items that sit too long.

## 2. Decisions
| # | Decision | Why |
|---|---|---|
| 1 | An Owner or admin gives members subjects; the queue has **My subjects only** | Routing without taking anything away from anyone |
| 2 | An assignment grants no permission | Permissions stay with roles and grants (B-10) |
| 3 | Flag after 3 days at one step | A first fixed value; make it a setting if coachings need different ones |
| 4 | Speed = median time from an item starting to wait to that person's step, last 30 days | From the append-only decisions, so nothing new is recorded |
| 5 | Speed is shown to the Owner and admins only | It is about people |

## 3. Not included
Automatic assignment to one person, reminders or notifications for overdue items, working-hours
arithmetic (nights and weekends count).

## 4. API
`GET /api/v1/review/queue?mine=true` (rows carry `overdue`), `GET /api/v1/review/reviewers`,
`PUT /api/v1/review/reviewers/{user_id}/subjects`.

## 5. Tests
`tests/integration/test_reviewer_routing.py`, `apps/web/tests/reviewers.test.ts`.
