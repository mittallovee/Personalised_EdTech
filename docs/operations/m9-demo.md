# M9 demo: answer keys, old Word files, equations and the measurements

M9 ("Ingestion at scale") adds four things to Uploads. Design: [M9 design note](../architecture/m9-design-note.md); decisions:
[ADR-0028](../architecture/adr/0028-legacy-word-files-converted-in-the-sandbox.md) (old `.doc` files) and
[ADR-0029](../architecture/adr/0029-equations-converted-by-our-own-small-converter.md) (equations). Use made-up papers and `@example.com` emails.

**Read this first: what has and has not been checked.**

| Part | Checked by | **Not** checked |
|---|---|---|
| Answer keys (G-07): files grouped, key matched to questions, "use the key" | unit and integration tests (T75 to T78), a browser journey (T82, `keys.spec.ts`) against the **demo AI** | **Never run with a real model on real papers.** The new reading prompt `extract-v2` has no real score yet ([m9-measurements.md](./m9-measurements.md)) |
| Old Word files (G-02) | unit and integration tests with a real LibreOffice on the build machine (a tiny `.doc` converted in about half a second, about 174 MB peak) | **The Docker image with LibreOffice was never built** (no Docker where this was written), CI has not run it, and **memory and time have not been measured on the real server**. The flag stays **off** until they are (section 2) |
| Equations (D-06) | 43-equation evaluation, 65 unit tests, API tests, a browser test | Real papers from your coaching: the evaluation used equations we made ourselves |
| Measurements (G-05, G-08) | tests of the report and the table | Nothing was measured: no real paper has been read by a real model |

## 1. Answer keys and solutions (G-07)

Needs: an AI key and a vision model set up as in the [AI keys guide](./ai-keys.md) (or the demo AI on a local stack, which reads simple text pages).

| Step | Expected |
|---|---|
| In **Uploads**, send a paper (a PDF whose first page has a title line and numbered questions) and then its **answer key** (a PDF with the same title and lines like `1. B`) | Both files are read like any other upload |
| When both are read, open **Uploads** | Under **Papers and their answer keys** the two files appear together as one paper, each named by its role (**Questions**, **Answer key**). The AI chose the group by the printed title only |
| Open the paper | **Paper, answer key and solutions** lists its files, with a summary such as "1 of 2 questions matched, 1 without a key line". A file in the wrong group can be moved with **Move this file** (a person's placement is never overruled by the AI) |
| Open a question in the review screen | An **Answer key** box: "Printed as number 1", **Matches a line of the answer key**, "The key says: B", where it came from (file, page) and a button **Use the key's answer (B)**. Nothing changes until you press it |
| Press it | The answer is filled in and checked by the same rules as a typed one. The question can still be edited |
| A question whose page printed a *different* answer than the key | **The key disagrees with the page.** You may still choose to use the key's answer; nothing is picked for you |
| A number printed twice, or two key lines that disagree | **Not clear which line or question is meant.** No line is picked |
| In the group, **Preview: use the key's answers where clear** | "The key's answer would be filled in for N questions; M left for you", with a reason for each one left. Nothing is saved by the preview. **Fill in N answers** then fills in only the clear ones |

Who sees what: admins (with the ingest permission) see every group; faculty see only their own uploads. A key line in a file you may not see is never shown or used for you.
The key is **a suggestion**: taking an answer from it is written to the candidate's own history (`KEY_USED`, with the key line, the answer and the previous answer), the bulk action also to the audit log (`INGEST_KEYS_USED`), and a person still accepts the question.

## 2. Old Word files (`.doc`) (G-02)

**Off by default.** With the flag off, a `.doc` is refused with a plain sentence ("save it as .docx or PDF") and nothing is stored. To try it on your PC:

1. Build and run with the full compose file so the sandbox image has LibreOffice: `docker compose up --build -d` (the `ingest-worker` service uses image target `ingest`; no other service carries LibreOffice).
2. Set `FEATURE_FLAGS=ingest_legacy_doc` in `.env` and restart the API.
3. Upload an old `.doc`. Expected: it is converted to a PDF inside the sandbox and read like a PDF. A password-protected file says so; an old Excel or PowerPoint file renamed `.doc` is refused before conversion; a file that takes longer than 120 seconds fails alone with a plain reason.

**Before turning the flag on for real use** (owner, on the AWS server): build the image, convert two or three real `.doc` papers, and note the peak memory (`docker stats`) and the time. The sandbox has a 1 GB limit (decision M9-D2): if a real paper comes near it, the limit is raised first, not the flag.
The hostile-sample tests the design note lists (a file with a macro, with an external link, an OLE object, a huge page, an endless table) are **not written yet**; the controls that exist are tested one by one (profile with macros and links off, the minimal environment, kill on timeout, no leftover files, wrong-kind and damaged files). See [threat model section 6](../architecture/threat-model-uploads.md).

## 3. Equations (D-06)

| Step | Expected |
|---|---|
| Upload a `.docx` that has equations typed in Word's equation editor | The page text contains each equation as LaTeX between `\(` and `\)`, e.g. `\(\frac{1}{2} m v^{2}\)`. The page is flagged **EQUATION_AS_TEXT** only if an equation had a part the converter does not know (then its plain text is kept) |
| In the question editor, a paragraph or equation block: **Paste MathML** | A box. Paste an equation copied as MathML (a web page, or Word's "Copy as MathML") and press **Convert to LaTeX**: an equation block takes the LaTeX as its source; in a paragraph it goes between `\(` and `\)` where the cursor was |
| Paste something that is not MathML, or an equation with a part we do not convert | A plain sentence and nothing changes (the box stays) |
| Paste an equation inside a `<!DOCTYPE … ENTITY …>` trick | Refused: "This is not MathML." Nothing is read from the server |

Equations inside an old `.doc` are read from the PDF by the vision model like any printed equation; they are not converted by this code.

## 4. Measurements (G-05, G-08)

See [m9-measurements.md](./m9-measurements.md): how to collect golden sets per kind of paper, the `qbank ingest-measure` command (per kind: found, entirely right, handwriting flagged,
pages, tokens and cost per page) and the table to fill in. **It is empty.** The G-08 decision is recorded there as **undecided; do not build it** until the numbers exist.

## 5. What to do next (owner)

1. Upload your sample papers (printed with a separate key, one with solutions, a `.doc`, a `.docx` with equations, one handwritten page, one phone photo) in a test coaching and run section 1 on them. Tell Claude what the grouping and matching got wrong; that is the tuning input.
2. Build the sandbox image on the server and measure a real `.doc` (section 2) before switching `ingest_legacy_doc` on.
3. Run `qbank ingest-measure` per [m9-measurements.md](./m9-measurements.md) and fill in the table.
