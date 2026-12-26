# ADR-0038: Word copies of a test paper are made by pandoc, from the print page, with no file or network access
- Status: **Accepted** (owner approved the M15 design with decision M15-D7, 26 Dec 2026) · Date: 2026-12-26 · Requirement J-01 · Design note [M15](../m15-design-note.md)

## Context
Teachers want to edit a paper before printing it (add a cover page, move a question). The print page (M14 14i, M15 15d) already
gives a PDF through the browser's print window, but a PDF cannot be edited. Equations are MathML and pictures are inline `data:`
images in that page, and a Word copy must keep both: equations as real Word equations, not pictures.

## Decision
- The API turns the **same print page** into `.docx` with **pandoc**, so the paper, the answer key, the solutions and the
  solutions booklet read the same in Word as on paper. Pandoc turns MathML into Word equations.
- Pandoc comes from the **`pypandoc-binary`** Python package (one pandoc build for Linux x86-64 and ARM64), so the API image, CI and
  developers all have the same version, and Dependabot proposes its updates like any other dependency. Only its binary is used.
- Pandoc runs with **`--sandbox`** (it reads no file and opens no connection; everything it needs is inside the page), reads the page
  from standard input, writes the file to standard output, and is stopped after 60 seconds. The page is ours: every text in it is
  already escaped (M14 14i), and nothing in it is run.
- `GET /api/v1/quick-tests/{id}/word` takes the same `solutions` and `solutions_only` options as the print page and answers the file as
  a download with a safe file name. The audit log is not written, as for the print page: reading a saved test changes nothing.

## Consequences
+ An editable copy with real equations, made from one source, so the printed and the Word papers never disagree.
+ No new system package in the image and no second program to keep up to date by hand.
- The API image grows by about 35 MB.
- A large paper with many pictures takes a few seconds; it is made when asked, not stored.

## Alternatives considered
- **`python-docx`, writing the file ourselves:** a second layout to keep in step with the print page, and no MathML to Word
  equation conversion.
- **pandoc from the operating system (`apt install pandoc`):** an older version, different from CI and developers' machines.
- **LibreOffice (already in the sandboxed worker image):** a much larger program in the API image, and a worse MathML conversion.
