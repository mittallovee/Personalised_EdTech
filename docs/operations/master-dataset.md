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

## Load Master drafts and pictures (14f-2)

After migrations and Master setup, use the API's restricted `DATABASE_URL` and the same
storage settings and volume or private bucket as the API. Run from `services/api`.
Place the seven uncompressed `question_pictures*.bin` archives in one directory.
Keep the SQLite file and archives unchanged throughout the load.

    uv run qbank load-dataset --source /data/qbank.bin --pictures /data/images --batch 1 --limit 500 --dry-run --json
    uv run qbank load-dataset --source /data/qbank.bin --pictures /data/images --batch 1 --only-chapter ID --limit 500
    uv run qbank load-dataset --source /data/qbank.bin --pictures /data/images --batch 1

With `--pictures`, every run processes the full structure first. Replace ID with a
dataset chapter ID to rehearse its questions. The limit applies after that filter in
question ID order, including previously mapped questions. Preview reads PostgreSQL,
checks pending references against archive headers and decodes images without storing
anything. Compare `ASSET.found` with `ASSET.referenced` (distinct pending asset IDs).
A file can exist and still be refused. Check refusals and digest mismatches before
writing. Preview uses virtual IDs and cannot predict all live service findings.

Use one loader at a time. Progress goes to stderr after each group of 100 questions
or the final partial group. Repeat the same command to resume, removing rehearsal
limits to finish. Saved IDs retain their original batch. Correct flagged drafts in
the app because replay skips them. A failed transaction can leave unreferenced files.
Allow space for the archives (about 2.8 GB), SQLite, cleaned images and database
growth including indexes, audits and WAL. Nothing is unpacked. Runtime and output
size are unmeasured. Time a representative write and measure storage growth first.
Image decoding, storage latency and database round trips all affect throughput.

As Owner in Master, open the question bank and filter for drafts. Inspect the
syllabus, picture blocks, passage and extras, especially blocking flags such as
`flag.picture_refused`. Existing list and bank filters suffice. Topics stay blank.
The loader checkpoints passages for child links and never submits or publishes.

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

## AI tags and the split picture archive

`--tags file.jsonl` adds topic, primary and secondary concepts, difficulty and Bloom made by an AI
(one JSON object per line: `source_id` = the dataset question id, `topic`, `primary`, `secondary`,
`difficulty`, `bloom`, `confidence`, and optionally `tagger`, the AI that made the tag). The dataset's source name is kept as the note `src.name`, so a paper can later be limited to chosen sources. Concept names that do not exist yet are created under the
question's subject; the tag is recorded on the question as the note `qc.ai_tag`. Only questions with
readable text are tagged; questions that are only a picture keep the dataset's own labels.

The four `question_pictures.tar*.bin` files are one tar cut into pieces; the loader joins them in
name order (`.tar.bin`, `(1)`, `(2)`, `(3)`) and indexes about 158,000 pictures in about 10 seconds
without unpacking them. Keep all seven picture files in the folder given to `--pictures`.

## Publish what is ready, then make a test (M14 14f-3, 14i)

1. `qbank publish-loaded [--limit N]` publishes every loaded draft that has no error, no gap, no
   open blocking flag and was not held back by the dataset's own checker. It takes the same four
   steps the screens take (send for review, pass QC, approve, publish), as the Master's Owner, so
   every rule and audit event applies. Run it again after fixing more questions; it skips what is
   already published. It prints a count per outcome (`published`, `not_ready`, `held`, ...).
2. Switch on the quick test builder: set `FEATURE_FLAGS=test_builder` for the API (it is off by
   default and every `/api/v1/quick-tests` route answers 404 until then).
3. `POST /api/v1/quick-tests/draw` previews a paper without saving; `POST /api/v1/quick-tests`
   saves it. Body: `name`, `per_type` (for example `{"SCQ": 10, "INTEGER": 5}`), optional
   `subject_ids`, `chapter_ids`, `difficulty_min`, `difficulty_max`, `language`, `marks` per type
   (default +4 and -1), `total_minutes` (default 3 a question) and `seed` (the same seed gives the
   same paper). The draw takes published questions only, at most one per question family. A bank
   that is too small answers `BANK_TOO_SMALL` and says which type is short and by how many.
4. `GET /api/v1/quick-tests/{id}/print[?solutions=true]` opens the paper and then the answer key as
   a page; use the browser's "Save as PDF". A saved test points at the exact published version of
   each question, so later edits never change it.
5. In the web app the same thing is the **Tests** menu item (shown while the flag is on): type of
   question and how many, optional difficulty range and seed, **Preview**, **Save test**, then the
   **Print paper and answer key** or **With solutions** links.

## Source names for questions loaded before 2026-12-26 (M15 15a2)

Loads since 2026-12-26 keep each question's dataset source name (the note `src.name`), which the
test paper creator uses to filter by source. Questions loaded earlier have none. Once, with the
same dataset file that was loaded:

```bash
qbank dataset-source-names --source /path/to/dataset.sqlite --dry-run   # counts only
qbank dataset-source-names --source /path/to/dataset.sqlite
```

It prints `named` (notes written), `already_named` (left as they are) and `no_source` (the
dataset gives no name). It never changes a note that is already there, so running it again is
safe. On the AWS server, with the dataset copied to `/opt/qbank/dataset` as in the checklist below
(so before its clean-up step):

```bash
cd /opt/qbank/app
sudo docker compose -f compose.yaml -f compose.aws.yaml run --rm -v /opt/qbank/dataset:/dataset:ro api qbank dataset-source-names --source /dataset/qbank.bin
```

## Correct loaded questions after a converter fix (L-07)

A question keeps the text the converter wrote on the day it was loaded. When the converter is
fixed, `correct-loaded` converts the same dataset file again and puts the new text on the
questions already in the Master:

```bash
qbank correct-loaded --source /path/to/dataset.sqlite --dry-run   # counts only, writes nothing
qbank correct-loaded --source /path/to/dataset.sqlite [--codes codes.csv]
```

Only the text changes (question, options, solution and their other parts); the code, answer and
labels stay. A published question gets a new version, published through the usual four steps as the
Master's Owner; the old version stays in its history, and tests saved before keep it. A draft is
simply saved. `--codes` limits it to the questions listed (one code a line, or a CSV whose first
column is the code). It prints a count per outcome:

| Outcome | Meaning |
| --- | --- |
| `corrected`, `draft_updated` | new text published, or saved on the draft |
| `unchanged` | the text is already right |
| `edited` | a person changed the text, or has a correction open: left alone |
| `archived`, `shape_differs`, `pictures_differ` | archived; the answer, type or parts would change; a picture would change: left alone |
| `not_ready` (or another error code) | the new text fails a publication check: nothing changed |

A question this command corrected before is corrected again when the converter has changed once
more: its text is still exactly what the converter before this one wrote, so it is not a person's
edit. Only the one version before is recognised. So run `correct-loaded` after each converter
change, before the next one is deployed. One thing it cannot tell apart: a draft that a person
typed back to exactly what the earlier converter wrote, which is corrected again.

Passages (the shared text above a set of questions) are not converted again. It is safe to run
again. On the server it is run like `dataset-source-names` below.

## Corrections made in the chat: work packets (14m, M14-D11)

The Master's checking and solving can be done by Claude in a chat, with no API key: the app writes
a **work packet**, Claude writes a **corrections file**, the app applies it through the same steps as
the screens.

```bash
# 1. Up to 50 questions that match (repeat --flag, --no-flag, --has-extra, --chapter <id>):
qbank export-packet --flag no_answer --out packet-1.json
#    packet-1.json ends with "next_after": pass it as --after for the next 50.
qbank export-packet --flag no_answer --after <next_after> --out packet-2.json
# 2. Give the packet to Claude in the chat; it writes corrections-1.json.
# 3. Check, then apply:
qbank apply-corrections corrections-1.json --dry-run   # counts only, writes nothing
qbank apply-corrections corrections-1.json
```

A corrections item names its question by the dataset's own id (or by its code), so the same file
works on your PC and on the server. It may change the text parts (`stem`, `options`, `answer`,
`solution`, `video_solution_url`, statements, assertion and reason, matching lists), the syllabus
labels and difficulty and Bloom level in `metadata`, set registered labels, resolve flags, and say
`unsure` (which adds the note-only flag `unsure` instead of a guess). It can never change the type
or the language, and it **never publishes**: a published question gets a new draft version (the
published one stays what everyone reads), a draft is edited in place, a question under review is
left alone. Every changed question gets `qc.by = claude-chat`, a `qc.reason` note, and if the answer
was set, `answer.basis = AI_SOLVED` (never `HUMAN_CHECKED`). A file with a part it may not change is
refused whole before anything is written. It prints a count per outcome:

| Outcome | Meaning |
| --- | --- |
| `correction_started`, `draft_updated` | a new draft version of a published question, or the draft saved |
| `labels_only` | only labels, flags and notes changed |
| `in_review`, `archived`, `pictures_differ` | left alone: under review, archived, or a picture would change |
| `not_found` | no question with that dataset id or code |
| another code | the services refused it (for example an unknown label): nothing changed for that item |

The format of the corrections file is at the top of `services/api/src/qbank/modules/master_dataset/packets.py`.

## Load the dataset on your AWS server: morning checklist (14k)

**Not yet tried on the real server** (no AWS access from the build machine): the commands follow the
deploy runbook ([aws-deploy.md](./aws-deploy.md)) and were checked only on a local copy. If a step
fails, stop and send the message it prints. Everything is a copy-and-paste. The dataset is about 3 GB
and the server has a 30 GB disk, so the copy there is removed at the end.

1. **Deploy the new code.** In Session Manager (the browser terminal, aws-deploy.md step 7):
   `sudo /opt/qbank/deploy.sh`. It runs the database changes first on a copy (migration rehearsal).
2. **Make the Master, once** (if it does not exist yet):
   `cd /opt/qbank/app && sudo docker compose -f compose.yaml -f compose.aws.yaml run --rm migrate qbank ensure-master`
   and, after the first deploy of the families work, `... run --rm migrate qbank reindex-bank`.
3. **Put the seven files in the bucket** (`terraform output files_bucket` prints its name, here
   `BUCKET`): `qbank.bin` and the six `question_pictures*` files from `D:\qbank2`. Either in the AWS
   console (S3, your files bucket, create a folder `staging`, then `dataset`, **Upload**), or with the
   AWS command line on your PC: `aws s3 cp D:\qbank2\ s3://BUCKET/staging/dataset/ --recursive --exclude "*" --include "qbank.bin" --include "question_pictures*"`.
   The server already may read its whole bucket, so no permission change is needed (ADR-0036).
4. **Copy them to the server and rehearse** (Session Manager):
   ```bash
   sudo mkdir -p /opt/qbank/dataset && sudo aws s3 sync s3://BUCKET/staging/dataset/ /opt/qbank/dataset/
   cd /opt/qbank/app
   sudo docker compose -f compose.yaml -f compose.aws.yaml run --rm -v /opt/qbank/dataset:/dataset:ro api qbank load-dataset --source /dataset/qbank.bin --dry-run
   ```
   It prints counts and writes nothing.
5. **A first small load (500 questions), then all of it:**
   ```bash
   sudo docker compose -f compose.yaml -f compose.aws.yaml run --rm -v /opt/qbank/dataset:/dataset:ro api qbank load-dataset --source /dataset/qbank.bin --pictures /dataset --batch 1 --limit 500
   sudo nohup docker compose -f compose.yaml -f compose.aws.yaml run --rm -v /opt/qbank/dataset:/dataset:ro api qbank load-dataset --source /dataset/qbank.bin --pictures /dataset --batch 2 --text-only > /tmp/load.log 2>&1 &
   ```
   (`--text-only` first: the 39,000 questions that exist only as a picture of the page cannot be
   published until someone retypes them; load them later without the flag.) The load can be run again
   at any time: it skips what is there. Watch it with `tail -f /tmp/load.log`.
6. **Publish what is ready:** `... run --rm api qbank publish-loaded`.
7. **Make a test:** switch on the builder, sign in as the Master's Owner and open **Tests** (or call
   the quick-test routes above):
   ```bash
   echo 'FEATURE_FLAGS=test_builder' | sudo tee -a /etc/qbank/settings
   sudo /opt/qbank/deploy.sh
   ```
   Several features go in the one line, separated by commas.
8. **Clean up:** `sudo rm -rf /opt/qbank/dataset`, and in the console empty the `staging/dataset/`
   folder of the bucket.

Tags made by the AI (`--tags`) are produced on the PC; copy the `.jsonl` file to the bucket next to the
other files and pass `--tags /dataset/tags.jsonl`.

## Past-year papers: one bundle at a time (M16 16b)

A **bundle** is one past paper (for example JEE Main 2 April 2026 Shift 1) made ready outside the app: a folder
with `paper.json` (format at the top of `services/api/src/qbank/modules/master_dataset/pyq.py`) and the
figure pictures it names. How bundles are typed and checked is in the
[M16 design note](../architecture/m16-design-note.md). Bundles are never committed to this repository.

```bash
qbank load-pyq --bundle /path/to/main2026_apr2_s1/bundle --dry-run   # counts only, writes nothing
qbank load-pyq --bundle /path/to/main2026_apr2_s1/bundle
```

It runs in the Master as its Owner and prints counts as JSON:

| Part | Meaning |
| --- | --- |
| `QUESTION` | `created` (or `would_create`), `already_there` (loaded before: skipped), `refused` |
| `refused` | why, for example `PICTURE_MISSING` (a picture is not in the folder) or `PICTURE_REFUSED` |
| `labels` | `matched`: every proposed syllabus label was found in the catalogue; `unmatched`: some were not |
| `flags` | how many questions got each note-only flag (`pyq_suspect`, `pyq_answer_doubt`, `pyq_tags_unmatched`, ...) |
| `findings` | error and gap findings of the validator, such as `ANSWER_MISSING` for a dropped question; these questions load but `publish-loaded` leaves them as drafts |

What it writes: the exam ("JEE Main", "JEE Advanced") and one source of kind "PYQ paper" per paper, added once;
each question as a **draft** with `is_pyq`, exam, year, date, shift, paper code, source and the syllabus labels whose
names the catalogue already has (it never adds syllabus items or concepts); notes `src.name` (the paper, which the
test paper creator offers as a source), `src.pyq.*` (number in the paper, section, official ids, marks, where the
text and answer came from, the second check) and, when labels were not found, `src.pyq.tags` with the proposed
names. Flags are note-only, except those a question lists under `blocking` (a coaching copy's answer that the
check disputes): those keep it a draft until reviewed. It is safe to run again; nothing is published.

A few JEE answers are above the default numerical limits (0 to 999): they load with `ANSWER_OUT_OF_RANGE` and
flag `pyq_answer_out_of_range`. To publish them, raise the exam's answer rules first (Settings, answer rules, or
`PUT /api/v1/settings/answer-rules` for the Master and that exam), then run `qbank publish-loaded`.

On the AWS server, with the bundle copied to `/opt/qbank/pyq/<paper>`:

```bash
cd /opt/qbank/app
sudo docker compose -f compose.yaml -f compose.aws.yaml run --rm -v /opt/qbank/pyq:/pyq:ro api qbank load-pyq --bundle /pyq/<paper>/bundle --dry-run
```
