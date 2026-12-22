# Master dataset (L-07)

## Load the Master structure (14f-1)

From `services/api`, set `MIGRATION_DATABASE_URL` to the owner connection, apply migrations
and run `uv run qbank ensure-master` if the Master or its Owner is missing.

    uv run qbank load-dataset --source /path/to/qbank.bin --batch 1 --dry-run --json
    uv run qbank load-dataset --source /path/to/qbank.bin --batch 1 --limit 500
    uv run qbank load-dataset --source /path/to/qbank.bin --batch 1

With a batch, the preview reads PostgreSQL and reports what would be created.
The limit counts structure entries in dependency order. Concept votes always use all
questions so the result stays stable when you remove the limit. Each group commits
up to 200 entries at a time. Progress goes to stderr. Repeat the command after a
failure. Mapped entries keep their original batch and any subsequent human edits.

Subjects live under their class. Missing chapter classes and tied votes are reported
for review. Aliases can only name concepts within one subject, so `other_subjects`
counts additional disciplines. Passage drafts keep unresolved image blocks.
`picture_pending` counts those references. This step writes no questions or pictures.

## Offline question dry run

From `services/api`, point `--source` at a local SQLite file.

    uv run qbank load-dataset --source /path/to/qbank.bin --dry-run --limit 500 --json

Omit `--limit` for all questions or `--json` for one counter group per line.
The command reads SQLite in question ID order and never connects to PostgreSQL.
It checks picture references against asset rows, without opening picture files.
Missing references count occurrences, including shared passages once per child.

`validator_passed` counts drafts without errors. `complete` also requires no incomplete
findings. Language and catalogue IDs remain unset. The top ten codes count findings.
`blocked` counts questions with any blocking flag. `unconverted` groups unparsed shapes,
refused pictures and garbled text by source type. Rules can overlap.
For this rehearsal PRINTED rows keep the key, use the pictures as the stem and keep the typed
options (so the key points at real options); typed solutions are omitted. Rule name: `printed`.
