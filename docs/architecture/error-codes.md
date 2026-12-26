# API Error Codes

Every error response uses the envelope in the [API style guide §5](./api-style-guide.md#5-errors).
Clients branch on `code`, never on `message`. Codes are stable: once published, a code keeps its meaning.

| Code | HTTP | Meaning | Since |
|---|---|---|---|
| `MALFORMED_REQUEST` | 400 | Body/query/path has the wrong shape or type; `fields` lists each problem | M1 |
| `UNAUTHENTICATED` | 401 | Not signed in, or the session expired | M1 |
| `PERMISSION_DENIED` | 403 | Signed in but missing the role or grant | M1 |
| `NOT_FOUND` | 404 | Does not exist, **or belongs to another coaching** (never revealed) | M1 |
| `CONFLICT` | 409 | Request conflicts with the current state (more specific codes preferred) | M1 |
| `VALIDATION_FAILED` | 422 | Well-formed but breaks a business rule (more specific codes preferred) | M1 |
| `INTERNAL_ERROR` | 500 | Unexpected server fault; details are only in server logs (search by `request_id`) | M1 |
| `ORIGIN_NOT_ALLOWED` | 403 | A change (POST/PUT/PATCH/DELETE) came from a browser on a web address not in `ALLOWED_ORIGINS` | M1 |
| `CSRF_TOKEN_INVALID` | 403 | A change was sent without the `X-CSRF-Token` header from sign-in | M1 |
| `EMAIL_TAKEN` | 409 | An account with this email already exists | M1 |
| `IDEMPOTENCY_KEY_REUSED` | 409 | The `Idempotency-Key` was already used with a different request body | M1 |
| `REVISION_STALE` | 412 | `If-Match` names an older revision: someone else changed it since your read; `details.current_etag` has the current one | M2 |
| `IF_MATCH_REQUIRED` | 428 | A change to an editable resource was sent without `If-Match` (the ETag from your last read) | M2 |
| `LINK_INVALID` | 401 | An activation or reset link is unknown, used, replaced, expired, or its membership or coaching is no longer active (one message for all cases) | M2 |
| `SECOND_FACTOR_REQUIRED` | 403 | A platform admin signed in with the password only: every endpoint except `/me`, `/auth/2fa/*` and sign-out waits until the second factor is passed | M8 |
| `SECOND_FACTOR_CODE_INVALID` | 422 | The 6-digit code or recovery code is wrong, already used, or from too long ago; five wrong 6-digit codes in a row lock that check for 15 minutes (then 429 with `Retry-After`) | M8 |
| `SECOND_FACTOR_ALREADY_ENROLLED` | 409 | The authenticator app is already set up; it is never replaced from the app (the operator command removes it) | M8 |
| `SECOND_FACTOR_NOT_STARTED` | 409 | A first code was sent before the set-up was started | M8 |
| `SECOND_FACTOR_NOT_ENROLLED` | 409 | A code was sent, or new recovery codes asked for, before the authenticator app was set up | M8 |
| `SECOND_FACTOR_ALREADY_VERIFIED` | 409 | This session has already passed the second factor | M8 |
| `SECOND_FACTOR_UNAVAILABLE` | 503 | The server has no master key (`AI_KEYS_MASTER_KEY`), so the secret cannot be sealed | M8 |
| `ALREADY_ACTIVATED` | 409 | An activation link was asked for an account that is already active: make a reset link instead | M2 |
| `NOT_ACTIVATED` | 409 | A reset link was asked for an account that was never activated: make a new activation link instead | M2 |
| `ACCOUNT_DISABLED` | 409 | The account is disabled, so no activation or reset link can be made for it | M2 |
| `ROLE_CHANGED` | 409 | The person's role is not the one the request named (`details.current_role`); reload before changing them | M2 |
| `LAST_OWNER` | 409 | The Owner can't be demoted or removed; transfer ownership to an admin first | M2 |
| `OWNER_CHANGED` | 409 | An ownership transfer named an Owner who no longer holds that role; reload before transferring | M2 |
| `INVALID_NEW_OWNER` | 409 | Ownership can only go to an admin of the coaching who is active and has activated their account | M2 |
| `NOT_FACULTY` | 409 | Grants were set for an Owner or admin, who already hold every grant | M2 |
| `MEMBER_REMOVED` | 409 | The person is no longer a member of the coaching | M2 |
| `MASTER_COACHING_PROTECTED` | 409 | The Master coaching cannot be suspended | M14 |
| `EXTRA_KEY_INVALID` | 422 | An extra's key is malformed (lower-case letters, digits, underscores, dots; at most 60) | M14 |
| `EXTRA_KEY_UNKNOWN` | 422 | An extra's key is not a registered label, `flag.<name>` or under `src.`, `qc.`, `tmp.` | M14 |
| `EXTRA_VALUE_INVALID` | 422 | An extra's value has the wrong shape for its key | M14 |
| `EXTRA_VALUE_TOO_LARGE` | 422 | An extra's value is over 4 KB | M14 |
| `EXTRA_NOT_FOUND` | 404 | The question has no extra with this key | M14 |
| `EXTRA_FILTER_INVALID` | 422 | A filter is not written `key:value` | M14 |
| `EXTRA_FILTER_REQUIRED` | 422 | Deleting an extra from many questions needs at least one filter | M14 |
| `EXTRA_COUNT_MISMATCH` | 409 | The number of questions that match changed since the dry run; `details.count` has the current one | M14 |
| `OPEN_BLOCKING_FLAG` | 422 | Submit refused: the question has an open blocking flag (the same finding blocks the publication checklist) | M14 |
| `GOOGLE_DISABLED` | 404 | Sign in with Google is not set up on this server (`GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`) | M2 |
| `RETURN_ORIGIN_NOT_ALLOWED` | 422 | The `return_origin` sent to start a Google flow is not in `ALLOWED_ORIGINS` | M2 |
| `PASSWORD_INCORRECT` | 403 | The password sent with a request to link Google is wrong (or the account is locked); counts towards the sign-in lockout | M2 |
| `ALREADY_LINKED` | 409 | A Google account is already linked to this account; unlink it first to link another | M2 |
| `NO_OTHER_LOGIN_METHOD` | 409 | Google can't be unlinked because it is the only way to sign in; the account needs a password first | M2 |
| `GOOGLE_NOT_LINKED` | 404 | There is no linked Google account to unlink | M2 |
| `HIERARCHY_INVALID` | 422 | A syllabus item was given the wrong kind of parent: a subject goes under a class, a chapter under a subject, a topic under a chapter, a subtopic under a topic, and a class has none. A concept goes under a subject | M3 |
| `DUPLICATE_NAME` | 409 | Another syllabus item under the same parent, or another exam, or another source of the same kind, already has this name; or a concept's name or alias is already the name or alias of another concept in the subject (compared without regard to case or spacing) | M3 |
| `PARENT_DEPRECATED` | 409 | The parent item is retired: nothing new goes under it, and an item under it cannot be restored until the parent is | M3 |
| `NAME_TOO_LONG` | 422 | A name (or alias) is too long once its special characters are written out in full for comparing names (for example a ligature becomes three letters) | M3 |
| `IMPORT_INVALID` | 422 | A syllabus import file cannot be read at all: too large, not a spreadsheet or UTF-8 CSV, formulas, unknown or missing columns, too many rows or cells, damaged. Also when applying: a row is an error, there is nothing to import, or more than 5,000 rows would be added or changed at once. (Problem *rows* are not an error when previewing: the preview lists them) | M3 |
| `ANSWER_RULES_INVALID` | 422 | The answer limits sent cannot be used: an unknown setting, a value that is not a number or is outside its bounds, a minimum above its maximum, an exam that is not the coaching's. `details.problems` lists every problem with its path and a stable code (`SETTING_UNKNOWN`, `SETTING_NOT_A_NUMBER`, `SETTING_OUT_OF_RANGE`, `RANGE_EMPTY`, `EXAM_ID_INVALID`, `EXAM_NOT_FOUND`, `SETTINGS_NOT_AN_OBJECT`) | M3 |
| `IMPORT_EXPIRED` | 410 | A syllabus import preview was kept too long (30 days, or beyond the newest 20 of its coaching) and its rows are gone, so it can no longer be read or applied; upload the file again. Applied previews never expire | M3 |
| `IMPORT_STALE` | 409 | The syllabus changed after an import preview was made (or something it would add appeared meanwhile), so it was not applied; upload the file again | M3 |
| `INVALID_CODE` | 422 | A typed question code is not 8 letters and digits of the code alphabet (lower case, spaces and dashes are forgiven; O reads as 0, I and L as 1) | M3 |
| `QUESTION_ARCHIVED` | 409 | The question is archived, so it cannot be saved or checkpointed until it is restored | M3 |
| `QUESTION_NOT_EDITABLE` | 409 | The question is in review (submitted, passed QC or approved) or published, so its content cannot be saved or checkpointed; withdraw it first. `details.state` names the state | M4 |
| `WORKFLOW_STEP_INVALID` | 409 | The question's state does not allow this step (for example approving a question that has not passed QC). `details.state` is where it is, `details.allowed` the steps it allows. Checked after `If-Match`, so a stale screen gets `REVISION_STALE` first | M4 |
| `QUESTION_HAS_ERRORS` | 422 | A question cannot be submitted while it has `error` findings (a mistake, not just something still to do); `details.findings` lists them | M4 |
| `PUBLICATION_CHECKLIST_FAILED` | 422 | Pass QC and approve need a question with no `error` and no `incomplete` finding, checked against the coaching's lists and answer limits as they are now; `details.findings` lists each blocking item (`path`, `code`, `level`, `message`). Nothing moved, so the same `flow-N` still works for a return | M4 |
| `RETURN_REASON_REQUIRED` | 422 | A return needs at least one reason from the list and a note of at least 10 characters (spaces around it do not count). An unknown reason or a note over 2,000 characters is a malformed request (400) | M4 |
| `CORRECTION_ALREADY_OPEN` | 409 | A correction (the next version) of this published question is already open; only one at a time. `details.version_id` is the open version | M4 |
| `CONTENT_TOO_LARGE` | 422 | A question's content is larger than the limit (256 KB by default), so it was not saved. (Gaps and mistakes *inside* content are findings, never this error) | M3 |
| `CONTENT_NOT_JSON` | 422 | A question holds a value that is not plain data (for example a number that is not a number), so it was not saved | M3 |
| `RATE_LIMITED` | 429 | Too many attempts (e.g. sign-in), too many syllabus import uploads in a short time, or the server is busy reading other import files; wait `Retry-After` seconds | M1 |
| `HTTP_<status>` | any | Generic framework error without a specific code (e.g. `HTTP_405`) | M1 |
| `AI_NOT_CONFIGURED` | 409 | The server has no master encryption key (`AI_KEYS_MASTER_KEY`), so AI keys cannot be stored | M5 |
| `AI_KEY_INVALID` | 422 | The pasted text does not look like an API key | M5 |
| `AI_KEY_MISSING` | 409 | Refreshing a model list, or running an operation, needs that provider's key stored first | M5 |
| `AI_MODEL_UNAVAILABLE` | 409 | The provider no longer lists the model, so it cannot be enabled or chosen as a default | M5 |
| `AI_MODEL_NOT_ENABLED` | 409 | A model chosen as an operation's default or fallback is not enabled yet | M5 |
| `AI_MODEL_NO_JSON` | 409 | The model cannot return the structured answers the operations need | M5 |
| `AI_MODEL_NOT_CHAT` | 409 | An embedding model was chosen for something that needs a model that answers | M11 |
| `AI_MODEL_NOT_EMBEDDING` | 409 | A model that is not an embedding model was chosen for Find similar | M11 |
| `EMBEDDING_MODEL_NEEDED` | 422 | Find similar cannot be switched on without a model | M11 |
| `FIND_SIMILAR_OFF` | 409 | Find similar was asked for while the coaching has it switched off | M11 |
| `EMBEDDING_NOT_READY` | 409 | The question has not been prepared for Find similar yet (usually seconds after a save), or is archived | M11 |
| `EMBEDDING_STILL_ON` | 409 | Deleting Find similar's vectors needs the switch off first | M11 |
| `VARIANTS_NONE` | 422 | A variant request asked for no variant | M11 |
| `VARIANTS_TOO_MANY` | 422 | A variant request asked for more than 10 variants in all | M11 |
| `VARIANTS_FORMAT` | 422 | A variant was asked in a format that is not a question format | M11 |
| `VARIANTS_DIFFICULTY` | 422 | A variant's difficulty is not 1 to 10 | M11 |
| `VARIANTS_INSTRUCTION_TOO_LONG` | 422 | The instruction of a variant request is over 500 characters | M11 |
| `VARIANTS_ALREADY_GOING` | 409 | The person already has variants of this question being made | M11 |
| `VARIANTS_PICK` | 422 | No variant was ticked to keep, or one was ticked twice | M11 |
| `AI_ECONOMY_UNAVAILABLE` | 409 | Economy (batch) was chosen for a model the admin has not marked as offering it, or whose provider cannot find a batch again by tag | M5 |
| `AI_MODEL_NOT_FOUND` | 422 | A model id in an operation's setting is not one of this coaching's models | M5 |
| `AI_MODEL_REPEATED` | 422 | A model appears twice in an operation's chain | M5 |
| `AI_FALLBACKS_TOO_MANY` | 422 | More than two fallback models | M5 |
| `AI_FALLBACK_WITHOUT_DEFAULT` | 422 | Fallbacks were given without a first model | M5 |
| `AI_ECONOMY_NEEDS_MODEL` | 422 | Economy was chosen without a model | M5 |
| `AI_BUDGET_EXCEEDED` | 409 | A run would pass the person's monthly AI budget (or the budget is 0); `details` has `limit_inr` and `remaining_inr` | M5 |
| `AI_NO_MODEL` | 409 | No model is chosen for the operation (set one under Admin, AI) | M5 |
| `AI_KEY_UNREADABLE` | 409 | The stored key cannot be opened (the master key changed); an admin enters it again | M5 |
| `AI_QUESTION_NOT_EDITABLE` | 409 | A real run needs an editable question; run it as a test, or withdraw the question | M5 |
| `AI_EXTRA_TOO_LONG` | 422 | Extra instructions are longer than 1,000 characters | M5 |
| `EXPORT_REFUSED` | 422 | Some questions cannot be written faithfully, so no file was made | Q-06 |
| `EXPORT_TOO_LARGE` | 422 | The export file would pass 20 MB | Q-06 |
| `AI_CHECK_NEEDS_KEY` | 422 | Set the correct answer before checking it | Q-01 |
| `AI_CHECK_NEEDS_TWO_MODELS` | 422 | The two models of an answer check must differ | Q-01 |
| `AI_CHECK_CLOSED` | 409 | The disagreement was already closed | Q-01 |
| `AI_TAG_NEEDS_SUBJECT` | 422 | Tagging needs the question's subject chosen first | M5 |
| `AI_TAG_NO_SYLLABUS` | 422 | The subject has no chapters or no concepts to choose from | M5 |
| `AI_TAG_SYLLABUS_TOO_LARGE` | 422 | The subject's syllabus is too large to send in one request | M5 |
| `AI_QUESTION_TOO_LARGE` | 422 | The question is too large to send to the AI | M5 |
| `AI_SOLVE_UNSUPPORTED` | 422 | The question's type is not known, so it cannot be solved | M5 |
| `AI_SOLVE_NEEDS_OPTIONS` | 422 | Add the answer options before asking the AI to solve it | M5 |
| `AI_RUN_NOT_APPLICABLE` | 409 | A run has nothing to apply (a test, a failure, a tag run, no correction) or was already settled; `details.apply_status` | M5 |
| `AI_TRANSLATE_LANGUAGE_INVALID` | 422 | Translating needs a `target_language` that is one of the question languages | M5 |
| `AI_TRANSLATE_SAME_LANGUAGE` | 422 | The question is already in the target language | M5 |
| `AI_ECONOMY_NEEDS_PRICE` | 409 | Economy needs a known price for the model (the budget must reserve something) | M5 |
| `AI_RUN_NOT_CANCELLABLE` | 409 | Only an Economy run that is still waiting can be cancelled; `details.status` | M5 |
| `AI_RUN_NOT_UNKNOWN` | 409 | Only a run whose submission is unknown is settled by an admin | M5 |
| `AI_GLOSSARY_DUPLICATE` | 409 | That term already has a glossary entry in that language (ignoring case) | M5 |
| `AI_GLOSSARY_FULL` | 409 | A language already holds the most glossary terms allowed | M5 |
| `AI_GLOSSARY_LANGUAGE_INVALID` | 422 | The glossary language is not one of the question languages | M5 |
| `AI_GLOSSARY_TERM_EMPTY` | 422 | A glossary entry needs both terms | M5 |
| `AI_PROMPT_INVALID` | 422 | Prompt instructions cannot be used; `details.problems` lists each (unknown or missing placeholder, too long, looks like a key, ...) | M5 |
| `AI_PROMPT_NOTE_REQUIRED` | 422 | A new prompt version needs a change note | M5 |
| `AI_PROMPT_NAME_REQUIRED` | 422 | A personal prompt needs a name | M5 |
| `AI_PROMPT_LANGUAGE_INVALID` | 422 | A prompt language applies only to translation and must be a question language | M5 |
| `AI_PROMPT_DIFF_MISMATCH` | 422 | Only versions of the same operation can be compared | M5 |
| `AI_PROMPT_PERSONAL_NOT_ACTIVATED` | 409 | A personal prompt is picked when running; it has no active version | M5 |
| `AI_PROMPT_NOT_RESETTABLE` | 409 | Only a coaching's own prompt can be reset to the platform default | M5 |
| `AI_PROMPT_NO_UPDATE` | 409 | There is no newer platform default to adopt or dismiss | M5 |
| `ALREADY_ARCHIVED` | n/a | Bulk archive only, as a per-question `reason` in a 200 answer: it was already archived, so nothing changed | M8 |
| `NOT_ARCHIVED` | n/a | Bulk restore only, as a per-question `reason`: it was not archived | M8 |
| `PUBLISHED_START_CORRECTION` | n/a | Bulk label editing only, as a per-question `reason`: a published version never changes; start a correction first | M8 |
| `NO_CHANGE` | n/a | Bulk label editing only, as a per-question `reason`: the labels were already so | M8 |
| `AI_RULE_CHECKS_FAILED` | 422 | The free checks found a mistake that makes a paid AI run pointless (two identical options); fix it first | Q-03 |
| `CONCEPT_LINK_CYCLE` | 409 | A prerequisite link would make a loop among approved links; the message names the loop (also when approving a proposal that has become a loop) | M10 |
| `CONCEPT_NOT_ACTIVE` | 409 | A link cannot be approved while one of its concepts is retired | M10 |
| `CONCEPT_LINK_LIMIT` | 409 | A concept already has 30 prerequisites, or the coaching 20,000 concept links | M10 |
| `CONCEPT_LINK_EXISTS` | 409 | The two concepts are already linked (approved) | M10 |
| `CONCEPT_LINK_SELF` | 422 | A concept cannot be its own prerequisite | M10 |
| `CONCEPT_LINK_DISCIPLINE` | 422 | Two concepts of different subjects (for example Physics and Mathematics) cannot be linked; the same subject of two classes can | M10 |
| `CONCEPT_MERGED` | 409 | The concept was merged into another and can no longer be changed, retired, merged again or merged into (its name and links are now the target's) | M10 |
| `CONCEPT_MERGE_SELF` | 422 | A concept cannot be merged into itself | M10 |
| `CONCEPT_MERGE_SUBJECT` | 422 | Concepts can only be merged within one subject of the syllabus; link them instead | M10 |
| `CONCEPT_MERGE_ALIASES` | 409 | After the merge the target would have more than 10 aliases (its own plus the merged concept's name and aliases); remove some first | M10 |
| `CONCEPT_LINK_RUN_ACTIVE` | 409 | A "Suggest links" run for this discipline is still going; wait for it or cancel it | M10 |
| `CONCEPT_LINK_RUN_FINISHED` | 409 | The run has already finished (or was cancelled), so it cannot be cancelled | M10 |
| `CONCEPT_RUN_EMPTY` | 422 | The discipline has fewer than two active concepts, so there is nothing to link | M10 |
| `CONCEPT_RUN_TOO_LARGE` | 422 | The discipline has more than 2,000 active concepts; retire or merge some first | M10 |
| `INGEST_PURGE_NAME_MISMATCH` | 422 | The name typed to confirm deleting an original is not the file's name | M13 |
| `INGEST_ALREADY_PURGED` | 409 | This original has already been deleted | M13 |
| `INGEST_PURGE_BUSY` | 409 | The document is still being made or read; wait for it to finish or cancel it before deleting the original | M13 |
| `INGEST_BEING_DELETED` | 409 | The original is being deleted, so it cannot be read or retried | M13 |

Feature modules add specific codes here (e.g. `QUESTION_NOT_EDITABLE`, `TWO_DECIMAL_PLACES_REQUIRED`) in the
same pull request that introduces them.
| `TEST_PATTERN_INVALID` | 422 | A paper's pattern cannot work: a subject or chapter that is not in the coaching's syllabus or not under the chosen subjects, chapter numbers that do not add up to the subject's total, or a difficulty mix that does not add up to 100 | M15 |
| `BANK_TOO_SMALL` | 422 | The bank has too few published questions for the test. A quick test gives `details.short` (per type); a pattern paper's draw lists every short place in `shortages`, and saving it is refused with `details.shortages` (how many places) | M14, M15 |
| `TEST_NO_OTHER_QUESTION` | 409 | A swap found no other published question for that place (same chapter, type and difficulty band) | M15 |
| `WORD_UNAVAILABLE` | 503 | The Word copy of a paper could not be made just now (pandoc failed or took over 60 seconds, ADR-0038) | M15 |
