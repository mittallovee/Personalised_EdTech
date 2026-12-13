# M12 Design Note: AI diagrams

> Status: **Approved by the owner on 2026-12-13, with all the recommendations (M12-D1 to D7). Nothing is built yet.** (written 2026-12-13). Fifth milestone of Phase 2
> ([Phase 2 plan](./phase-2-plan.md); **D6 there, accepted: a spike first, the build only after your go/no-go**).
> Requirement: **H-12** (AI diagram generation and editing, P2). Reference input only: `docs/spec-v1/docs/AI_DIAGRAM_ASSISTANCE.md`.
> · ADRs 0005 (tenant isolation), 0016 (question content), 0020 (frozen revisions), 0023 (AI keys), 0024 (untrusted files)
> · **new ADR-0032 (written after the spike): how a diagram is described, checked and drawn**
> Not in M12: a drawing editor where you drag shapes, diagrams made automatically for uploaded or new questions, redrawing figures during ingestion (the scanned figure is kept as it is), video or animation, anything for students.
>
> Terms: a **spike** is a small throwaway experiment that answers one question before we commit to building. **Raster** means a picture made of pixels (PNG, JPEG); **vector** means a picture made of
> shapes (lines, circles, text) that stays sharp at any size. **SVG** is the web's vector file format; it is text, and it **can contain scripts and links**. A **sanitiser** removes or refuses
> everything that is not on an allowed list. Numbers marked "my proposal" are choices you may change; **no model has drawn anything for this project yet**.

## 1. Goal

A teacher asks for a figure ("a 2 kg block on a 30 degree incline, show the forces"), looks at what comes back, and either puts it into the question or throws it away. They can also ask for a
change to a figure ("make the angle 45 degrees", "label the normal force N"). The AI never adds a figure by itself, never replaces an original, and never marks anything as checked.

## 2. The one thing that is not known

Whether today's models draw physics figures **correctly enough to save a teacher time**. A force arrow pointing the wrong way or a wire joined at the wrong place looks tidy and is still wrong.
So M12 is in two parts with a stop between them: **the spike** (12a to 12c), your judgement, and only then **the build** (12d to 12h).

## 3. What the code already says (these shape the plan, please read)

| Finding | Effect on the plan |
|---|---|
| **Pictures are PNG, JPEG or WebP only**, checked from their bytes and re-encoded; **SVG is refused** (threat T29) | Whatever the AI produces is turned into a **PNG on our server** and goes through that same door. No new picture type reaches the browser, the editor, the export or a future student app |
| **A question's figure is an `image` block** holding a picture's id, a caption and alt text | Using a diagram means adding one such block. The renderer does not change |
| **Published versions are frozen** (ADR-0020) and a picture's bytes are never replaced (D-07) | A changed diagram is always a **new picture**; a published question gets it only through "start a correction" |
| **An AI call can already send pictures** (`StructuredRequest.images`, used to read uploaded pages) and returns JSON that must match a schema | "Describe the drawing as data" needs no new provider code. Changing a scanned figure can show the model the figure |
| **The AI never applies its own work** (runs produce candidates a person applies) and every call is metered against the person's budget | Diagrams follow the same path: cost first, run, preview, then a person presses **Use this picture** |
| **There is no drawing or SVG library** in the service (Pillow is there; no fonts are bundled by us) | The drawing approach needs a bundled font with Greek letters and sub/superscripts (DejaVu Sans, free licence; I will check the licence text in 12a) |

## 4. Decisions for you (change them by editing this note)

| # | Question | My recommendation | Why |
|---|---|---|---|
| **M12-D1** | **Which approaches the spike tries.** (a) the model describes the figure as **a list of shapes** in our own small format, and our code draws it; (b) the model writes **SVG**, our sanitiser checks it, our server turns it into a PNG; (c) an **image model** paints the PNG | **(a) and (b) in code.** For (c), you paste the same 15 requests into your AI provider's own chat page and put the pictures beside ours: no code, same judging | (c) needs new provider code, its labels are often wrong (my general knowledge, **not tested here**), and a painted picture cannot be edited exactly. If it clearly wins by hand, we add it to the spike |
| **M12-D2** | **Never run code the model writes** (Python plotting, TikZ and the like) | **Yes, never** | AGENTS.md: never execute content from AI output. It is not tried in the spike either |
| **M12-D3** | **Who judges, and the pass mark** | **You**, seeing each picture next to its request, without being told which approach made it. An approach passes if **at least 9 of the 12 new figures are usable as they are or with one small change** (my proposal). I report how many were **physically wrong** separately | One person, one session. A blind comparison keeps the result honest |
| **M12-D4** | **What is sent to the model** | The stem, the options and your instruction. **Not the answer key or the solution** | A figure in the question must not give the answer away. A solution figure (with the solution sent) can be added later |
| **M12-D5** | **Where a diagram can go** (build) | The stem, an option or the solution of an **editable** question, where you choose. Alt text is proposed by the model and **you confirm it** | A published question needs a correction first, as for any change |
| **M12-D6** | **Changing figures** (build) | Figures the AI made: change the stored description and draw again. **Uploaded or scanned** figures: "redraw with this change", showing the model the picture, **only if the spike shows it works** | Redrawing a scan is the hardest case; it should earn its place |
| **M12-D7** | **If neither approach passes** | **Stop M12** after the spike, keep the report, move to M13 | A feature teachers must correct every time is worse than none |

## 5. The spike (12a to 12c)

**The set (15 requests, made-up, no real coaching content):** 3 free-body diagrams, 3 circuits, 3 ray-optics figures, 3 graphs, and 3 **changes** to an earlier figure (one of them to a scanned
hand drawing that I will draw myself). They live in the repository as a small text file, so the same set can be run again when a better model appears.

**Approach (a), the shape list.** A fixed set: line, arrow, rectangle, circle, arc, angle mark, polyline, hatched surface, spring, resistor, capacitor, cell, lens, mirror, axes, text label.
Coordinates on a canvas of at most 1,200 by 900; at most 200 shapes and 40 characters per label (my proposals). Anything outside the list or the limits **refuses the whole drawing**: nothing is guessed or repaired.

**Approach (b), SVG.** Read with `defusedxml` (a parser that refuses XML tricks); only listed elements and attributes; **no** `script`, `style`, `foreignObject`, `image`, `href`, `url(...)` or
entities; the same size limits; turned into a PNG by a rasteriser (software that draws vector files as pixels; `resvg` is my candidate, **to be checked** for licence, wheels for our images and
that it fetches nothing). The SVG text is **never** sent to a browser.

**The command.** `qbank diagram-spike --provider … --model … --out <folder>` runs on your computer with your key (read from an environment variable, never stored, never printed, as `ai-smoke`
does), writes the PNGs, a page that shows them in random order for judging, and a small table: calls, tokens, cost from the model's listed price, refusals and why. CI uses made-up model answers,
so **CI proves the drawing and the refusals, not the quality**.

**Cost of the spike:** 15 requests per approach and model. I expect well under US$2 in total, **not verified**; the command prints the estimate before it calls anything.

## 6. The build (only after your "go"; 12d to 12h)

Sketch, to be corrected by what the spike teaches.

- **Operation** `DIAGRAM` beside tag, translate, solve and verify: the same enabled models, per-person budget, ledger, cost shown first and Economy mode.
- **Run:** instruction (at most 500 characters), optionally an existing figure. The run keeps the description, not a picture. **Preview** draws the PNG on request, so nothing piles up in storage.
- **Use this picture:** stores the PNG through the normal picture path, adds the `image` block where you chose with your confirmed alt text, and refuses if the question changed since the run (`OUT_OF_DATE`).
- **Provenance:** a new table `diagram_sources` (picture, run, format, description, the picture it was changed from), with forced row-level security (the database itself hides other coachings' rows)
  and in the tenant-isolation test. The run already records the person, question revision, model, prompt version and cost. Migration numbers are taken **when built**, after M11's.
- **Screen:** on an editable question, **Draw a diagram**: instruction, cost, progress, preview beside the old figure if there is one, a fixed warning **"AI drawing: check directions, values, units and connections"**, then Use or Discard.
- **Who:** anyone who may use AI **and** may edit that question. No new role or grant. The person, coaching and rights are resolved on the server.
- **A drawn picture is never "verified"**: it does not change the question's review state, and QC and approval see it like any other change.

## 7. Safety

- Model output is **data**: parsed against a fixed format, refused if it does not fit. It is never run, never shown as markup, never used as a file path or address. Labels become pixels.
- The question's text is data for the model too: a hostile question can at worst produce a silly picture that a person discards.
- Drawing is bounded (size, shape count, text length, time) so a huge description cannot tie up the small server.
- Audit: `DIAGRAM_APPLIED` (who, question, run, picture). Logs carry ids and counts, never question text, descriptions or keys.

## 8. Tests (numbers continue from M11's T99)

| # | Test | Level |
|---|---|---|
| T100 | **Shape list:** each shape draws; wrong types, unknown shapes, out-of-canvas, too many shapes, too long text and non-finite numbers are refused; the same description gives the same picture | unit |
| T101 | **SVG refusals:** scripts, event attributes, `foreignObject`, external and local references, entity expansion, deep nesting and oversize files are all refused; nothing is fetched (network and file access watched) | unit |
| T102 | **Spike command** with fake answers: writes the pictures and the table, keeps the key out of every output, survives a refused answer and a provider error | unit |
| T103 | **Run and apply** (build): budget and ledger; preview; apply adds one block and one picture; out-of-date and published are refused; a person without rights is refused | integration |
| T104 | **Isolation** (build): another coaching's run, preview and provenance are not found | integration |
| T105 | **Journey** (build, demo provider): draw, preview, use it, see it in the question; web unit tests for the panel's states | e2e, web unit |

## 9. Work plan (pull requests, each under about 400 changed lines of code)

| PR | What | Tests |
|---|---|---|
| 12a | The shape format, its checks and the drawer (no AI, no API) | T100 |
| 12b | The SVG allow-list and the rasteriser (the new dependency is named and checked here) | T101 |
| 12c | The 15 requests, the prompts, `diagram-spike`, the judging page; **then you run it and decide** | T102 |
| *Gate* | **Your go/no-go**, recorded here with the counts; ADR-0032 | |
| 12d | `DIAGRAM` operation, run, preview, provenance table | T103, T104 |
| 12e | Apply to a question, audit, routes | T103, T104 |
| 12f | Changing an existing figure | T103 |
| 12g | Web: the Draw a diagram panel | T105 |
| 12h | Demo notes, journey, threat model, handoff; review pass | T105 |

The code for the approach that loses is **deleted** after the gate, with its dependency.

## 10. What I need from you

1. **Approve this note** (or change it) and answer **M12-D1 to M12-D7**. "Accept the recommendations" is a valid answer.
2. **After 12c, one session:** an AI key for one or two providers you want to try, set on your own computer, then run the command and judge the pictures.
3. If you have **a few figures of the kind your teachers really need** (made-up or your own, not copied from books), I will use them in place of mine.
