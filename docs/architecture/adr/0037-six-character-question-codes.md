# ADR-0037: Question codes are 6 characters; existing questions are renumbered
- Status: **Accepted** (owner, 25 Dec 2026) · Date: 2026-12-25 · Requirements D-11, F-02 · Replaces the code length in [ADR-0011](./0011-identifiers.md)

## Context
The owner wants shorter question codes. ADR-0011's 8 characters allow about 1.1 trillion codes, far more than the bank needs.

## Decision
- Codes are **6 characters** from the same alphabet (Crockford Base32: digits and capitals without `I L O U`), so typing stays
  case-insensitive and nothing looks like anything else on paper. That is 32^6 ≈ 1.07 billion (107 crore) codes.
- **Existing questions are renumbered** once, by migration 0075. The old code is kept in `question_masters.previous_code` and stays
  reserved in `public_codes`, so it is never given to anything else. Downgrading the migration puts the old codes back.
- Still globally unique, random, never reused; `O` reads as `0`, `I` and `L` as `1`.

## Consequences
+ Shorter to read, type and print.
- A code written down before this change (8 characters) is **not found** by the app any more. `previous_code` says which question it was.
- Audit events and notifications written earlier still show the old code: they record what was true then.

## Alternatives considered
- **6 characters from A–Z, a–z, 0–9** (about 5,680 crore): `a` and `A` would be different questions, and `0/O`, `1/l/I` look alike on paper.
- **Keeping the old codes on existing questions:** two lengths for ever, and code that must accept both.
