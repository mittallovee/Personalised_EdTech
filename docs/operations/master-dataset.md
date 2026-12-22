# Master dataset (L-07)

## Dry run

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
