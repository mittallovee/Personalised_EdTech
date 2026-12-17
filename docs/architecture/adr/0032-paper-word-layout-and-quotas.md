# J-01: Export frozen test versions and enforce optional difficulty quotas

**Status:** Proposed (implemented in the local Test Builder preview)
**Scope:** Test Builder only; no production rollout or change to the question bank's publication workflow.

Generate the Word attachment from the saved version, never the bank's latest revision or an
editable client payload. Fetch pictures through the tenant-scoped asset interface and embed them
as package parts. Build OOXML from typed question blocks, not arbitrary HTML. The student layout
does not serialize answers or worked solutions. Word's built-in equations cover the supported
fraction, script, root and common operator patterns; formulas outside that subset are shown as
clearly labeled editable LaTeX rather than being silently omitted or guessed. PDF remains the
browser-rendered print route for those formulas.

Difficulty quotas are optional exact counts on the existing 1–10 difficulty scale. When enabled, a
section's distribution must match the recorded counts across all ten levels. Store these settings
in the draft and frozen version JSON. Enforce them at publish time against the pinned published
question revisions; drafts can still be saved with missing or mismatched questions. Previously
stored drafts and versions default to no quotas. No migrations or changes to prior snapshots.

Rejected alternatives: exporting mutable drafts would prevent reproducibility; embedding HTML or
external assets would make student files unreliable offline and create new trust boundaries.
