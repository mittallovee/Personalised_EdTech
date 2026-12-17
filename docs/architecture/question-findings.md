# Question findings

A **finding** says what is wrong with a question's content, in plain words (M3 design note §5.4). It has
a `path` (which field, like `options[2].content[0].text`), a stable `code` that clients branch on (never
the message) and a `level`:

- `error`: something supplied is malformed. A draft with errors can still be saved.
- `incomplete`: something needed for publishing is missing. A draft can still be saved.
- `warning`: allowed, but worth a look.

Findings are computed from the content each time and never stored. The code is in
`services/api/src/qbank/modules/questions/`; the limits are the defaults in `rules.py`, which an admin
will be able to change (PR 3i). A changed limit never rewrites old revisions; it only changes the findings.

Codes are stable: once published, a code keeps its meaning. This table covers what M3 PRs 3a-1 to 3a-3
check: the envelope, the five block kinds, all eight concrete formats (SCQ, multiple correct, integer,
single digit, numerical, matching, assertion-reason, multiple statement), the passage context and the
metadata's shape. A "passage-based" question is one of the eight formats with a `context`.

## The whole document

| Code | Level | Meaning |
|---|---|---|
| `CONTENT_NOT_OBJECT` / `CONTENT_NOT_JSON` | error | The content is not an object of plain data |
| `CONTENT_TOO_LARGE` | error | More than 256 KB; nothing else is checked |
| `SCHEMA_VERSION_UNSUPPORTED` | error | `schema_version` is not 1 |
| `QUESTION_TYPE_UNKNOWN` | error | Not one of the eight concrete formats |
| `FIELD_NOT_ALLOWED` | error | A field that belongs to another format (for example `options` on an integer question) |
| `LANGUAGE_MISSING` | incomplete | No language chosen |
| `LANGUAGE_INVALID` | error | Not a language code like `en` or `hi` |
| `STEM_EMPTY` | incomplete | The question has no text yet (blank paragraphs alone do not count) |
| `VIDEO_URL_INVALID` | error | The video link is not an `http(s)` address |

## Blocks

| Code | Level | Meaning |
|---|---|---|
| `BLOCKS_NOT_LIST` / `BLOCK_NOT_OBJECT` | error | Blocks must be a list of objects |
| `BLOCK_KIND_UNKNOWN` | error | Not paragraph, equation, image, table or list |
| `BLOCK_KIND_NOT_ALLOWED` | error | A kind that cannot be used here (an image inside a table cell) |
| `UNKNOWN_FIELD` | error | A field the block (or option) does not have |
| `TOO_MANY_BLOCKS` | error | More than 100 blocks in one list |
| `TEXT_NOT_STRING` | error | A text field is not text |
| `PARAGRAPH_TOO_LONG` | error | More than 10,000 characters |
| `PARAGRAPH_EMPTY` | warning | A blank paragraph |
| `INLINE_EQUATION_UNBALANCED` / `INLINE_EQUATION_NESTED` | error | `\(` and `\)` do not pair up (a literal backslash is written `\`) |
| `EQUATION_FORMAT_UNSUPPORTED` | error | Only `latex` is stored (MathML is Phase 2) |
| `EQUATION_SOURCE_NOT_STRING` | error | The equation source is not text |
| `EQUATION_EMPTY` | incomplete | An equation block with no content |
| `EQUATION_TOO_LONG` | error | More than 2,000 characters (also for an inline equation) |
| `IMAGE_ASSET_MISSING` | incomplete | No picture chosen yet |
| `IMAGE_ASSET_ID_INVALID` | error | The picture's id is not valid |
| `IMAGE_NOT_AVAILABLE` | error | The picture is not one of this coaching's (another coaching's, or no such picture); upload it again |
| `IMAGE_ALT_MISSING` | incomplete | No alt text (a description for people who cannot see the picture) |
| `TABLE_ROWS_NOT_LIST` / `TABLE_ROW_NOT_LIST` | error | Table shape is wrong |
| `TABLE_EMPTY` | incomplete | No rows yet |
| `TABLE_NOT_RECTANGULAR` | error | Rows have different numbers of cells |
| `TABLE_TOO_BIG` | error | More than 50 rows or 12 columns |
| `LIST_ITEMS_NOT_LIST` / `LIST_ORDERED_NOT_BOOLEAN` | error | List shape is wrong |
| `LIST_EMPTY` | incomplete | No items yet |
| `LIST_TOO_BIG` | error | More than 50 items |

## Options and answers

| Code | Level | Meaning |
|---|---|---|
| `OPTIONS_MISSING` | incomplete | No options yet (SCQ, multiple correct) |
| `OPTIONS_NOT_LIST` / `OPTION_NOT_OBJECT` | error | Options shape is wrong |
| `OPTIONS_COUNT` | incomplete (fewer) / error (more) | There must be exactly four options |
| `OPTION_ID_INVALID` / `OPTION_ID_DUPLICATE` | error | Ids are 1 to 20 letters, digits, `_` or `-`, and unique |
| `OPTION_EMPTY` | incomplete | An option with no content, or only blank paragraphs and empty equations |
| `ANSWER_MISSING` | incomplete | No answer chosen yet |
| `ANSWER_SHAPE` | error | The answer is not in the form the format needs |
| `ANSWER_FIELD_UNKNOWN` | error | A field the answer does not have |
| `ANSWER_OPTION_UNKNOWN` | error | The answer names an option that does not exist |
| `ANSWER_EMPTY` | error | Multiple correct with no option chosen (one is enough) |
| `ANSWER_OPTION_DUPLICATE` | error | The same option named twice |
| `ANSWER_NOT_INTEGER` | error | Integer / single-digit key is not a whole JSON number (a float, text or boolean) |
| `ANSWER_OUT_OF_RANGE` | error | Integer 0..999, single digit 0..9, numerical 0.00..999.00 (defaults) |
| `ANSWER_UNIT_NOT_ALLOWED` | error | A numerical answer has no unit field |
| `NUMERIC_NOT_TEXT` / `NUMERIC_FORMAT_INVALID` | error | A numerical key is written as text with exactly two decimals, like `"9.80"` |
| `NUMERIC_TOO_MANY_DECIMALS` | error | More than two decimals; the value is **kept as written, never rounded**, and blocks publishing |
| `NUMERIC_MODE_INVALID` | error | Mode must be `exact` or `range` |
| `NUMERIC_VALUE_MISSING` | incomplete | An exact value, or an end of a range, is missing |
| `NUMERIC_RANGE_REVERSED` | error | The lower end is above the upper end |

## Mistakes seen from the content alone (Q-03)

| Code | Level | Meaning |
|---|---|---|
| `OPTIONS_IDENTICAL` | error | Two options say the same thing (spacing is ignored, letter case is not) |
| `MAPPING_IDENTICAL` | error | Two matching options map the same way |
| `OPTIONS_SAME_VALUE` | warning | Two options are the same number written differently (`0.5` and `0.50`) |
| `ITEMS_IDENTICAL` | warning | Two statements, or two entries of a matching column, say the same thing |
| `SOLUTION_NAMES_OTHER_OPTION` | warning | The English solution says "the answer is C" (the last such phrase) but the key is another option |

A question with `OPTIONS_IDENTICAL` or `MAPPING_IDENTICAL` is also refused for AI solve, verify and
translate (`AI_RULE_CHECKS_FAILED`), so nothing is paid for until it is fixed.

## Matching, assertion-reason, multiple statement

| Code | Level | Meaning |
|---|---|---|
| `LEFT_MISSING` / `RIGHT_MISSING` / `STATEMENTS_MISSING` | incomplete | The list is not there yet |
| `LEFT_NOT_LIST` / `RIGHT_NOT_LIST` / `STATEMENTS_NOT_LIST` | error | It is not a list |
| `LEFT_COUNT` / `RIGHT_COUNT` / `STATEMENTS_COUNT` | incomplete (too few) / error (too many) | Matching columns have 2 to 10 items each, statements 2 to 10 (defaults) |
| `ITEM_NOT_OBJECT` | error | An entry needs an id and content |
| `ITEM_ID_INVALID` / `ITEM_ID_DUPLICATE` | error | Ids are 1 to 20 letters, digits, `_` or `-`, and different across the whole question |
| `ITEM_EMPTY` | incomplete | An entry with no content, or only blank paragraphs |
| `MAPPING_MISSING` | incomplete | A matching option has no mapping yet |
| `MAPPING_NOT_OBJECT` / `MAPPING_NOT_LIST` | error | A mapping lists, for each left item, its right items |
| `MAPPING_LEFT_UNKNOWN` / `MAPPING_RIGHT_UNKNOWN` | error | Names an item that is not in the column |
| `MAPPING_RIGHT_DUPLICATE` | error | A right item named twice for one left item |
| `MAPPING_EMPTY` / `MAPPING_LEFT_MISSING` | incomplete | A left item has no right item yet, or is left out of the mapping |
| `ANSWER_MAPPING_SHARES_RIGHT` | error | In the **correct** mapping a right item is used under two left items (a wrong option may do so; unused right items are fine) |
| `ASSERTION_MISSING` / `REASON_MISSING` | incomplete | Nothing (or only blanks) written yet |

For these formats the answer is one `option_id`; a set of ids gives `ANSWER_SHAPE`.

## Passage context

A child of a passage has `context: {passage_revision_id, ordinal}`. That the passage revision exists and
can be reached is checked where the database is: the pin must be a checkpoint (a frozen revision) of a passage
in this coaching, because a draft would change underneath the question.

| Code | Level | Meaning |
|---|---|---|
| `CONTEXT_NOT_OBJECT` | error | The context must name a passage and an order |
| `CONTEXT_PASSAGE_MISSING` / `CONTEXT_ORDINAL_MISSING` | incomplete | Not chosen yet |
| `CONTEXT_PASSAGE_INVALID` | error | The passage revision id is not valid (it must be written in lower case with dashes, the way the API gives it) |
| `CONTEXT_ORDINAL_INVALID` | error | The number within the passage is not a whole number from 1 to 1000 |
| `CONTEXT_PASSAGE_NOT_AVAILABLE` | error | The passage revision is not a checkpoint of a passage in this coaching (another coaching's, a draft, or no such revision) |

## Passages

A passage's content is `{schema_version, title, body}`: a short one-line title (up to 200 characters) and a
body of the same content blocks as a question's stem, so the block and picture findings above apply to
`body[...]`. A passage has no `context`, so it cannot sit under another passage.

| Code | Level | Meaning |
|---|---|---|
| `PASSAGE_TITLE_MISSING` | incomplete | No title yet |
| `PASSAGE_BODY_EMPTY` | incomplete | Nothing written in the body |
| `PASSAGE_TITLE_TOO_LONG` / `PASSAGE_TITLE_NOT_ONE_LINE` | error | More than 200 characters, or a new line or tab in it |
| `FIELD_NOT_ALLOWED` / `SCHEMA_VERSION_UNSUPPORTED` / `CONTENT_NOT_OBJECT` / `CONTENT_TOO_LARGE` | error | As for questions |

## Metadata

The labels in `metadata` (D-15). Only the **shape** is checked here; that an id exists in this coaching's
catalogue, and that chapter, topic and concepts form one valid branch, is checked where the database is
(PR 3b). A question with no `metadata` at all gets one `METADATA_MISSING`; with `metadata`, each missing
label is named. A `null` value counts as not given.

| Code | Level | Meaning |
|---|---|---|
| `METADATA_MISSING` | incomplete | No labels yet |
| `METADATA_NOT_OBJECT` | error | The metadata must be an object of labels |
| `CLASS_MISSING` / `SUBJECT_MISSING` / `CHAPTER_MISSING` / `TOPIC_MISSING` / `PRIMARY_CONCEPT_MISSING` | incomplete | Not chosen yet (subtopic, other concepts, source are optional) |
| `METADATA_ID_INVALID` | error | A catalogue id is not a valid id (the path says which field) |
| `SECONDARY_CONCEPTS_NOT_LIST` / `SECONDARY_CONCEPTS_COUNT` | error | The other concepts must be a list of at most 20 ids |
| `SECONDARY_CONCEPT_DUPLICATE` / `SECONDARY_CONCEPT_IS_PRIMARY` | error | A concept listed twice, or the main concept repeated among the others |
| `DIFFICULTY_MISSING` | incomplete | Not chosen yet |
| `DIFFICULTY_INVALID` | error | Not a whole number from 1 to 10 |
| `BLOOM_MISSING` | incomplete | Not chosen yet |
| `BLOOM_INVALID` | error | Not one of REMEMBER, UNDERSTAND, APPLY, ANALYZE, EVALUATE, CREATE |
| `PYQ_FLAG_INVALID` | error | `is_pyq` must be true or false (left out means false) |
| `PYQ_EXAM_MISSING` / `PYQ_YEAR_MISSING` | incomplete | A past-year question needs an exam and a year |
| `PYQ_YEAR_INVALID` | error | Not a whole number from 1950 to 2100 |
| `EXAM_DATE_INVALID` / `EXAM_DATE_YEAR_MISMATCH` | error | The date is not written like 2024-01-27, or is not in the exam year |
| `METADATA_TEXT_INVALID` | error | Shift, paper code (1 to 50 characters) or source note (1 to 500) is blank, too long or not text |
| `PYQ_FIELDS_IGNORED` | warning | Exam details are filled in but `is_pyq` is not true; they are kept, not dropped |

### Against the coaching's lists

Every read also checks the labels against this coaching's own lists (the syllabus, concepts, exams and
sources), so a changed or retired item shows up on the next look. An id from another coaching is
simply not found. Choosing a retired item for the first time is stopped by the pickers, which list
active items only.

| Code | Level | Meaning |
|---|---|---|
| `CATALOGUE_ID_UNKNOWN` | error | The id is not in this coaching's lists |
| `CATALOGUE_KIND_WRONG` | error | The id is of another kind (a chapter given as the topic) |
| `HIERARCHY_MISMATCH` | error | The subject is not under the class, the chapter not under the subject, the topic not under the chapter, or the subtopic not under the topic |
| `CONCEPT_SUBJECT_MISMATCH` | error | A concept (the main one or another) belongs to another subject than the one chosen (C-02: concepts of a question are all of its subject; they need not share the main concept's chapter or topic) |
| `DEPRECATED_REFERENCE` | warning | The item has been retired; the question keeps working |

## Misconception tags (Q-05)

| Code | Level | Meaning |
|---|---|---|
| `MISCONCEPTION_INVALID` | error | A tag is not text of at most 200 characters |
| `MISCONCEPTION_MISSING` | warning | Other wrong options have a tag and this one does not |
| `CORRECT_OPTION_HAS_MISCONCEPTION` | warning | A correct option names a mistake |
