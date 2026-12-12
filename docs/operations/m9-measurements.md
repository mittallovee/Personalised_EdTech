# M9 measurements: how well pages are read, what it costs, and the G-08 decision

Nothing on this page has been measured yet. **No real paper has been read by a real model in this project**, so every number below is
empty on purpose. The tools to fill it in are built (M9 9j); the owner's sample papers (design note D7) are what is missing.
Real coaching content stays out of the repository: only the numbers go in here.

## 1. What to prepare (once)

1. In a test coaching, upload the sample papers: printed, scanned, a phone photo, one handwritten page, a `.docx` with equations, and (when `ingest_legacy_doc` is on) a `.doc`.
2. Review them properly and **accept** the questions that are right after your corrections. Only accepted questions count as the key.
3. Collect them into golden sets, **one set per kind of paper** (the API takes `kind`: `PRINTED`, `SCANNED`, `PHOTO`, `HANDWRITTEN`, `OTHER`):
   `POST /api/v1/ingest/golden-sets` with `{"name": "Printed physics", "kind": "PRINTED"}`, then add the accepted questions to it.

## 2. Measure

On the server (or your PC) with the coaching's key stored, run once per model you want to compare. The command calls the real provider and costs real money:

```bash
docker compose run --rm -e MIGRATION_DATABASE_URL=... migrate \
  qbank ingest-measure --organization <coaching id> --all --provider openrouter --model <model id> \
  --price-in <usd per million in> --price-out <usd per million out>
```

(`MIGRATION_DATABASE_URL` is the table-owner connection, as in the [M6 demo notes](./m6-demo.md#measure).)

- `--price-in/--price-out` are used **only** when the provider does not report a cost for a call (OpenRouter does). Give both or neither. Without them, and without a provider figure, the cost shows **"not known"**, never zero.
- `--set "<name>"` (repeatable) measures chosen sets instead of all.
- The command prints, per kind: questions found against the key, how many are entirely right (type, text, options, answer), the share the model marked as handwriting, pages read (one call each),
  tokens per page and cost per page, and then a ready-made table row per kind.

A measurement costs about *pages read × cost per page* in real provider charges (the command prints the total). The reading is **not** counted against anyone's AI budget in the app.

## 3. The numbers (fill in; one row per kind and model)

| Date | Kind | Model | Questions | Found | Entirely right | Handwriting flagged | Pages | Tokens per page (in/out) | Cost per page |
|---|---|---|---|---|---|---|---|---|---|
| _not measured_ | PRINTED | | | | | | | | |
| _not measured_ | SCANNED | | | | | | | | |
| _not measured_ | PHOTO | | | | | | | | |
| _not measured_ | HANDWRITTEN | | | | | | | | |

**Targets are set after the first run, not before** (design note §6.3). Then a prompt or model change must show it did not get worse on the same sets before it merges (K-14).
Prompt `extract-v2` (M9, reads page kinds, printed numbers and key lines) has **never been scored against a real model**; the first run is also its first check against `extract-v1`.

## 4. G-08, adaptive layouts: decision rule (M9-D6)

G-08 (remembering the layout of a coaching's papers so a page is read cheaper) is **not built**. Build it only if **both** hold:

1. **Page reading is more than about a third of a coaching's AI spend.** Read it from the AI usage page for a month with real use: spend on reading uploads against everything else.
2. **The measured cost per page is at least about 3 times** that of the cheapest model that scores as well on the table above for the same kind.

If either fails, the first step is a cheaper model or Economy (half-price batch) for known layouts, not a cache.

| Question | Answer |
|---|---|
| Reading share of a coaching's AI spend | _not measured_ |
| Cost per page, best model vs cheapest model that scores as well | _not measured_ |
| **Decision** | **Undecided. No data yet. Do not build G-08.** |
