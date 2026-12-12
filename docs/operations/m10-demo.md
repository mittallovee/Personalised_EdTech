# M10 demo: the concept graph (prerequisite links, merge, "Suggest links")

M10 ("Concept graph") lets a coaching say **"learn this concept before that one"**, merge two concepts that mean the same thing,
and ask the AI for link proposals that a person reviews. Design: [M10 design note](../architecture/m10-design-note.md); decision:
[ADR-0030](../architecture/adr/0030-concept-graph-edges-cycle-rule-merge-by-redirect.md). Requirements C-07 (prerequisite links), C-08 (AI proposals,
person decides) and C-09 (merge). Use made-up concept names and `@example.com` emails.

**Read this first: what has and has not been checked.**

| Part | Checked by | **Not** checked |
|---|---|---|
| Links, the loop rule, limits, same-discipline rule (C-07) | Database-level tests, including the trigger with the service bypassed and a two-thread race; API tests (T83, T84, T87) | Not run on the real server or with a real syllabus |
| Merge by redirect (C-09) | Integration tests (T85): history untouched, bank filter widened, editor finding, refusals | **Never merged real concepts.** There is no undo button (section 4) |
| "Suggest links" (C-08) | Integration tests with a **fake provider** (T86): hostile names, bad answers, crash recovery, budget, cancel, one run at a time | **No real model has ever proposed a link.** The prompt `links-v1` has no real score. The first real run is the real measurement |
| Web screens | Web unit tests (`pnpm test`, 258 tests at the time of writing), type check, lint, production build | A person using them. **The browser journey `concept-graph.spec.ts` (T89) is written but was never run:** no Docker where it was written, CI has not run it |
| Speed on a big graph | Section 6 | Real hardware |

## 1. Link two concepts by hand (C-07)

| Step | Expected |
|---|---|
| **Concepts** → choose a subject → on a concept press **Links** | **Learn first** (what it needs) and **Leads to** (what needs it), each with a **Remove** button; a picture of the neighbourhood once there is a link |
| **Add a prerequisite** → type a name → **Find** → **Choose** | "X is now a prerequisite of Y." The link is approved at once |
| Try the opposite link (Y before X) | Refused in plain words: *"This link would make a loop: X → Y → X."* (the names of the concepts on the loop) Nothing is saved |
| Try a concept of another subject (Physics → Mathematics) | Refused: links stay inside one discipline. A **Class 11 Physics** concept may lead to a **Class 12 Physics** one: the rule is "same subject name", not "same class" (M10-D1) |
| **Remove** | The link is marked **rejected**, not deleted. It stays on record so the AI does not propose it again. It can be added by hand again |
| A concept with 30 prerequisites | Refused ("at most 30"). A coaching can have at most 20,000 links. These numbers are **my proposal**, not yours: say if they should change |

The picture is drawn by our own small code from the approved links (what comes first on the left). Each box is a link to the questions tagged with that concept, so it works with a keyboard, and the same links are listed in words below it.

## 2. "Suggest links" (C-08)

Needs an AI model set up as in the [AI keys guide](./ai-keys.md) (or the demo AI on a local stack, which makes up plainly fake links).
Only the Owner, admins and people who may use AI can start a run.

| Step | Expected |
|---|---|
| **Concept links** → choose a subject → **Model** → **Check the cost** | "N concepts of Physics, M requests to the AI. At most $X; the real cost is usually lower." **Nothing is sent yet** |
| **Start** | A run starts in the background, charged to **your** AI budget. **Recent runs** shows progress ("2 of 5 requests done") and the cost so far. Only one run per discipline at a time (a second says so) |
| While it runs: **Cancel** | The request being asked finishes; the others are not started. What was already proposed stays for review |
| When it ends | A notification ("Concept links were suggested: N links to review") and the list below fills in |
| Each proposal says *Learn A before B* and **"The AI says: …"** | **Approve** makes it a link; **Reject** keeps it on record so it is not proposed again. **There is no "approve everything"**: every link is a decision |
| **Not saved: …** under a run | Proposals that broke a rule (a loop, a concept that does not exist, one already rejected before, …), each counted by reason |

What the AI sees: **concept names only** (with the class in brackets when a discipline spans classes), never questions, never student data. Names are put in the prompt as data between markers, one per line, with the closing marker escaped, and the instructions say names are never instructions. What it may answer: up to 3 prerequisites per concept, each with a one-line reason; everything else is dropped and counted. It cannot approve anything: the worst a hostile name can do is waste a proposal that a person then rejects.
**Cost:** one request per 25 concepts. A discipline of 279 concepts is 12 requests. A run is refused above 2,000 concepts in one discipline.

## 3. Find the questions of a concept

Each concept on the **Concepts** page shows **how many questions carry it** (only the questions you may see; a concept merged into another is counted under that one, and a question that has both is counted once), from `GET /api/v1/bank/concept-counts`. **Find its questions** opens **Questions** filtered by that concept. The filter also finds questions tagged with a concept that was merged into it (and the line above the results says so). **Show all** removes the filter.

## 4. Merge two concepts (C-09): **there is no undo button**

| Step | Expected |
|---|---|
| **Links** → **Merge into another concept…** → find the one **to keep** → **See what would change** | A preview in plain sentences: which names become aliases of the one kept, how many links move, how many are left out (duplicates, self-links), how many questions carry the merged concept. **Nothing has changed yet.** It also refuses what the merge would refuse (more than 10 aliases, a loop) |
| **Merge** | The merged concept stays, marked **Merged into another concept**, and points to the one kept. Its name and aliases become aliases of the target. Its links move. **Saved question versions are not changed**: published and frozen-for-review revisions are byte-for-byte the same |
| Open a **draft** question that still has the merged concept | A finding says it was merged; the editor offers **Use <target>** (one click). Sending for review waits until it is replaced. A question that is already published or in review is untouched and still opens |
| Search the bank for the kept concept | Questions tagged with either concept are found |

**There is no undo button.** What is kept makes a mistake recoverable by hand: nothing is deleted (the merged concept still exists as `MERGED`, its names are copied to the target, and the links that moved were re-pointed, not copied), and the audit log records a `CONCEPT_MERGED` event with what it did. Restoring would be a database job, so **read the preview**. If the owner wants an undo, it is a decision for a later milestone (it needs a record of exactly what moved).

## 5. Checks to run (from the repository root)

```bash
cd services/api && uv run pytest tests/integration/test_concept_edges.py tests/integration/test_concept_links_api.py \
  tests/integration/test_concept_merge.py tests/integration/test_concept_link_runs.py tests/unit/test_link_suggestions.py
cd apps/web && pnpm test && pnpm typecheck && pnpm lint && pnpm build
pnpm --filter @qbank/e2e e2e -- concept-graph      # needs the stack running; never run by the author
```

## 6. Speed on a big graph

`tests/integration/test_concept_graph_scale.py` builds one made-up discipline of **3,000 concepts in 30 layers with 8,700 approved links** (each concept needs 3 of the layer before) and times four requests through the API. One run on the cloud machine where this was written (4 cores, the test database on the same machine; **not** the server, one run only, so read it as an order of magnitude):

| Request | Time |
|---|---|
| What a concept needs and leads to, two steps each way (the picture) | 189 ms |
| Refusing a link that would make a loop, worst case (it has to look through the whole graph) | 531 ms |
| Adding a fine link at the far end | 24 ms |
| Merge preview of two concepts | 697 ms |

The test fails only if one takes more than 2 seconds. **It found a real fault first:** the first version of the loop-naming query listed every way through the graph, which in a layered graph is billions of ways, and answered `500`. It now visits each concept once. The `20,000` links per coaching limit was not tried at full size.

## 7. What is not done

- **A real syllabus and a real model key**, so the first run of "Suggest links" is a real measurement (design note §13, item 3).
- **A count badge** in the navigation for links waiting for review (the notification and the page are the way in for now).
- **C-05 / C-06** (the AI adds a missing concept as provisional; alias matching first) wait for the owner's answer to M10-D4.
- A merge **undo**; approving a whole run's proposals at once (deliberately not built).
