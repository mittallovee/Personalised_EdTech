# ADR-0028: Legacy Word files (`.doc`) are converted to PDF by LibreOffice, only inside the sandbox
- Status: **Accepted** (owner approved the M9 design note, 2026-12-02) · Date: 2026-12-02 · Requirement G-02 · Refines [ADR-0024](./0024-untrusted-documents-parsed-only-in-a-sandboxed-worker.md)

## Context
Faculty have many old `.doc` papers (the pre-2007 Word format, a "compound file"). M6 reads `.docx` (a ZIP of XML) with a small reader of our own and
leaves everything else out (M6 design note D1, option A). A `.doc` cannot be read that way: it is a binary format with tables, equations and pictures
inside. The only free program that opens it faithfully is **LibreOffice**, which is large (hundreds of megabytes, millions of lines of code that parse
files made by strangers). ADR-0024 says untrusted documents are opened only in the sandboxed worker; this ADR says how a program that big may be used there.

## Decision
- **`.doc` is converted to a PDF by LibreOffice, in the sandbox only.** The PDF then goes through the PDF path that already exists (page pictures and
  text, then the vision model). The original `.doc` stays the evidence and is never changed. `ingest_files.kind` gains `DOC`.
- **The API still never parses.** `sniff` learns the eight-byte header of a compound file (`D0 CF 11 E0 A1 B1 1A E1`) and nothing more. That header is shared with
  old Excel, PowerPoint and Outlook files, so a file passes `sniff` only provisionally; **the sandbox decides whether it is a Word document** (by the
  structure of the compound file, read without LibreOffice) and refuses the others as unreadable before LibreOffice sees them.
- **The conversion is a separate, stricter step of the sandbox**, not part of the PDF and picture rendering: its own wall-clock limit, its own memory limit,
  **one at a time**, a fresh empty user profile in memory for every run, **macros, links and updates switched off**, headless (no screen), no network (the
  sandbox network already has none), a read-only filesystem apart from a small in-memory scratch folder, all capabilities dropped, and the process killed on time.
  Exact numbers are measured on the real server in 9b and written in the demo notes, not guessed here.
- **A feature flag, `ingest_legacy_doc`, keeps `.doc` switched off** until the conversion step exists and is measured (9b). While it is off the API answers a plain
  sentence ("save as `.docx` or PDF"), and nothing is stored. A flag guards a feature, never a permission (K-12).
- **What the conversion must not do:** follow a link, load a remote template or picture, run a macro or an embedded object, or write anywhere but the scratch
  folder. Anything it cannot do cleanly ends as a **failure of that one file** with a plain reason; it never takes the container or other files with it.
- **Equations are a separate decision** (M9-D3, the evaluation in 9c, **ADR-0029**). This ADR does not choose an equation converter.

## Consequences
- Old `.doc` papers can be uploaded and read, with tables and equations drawn as the model sees them on a page.
- The sandbox image grows by the size of LibreOffice, and conversion needs more memory than PDF rendering. The small server may need a bigger size
  (about US$8 to 12 a month more with the night stop, a rough estimate); 9b measures first.
- The largest new attack surface of Phase 2 (K-17). The threat model gets a section (§7), and hostile samples are tests (T79).
- Conversion is slower than reading a `.docx` directly; it is a background job with progress, like every upload.
- If a LibreOffice security fix is published, the sandbox image must be rebuilt; the deploy rebuilds it (Dependabot also watches the base image).

## Alternatives considered
- **A text-only converter (`antiword`, `catdoc`):** much smaller, but loses tables, equations and pictures, so most papers would extract badly. Rejected (M9-D1 b).
- **Refuse `.doc` and ask for `.docx`:** zero new risk, but asks faculty to open and re-save every old file by hand. Kept as the fallback if conversion cannot be made safe or small enough (M9-D1 c).
- **Convert on the API server or in the normal worker:** breaks the ADR-0024 rule that only the sandbox opens documents. Rejected.
- **A hosted conversion service:** sends coaching documents to a third party. Rejected.
- **Convert `.docx` with LibreOffice too:** possible later for equation-heavy Word files (M9-D3 c); not part of this decision.
