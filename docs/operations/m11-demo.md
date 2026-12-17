# M11 demo: Find similar and Make variants

M11 adds **Find similar** (questions close in meaning to one question, F-04) and **Make variants** (the AI proposes new questions on the
same idea, a person keeps the good ones as drafts, H-11). Design: [M11 design note](../architecture/m11-design-note.md); decision:
[ADR-0031](../architecture/adr/0031-embeddings-with-pgvector.md). Use made-up questions and `@example.com` emails.

**Read this first: what has and has not been checked.**

| Part | Checked by | **Not** checked |
|---|---|---|
| Embedding in the background, cap, budget, archive (11c) | Integration tests with a fake provider (T90) | **No real OpenAI or Google call has been made.** The request shapes follow the providers' documents |
| Find similar (11d) | Integration tests with hand-written vectors (T91, T92), including two coachings with identical questions | The closeness words ("very close" below 0.10, "close" below 0.25) are **not measured** on a real model |
| Preparing the bank, stop, delete (11e) | Integration tests (T93) | A worker restart in the middle of a real run |
| Make variants and keeping them (11f, 11g) | Integration tests with a scripted provider (T94): bad answers, copies, labels from the model, hostile text, cancel, out of date, idempotent keep | **No real model has written a variant.** The prompt `variants-v1` has no real score |
| Web screens (11h, 11i) | Web unit tests, type check, lint, production build, and the browser journey `apps/e2e/tests/similar-and-variants.spec.ts` (T99) with the demo provider | A person using them with a real model |
| Speed and size (T95) | Section 5 | The `t4g.small` server |

## 0. Before the first deploy that carries migration 0064

pgvector must be offered by the live database. In AWS, open **RDS → Query editor** (or `psql` from Session Manager) and run
`SELECT name, default_version FROM pg_available_extensions WHERE name = 'vector';`. It should show version 0.7 or newer. The deploy's
migration rehearsal (K-19) stops the deploy safely if the extension cannot be created.

## 1. Switch Find similar on (admin)

| Step | Expected |
|---|---|
| **Admin → AI → AI keys**: store an **OpenAI or Google** key, then refresh that provider's models and turn on an embedding model (for OpenAI `text-embedding-3-small`) | The model shows in the list |
| **Find similar** section: tick **On**, choose the model, keep the cap at US$ 5, **Save** | "Saved." The section says who is charged and how many questions are ready. The text explains that question text (drafts too) goes to that provider with your key |
| Save any question | A few seconds later it is "prepared" (the worker embeds it) |
| **Check the cost of preparing the bank** | "N questions to prepare, costing at most US$ X." Nothing is sent yet |
| **Prepare the bank** | Progress: "Preparing the bank: 40 of 120 questions ready." **Stop preparing** stops after the batch being sent |
| Set the cap very low and prepare again | It stops and says it reached this month's cap |
| Switch **Off**, then **Delete what was prepared** | "Deleted what was prepared for N questions." (Refused while on.) |

## 2. Find similar (anyone who can use the bank)

| Step | Expected |
|---|---|
| Open a prepared question | **Similar in meaning** lists the closest questions you may open, closest first, each "Very close", "Close" or "Related", with a link |
| An admin opens the same question | Also sees the distance number |
| A question saved seconds ago | "This question is still being prepared… Check again in a minute." |
| Find similar off | "Find similar is switched off for your coaching…" |
| Another person's private draft | Never listed |

## 3. Make variants (anyone allowed to use AI and create questions)

| Step | Expected |
|---|---|
| Question → **AI** tab → **Make variants**: 3, same format, difficulty empty; **Check the cost** | "3 variants, costing at most US$ X, charged to you." Nothing is sent yet |
| **Start** | "Making variants: 1 of 3 done." while it runs; **Stop** stops the ones not yet asked |
| When it ends | Each proposal is shown **beside the question**, with **Keep variant N**. Any that was not kept says why ("it was the same as this question", "it did not pass the question checks", …) |
| Tick two → **Create drafts** | "Made draft AB12CD34." with links. Each is **your draft**, private, with this question's labels; nothing is submitted |
| Open a new draft | "Variant of XY98ZW76 (version 1)" under the title |
| Edit the source, then try to keep another proposal | "This question changed since the variants were made. Ask for new ones." |

## 4. What I need from you

1. An **OpenAI or Google key** in a test coaching and a few hundred questions, to see whether "very close" and "close" mean what a teacher thinks.
2. One real **Make variants** run on a question you know well, to judge the quality (the prompt has no real score yet).
3. Confirm that a draft's text going to the embedding provider on every save is acceptable (M11-D8, the switch screen says so).

## 5. Speed and size (T95)

Exact search (no index), made-up vectors of 768 half-precision numbers, measured on a developer machine on 17 Dec 2026:

| Vectors | Table size | One search |
|---|---|---|
| 50,000 | 83 MB | about 0.03 to 0.05 s |
| 100,000 | 158 MB | about 0.05 to 0.06 s (0.09 s on one CPU core) |

The `t4g.small` server will be slower, but a coaching would need far more than 100,000 questions before an index is worth its cost.

## Trying it on your PC without a real key

With `AI_DEMO_PROVIDER=true` (local development only, as in the M5 demo), the demo provider answers both parts: its
**Demo embedding** model (listed under OpenAI and Google) prepares the bank, and **Make variants** gets made-up variants
that are the question with its stem marked "(demo variant N)". The demo only makes variants in the question's own format;
each variant asked for in another format shows "was not kept: the AI provider did not answer". The browser journey uses exactly this.
