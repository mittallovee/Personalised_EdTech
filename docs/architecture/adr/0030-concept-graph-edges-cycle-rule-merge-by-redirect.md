# ADR-0030: Concept graph: prerequisite links, a loop-free rule kept by the database, and merge by redirect
- Status: **Accepted** (owner approved the M10 design note with all recommendations, M10-D1 to D8, 2026-12-07) · Date: 2026-12-07 · Requirements C-07, C-08, C-09 · Builds on [ADR-0005](./0005-tenant-isolation.md) and [ADR-0020](./0020-review-workflow-bound-to-a-frozen-revision.md)

## Context
Faculty want to say "learn concept A before concept B" (C-07), see that graph (C-08), and merge two concepts that mean the same thing without breaking old questions (C-09).
Three things can go wrong silently: a **loop** (A before B before A), a link between **unrelated subjects**, and a merge that **rewrites history**. Two admins can also act at the same moment.
The rules must hold whatever code path writes the link, so they live in the database as well as in the service.

## Decision
1. **A link is one row** in `concept_edges`: `prerequisite_id` → `dependent_id`, a `state` (`PROPOSED`, `APPROVED`, `REJECTED`), a `source` (`AI` or `PERSON`), a short `reason`. Coaching-owned, with forced row-level security and composite foreign keys, so a link can only join two concepts of its own coaching.
2. **One row per pair, whatever its state.** A rejected link stays, so the AI is never asked to propose it again. **Links are never deleted:** "remove" sets `REJECTED`, and the app role has no `DELETE` right. (The M10 note's `DELETE` route becomes a `reject` of an approved link.)
3. **Same discipline (M10-D1).** The two concepts' subject nodes must have the same name key (Class 11 Physics → Class 12 Physics is allowed; Physics → Mathematics is not).
4. **No loops among approved links.** Only `APPROVED` links count; proposed and rejected ones are only suggestions. The rule is checked when a link is inserted or **becomes** approved (a recursive query from the dependent to see if it reaches the prerequisite). The service does the check first for a friendly message; the **trigger** `concept_edges_guard` repeats it, so no other path can break it. Both concepts must be `ACTIVE` when a link becomes approved; a concept retired later keeps its links.
5. **One writer at a time per coaching.** The trigger takes a transaction-level advisory lock named `concept-links:<organization id>` before it checks. Without it two admins approving "A before B" and "B before A" together would each see no loop and both succeed. The service takes the **same lock name** (exclusive, re-entrant in one transaction), so it never waits on itself. It deliberately is not the importer's syllabus lock: taking a shared lock and then an exclusive one on the same key can deadlock.
6. **Limits** (so one coaching cannot fill the table): at most 30 live (not rejected) prerequisites into one concept and 20,000 links per coaching, in the trigger.
7. **Errors carry the rule's name** (`concept_edges_no_cycle`, `_same_discipline`, `_active`, `_most_per_concept`, `_most_per_coaching`, `_not_itself`), as a check violation, so the API can answer each with its own plain sentence.
8. **Merge by redirect (C-09, M10-D2, 10c; migration 0057).** A merged concept keeps its row and id and gets state `MERGED` and `merged_into_id` (set exactly when merged, never to itself). The database keeps the target in the **same subject node** (a composite foreign key) and **active and not itself merged** (a trigger). The service keeps the redirect **one step deep**: merging Y into X also points everything that pointed at Y at X. In one transaction under the syllabus, link and subject locks:
   - Y's **name and aliases become X's aliases** (at most 10 in all, else the merge is refused); the name-clash check ignores merged concepts' names, which now belong to X;
   - Y's **links move to X**. A link that would join X to itself, or repeat a pair X already has, is **dropped**: marked `REJECTED` and left on Y (links are never deleted); of two copies of a pair the stronger state (approved, then proposed, then rejected) stays. A move that would make a **loop** (or pass the 30-per-concept limit) refuses the whole merge, naming the loop. Moving a link does not ask its other end to be active, so the active check of the link table applies when a link is added or changes state, not when an end is replaced;
   - **saved question versions are never touched** (ADR-0020); a merged concept cannot be changed, retired or merged again (`CONCEPT_MERGED`);
   - **reads follow the redirect** through the taxonomy module's `public.py` (`with_merged`, `redirects`): the bank's concept filter finds what is tagged with X or anything merged into X, and asking for the merged Y finds the same;
   - **a draft that still uses Y gets the finding `CONCEPT_MERGED` (level error)**: it cannot be sent for review, and a question already under review fails the publication checklist, until the person picks X (M10-D3). Versions already published are not re-checked;
   - the **preview** runs the very same steps inside a savepoint and rolls them back, so it shows exactly what the merge would do and refuses what it would refuse;
   - the audit event `CONCEPT_MERGED` records both ids and the counts. There is no un-merge button.
9. **The graph is information only (M10-D8):** it does not validate questions, change tagging, or reach students.

## Consequences
- The database is the last line of defence: tests write links straight to the table (test file `test_concept_edges.py`) and show the rules hold, including the two-writer race.
- The link table has no history of its own; who decided and when are kept on the row, and each decision also writes an audit event (10b).
- A merge is not undone by a button. Because history is untouched and the old id stays as a redirect, an undo is a new merge/split operation if ever needed; not built now.
- The per-coaching lock serialises link writes of one coaching only; other coachings and all reads are unaffected. Link writes are rare admin actions.
- Alternatives not chosen: a graph database or library (a second store to run and secure for 20,000 rows at most); checking loops only in the service (a second code path or a script would bypass it); deleting links (the AI would propose them again, and the audit trail would have gaps).
