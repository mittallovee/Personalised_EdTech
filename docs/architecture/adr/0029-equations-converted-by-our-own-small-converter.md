# ADR-0029: Equations from Word and the web are converted to LaTeX by our own small converter
- Status: **Accepted** (owner approved the M9 design note, M9-D3, 2026-12-02) · Date: 2026-12-02 · Requirement D-06 · Refines [ADR-0016](./0016-question-content-format-and-renderer.md)

## Context
Questions store equations as LaTeX (ADR-0016). Word writes them in its own XML, **OMML**; web pages and "Copy as MathML" write **MathML**. Until M9 a `.docx`
equation was kept as plain text and the page flagged `EQUATION_AS_TEXT` for a person to retype. M9-D3 asked for a short evaluation before choosing how to turn
OMML and MathML into LaTeX. Three options: (a) a small converter of our own; (b) a conversion program such as Pandoc; (c) let LibreOffice draw the page and read the picture.

## Evaluation (9c)
**Corpus:** 43 equations, written as LaTeX in `services/api/tests/fixtures/equations/corpus.txt`: kinematics, fields, optics, modern physics, calculus, matrices,
vectors, limits, sums and integrals, brackets, accents, isotopes, units. They are **not** from the owner's papers (those arrive with D7); they are typical
school-physics and mathematics constructs, made by us. Pandoc wrote each as Word equation XML and as MathML (so both inputs are realistic, made by a program other than ours).
`infra/scripts/equation-eval.py` repeats the run (needs `pandoc`, a developer tool only) and writes `corpus.json`, which `tests/unit/test_mathconv.py` checks on every build.

| | (a) our converter | (b) Pandoc | (c) LibreOffice picture |
|---|---|---|---|
| Word (OMML) in, LaTeX out | 43 of 43 converted, 0 refused | would work (it is the oracle used above) | not LaTeX: a picture, then the vision model reads it again |
| MathML in, LaTeX out | 43 of 43 converted, 0 refused | would work | same |
| Same after a round trip (our LaTeX read again by Pandoc, its MathML compared with the source's) | **41 of 43** for each input | n/a | n/a |
| What runs where | a Python function in the worker (and the API for pasted MathML); no extra program | a **Haskell program** (about 100 MB) in the sandbox image, started as a subprocess with untrusted input | LibreOffice, only in the sandbox |
| New attack surface | none beyond the XML parser we already use (`defusedxml`) | a new binary parsing strangers' files | the same big program as ADR-0028, now also for `.docx`, which today needs no program |
| Equations kept editable as LaTeX | yes | yes | **no** |

The four differences (two per input) were looked at one by one and are **presentation**, not meaning: `\mathrm{H_2O}` comes back as `H_{2} O` (the upright style is lost), `\text{speed}` as
`\mathrm{speed}` (Word does not tell the two apart), and a space written `\,` in LaTeX comes back as `\ `. Other differences that a strict comparison would show (fixed-size
brackets instead of growing ones in MathML, `\ne` for `\neq`, braces around a power) were removed by the comparison on purpose: they draw the same.

## Decision
- **Option (a): a small converter of our own**, `qbank.core.mathconv`. About 500 lines, no new dependency (`defusedxml` is already used), pure functions on a parsed tree.
- **It knows a fixed list of constructs** and **refuses everything else** (`Unsupported`): the whole equation then stays as flagged text exactly as before. It never guesses.
  Known for Word: runs, fractions (with and without a bar), powers, indices, both together, indices before a base, roots (with degree), big operators with limits
  (sum, product, integrals, unions), brackets with separators, named functions, limits above and below, accents, bars, matrices and equation arrays. For MathML
  (presentation): the same, plus fenced groups, tables and spaces.
- **Output is built only from commands written in the converter.** Every character of the input is looked up in a table (Greek letters, operators, arrows, ...) or escaped
  (`\ { } % & # $ _ ^ ~`); a character in neither table is refused. Text is written inside `\text{...}` with every special escaped and a backslash as `\textbackslash{}`. A
  name such as `write18` or `input` can never become a command: it is written as upright letters or as a refusal. Result: **no input can write a LaTeX command**.
  KaTeX, which draws the result, also has no way to read a file (ADR-0016).
- **Pasted MathML is untrusted input:** read with `defusedxml` (no entities, no DTD), at most 20,000 characters, 2,000 elements and 40 levels deep, output at most 6,000
  characters. A text that is not MathML is refused with a plain sentence. The Word reader (the sandbox) uses the same function on the equations it finds, after its own
  document-wide limits.
- **A person still has the last word.** Converted equations appear in the question text as `\( ... \)`, are shown by the same renderer as every other equation, and
  stay editable. A page with an equation the converter refused keeps its `EQUATION_AS_TEXT` flag.
- **Not chosen now, and why:** (b) adds a large binary to read hostile files for no gain over (a) on this corpus; (c) turns an equation into a picture, which cannot be edited and
  puts `.docx` (today program-free) behind LibreOffice. If real papers show many equations that (a) refuses, the refusal list in the demo notes tells us which construct to add
  next; Pandoc stays available as a **development-time** oracle only.

## Consequences
- Word equations in `.docx` become LaTeX without a model call or a picture; the `EQUATION_AS_TEXT` flag now means "an equation was left as text because it is of a kind we do not convert".
- New constructs are added by editing one table or one `case`, with a test. The corpus can grow with real papers when D7 supplies them.
- Equations inside **`.doc`** files are read from the PDF LibreOffice makes (ADR-0028) by the vision model, as any printed paper is; they are not converted by this module.
- Brackets from MathML are not auto-sized (`(` not `\left(`) because MathML does not say whether they should grow; a person can fix it in the editor.
