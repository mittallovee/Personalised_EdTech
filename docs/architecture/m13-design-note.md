# M13 Design Note: Storage, one-time copy, phone OTP

> Status: **Approved by the owner on 2026-12-18, all decisions M13-D1 to D15 as written. Changed by the owner on 2026-12-21 (M13-D16): part 3 (phone OTP, 13h to 13l) is dropped and the lawyer check (K-15) no longer gates anything.** 13a to 13d are built; 13e to 13g remain. Sixth and last milestone of Phase 2
> ([Phase 2 plan](./phase-2-plan.md), section 5 "M13", gates in section 6). It is **three independent parts**, so a hold-up in one never stops the others.
> Requirements: **G-10** (storage dashboard and safe deletion of originals), **A-08** (one-time independent copy of a coaching's educational dataset to another coaching),
> **B-03** (mobile OTP login), **B-06** (password reset without an admin, here by OTP; all P2).
> · ADRs 0005 (tenant isolation), 0011 (codes), 0012 (file storage), 0015 (account links and login methods), 0017 and 0021 (backups), 0020 (frozen revisions), 0024 (untrusted documents), 0027 (platform-admin second factor)
> · [Privacy review](../product/privacy-review-dpdp.md) (K-15, **a draft that a lawyer has not confirmed**) · **new ADR-0033 (SMS and OTP) and ADR-0034 (one-time copy), written with their first slices**
> Not in M13: deleting from backups, automatic retention or "delete everything older than", export of a coaching's data to the owner of the data (Phase 3), email delivery, anything for students, syncing two coachings.
>
> Terms: an **OTP** (one-time password) is a short code sent to a phone and typed within minutes. **DLT** is India's register where a business must record its sender name and each SMS wording before a carrier will
> deliver it. **S3 versioning** means the file store keeps every old copy of a file; deleting a file only hides it, so a real delete must remove each version. **SMS pumping** is fraud where bots request codes to
> numbers they profit from, and you pay the SMS bill. A **flag** is an off switch for a finished feature (K-12). Numbers marked "my proposal" are yours to change.

## 1. Goal

1. **Storage (G-10).** An admin sees how much space a coaching's uploads take and which files take it, and can delete one **original** file for good, after a warning, **without losing any question**.
2. **Copy (A-08).** The platform owner can give a new coaching a **one-time copy** of another coaching's published questions and syllabus, as fresh drafts with fresh codes, with **no person's data** and **no link back**.
3. **OTP (B-03, B-06).** A faculty member who has linked a verified phone number can sign in with a code, or reset a forgotten password with one, **without an admin passing a link on**.

## 2. What the code already says (these shape the plan, please read)

| Finding | Effect on the plan |
|---|---|
| **Page pictures have no stored size.** An original has `byte_size`, a question picture too, but `ingest_pages` has only width and height | The dashboard cannot be exact today. 13a adds a size column, filled for new pages and measured once for old ones. Until then the screen says "not counted" for those |
| **The server's cloud role can delete a file but cannot list or delete old versions** (`s3:DeleteObject`, `s3:ListBucket` only; `infra/aws/iam.tf`). The bucket keeps old versions 30 days | A true delete needs two more rights (`s3:ListBucketVersions`, `s3:DeleteObjectVersion`) on the originals and page-picture folders only. **That is a Terraform change you must apply**; the code refuses to run deletion while it cannot |
| **`S3Storage.delete` removes only the newest version** | A new `purge` that removes every version, with its own test against a fake S3 that keeps versions |
| **The runtime database role can only insert originals and change their `state`** | Deletion adds one column (`purged_at`) and one narrow grant. The row stays, so audit and counts keep making sense |
| **A question never points into an original or a page picture.** Accepting a candidate makes a new draft from its text; its own pictures are `assets` that people upload | "Questions survive" is expected to hold. 13c proves it with a test that deletes an original and reads every question made from it |
| **Page text is stored too** (`ingest_pages.text`), and may hold a student's name from a marked paper | The privacy review §6 lists the file, its versions and pictures, **not the text**. My proposal removes the text as well (M13-D3) |
| **Every row of a coaching carries `created_by` or `author_id`** (a user id) | A copy cannot keep them. Copied questions need an author in the target coaching (M13-D8) |
| **Codes are random, global and never reused** (`public_codes`) | Copies simply get new codes. Nothing to invent |
| **The rate limiter is in memory, per process, and forgets on restart** (`core/ratelimit.py`) | Fine for password guessing; **not** for SMS. Limits that protect money (per number, per day, platform total) are counted **in the database** |
| **There is no phone number, SMS or email sender anywhere**, and `users` has no phone column | New personal data. The privacy review's table and the activation notice must say so before the first real number is stored |
| **Linking logins is already decided** (ADR-0015): never create or merge an account by a matching value; link only while proving control of the account | A phone number follows the same rule (M13-D12) |
| **Platform admins already use an authenticator-app second factor** (ADR-0027) | They are **not** allowed to sign in by OTP: a text message is weaker than the app they must already use |

## 3. Decisions for you (change them by editing this note)

| # | Question | My recommendation | Why |
|---|---|---|---|
| **M13-D1** | **Order and gates** | Build in this order: **dashboard** (no gate), **copy engine**, **OTP with a pretend sender**, then the three things that need your outside steps: switch deletion on (lawyer), switch the copy on (lawyer), connect the real SMS vendor (DLT). Deletion and the copy are built **behind flags that stay off** | Nothing waits for a lawyer or a vendor to be **built and tested**; only to be **switched on**. The plan already says this |
| **M13-D2** | **What the dashboard shows** (read-only, admins) | Per coaching: bytes by kind (originals, page pictures, question pictures); a list of originals with name, size, who, when, pages, and **how many questions came from it**; a line "old file versions kept for 30 days are not counted" | Honest about what the database knows. No guessing of S3 sizes |
| **M13-D3** | **What deleting an original removes** | The **file**, **every S3 version** of it, its **page pictures, thumbnails and figure crops**, **and the page text**. It **keeps**: accepted questions, the candidates and their decisions (as history), the file's row (name, size, who, when) marked `purged`. Open candidates are closed as "source deleted". The warning lists the counts | The privacy review §6 says "file, versions, pictures". I add the **text** because it is where a student's name would also sit. **Lawyer to confirm** |
| **M13-D4** | **Who and how** | Owner and admins, **per file**, one at a time; they must **type the file name** to confirm; it runs as a **background job** (so a slow S3 call never holds a request), is safe to repeat, and writes audit events (`ORIGINAL_DELETE_REQUESTED`, `ORIGINAL_PURGED`). The screen says plainly: **"Backups keep this file until they expire, up to 6 months."** | Typing the name stops a slip. No bulk delete: "per file" is the privacy review's own rule |
| **M13-D5** | **What counts as the dataset in a copy** | The **latest published version** of each question (stem, options, answers, solution, difficulty, type), the **passages** they sit under, their **pictures**, their **syllabus labels and concept links**, the **syllabus tree** and **concepts with their links** and the **exam and source names**. **Not**: drafts and anything unpublished, review history, comments, translations links, AI runs, ledger, budgets, keys and settings, users and memberships, uploaded documents and candidates, duplicate decisions, embeddings, notifications | Published = the part the coaching itself stands behind. Everything else is process or people. Embeddings are rebuilt in the target at **its** cost if it switches Find similar on |
| **M13-D6** | **Who may start a copy, and consent** | **Platform admin only** (no coaching can copy another's content by itself), and **the Owner of the source coaching must press Approve in the app** after seeing the counts and the list of what is **not** copied. The target's Owner then **accepts** the batch. Both clicks are audit events with the names | The privacy review calls "whose consent is needed" open (Plan D7). Two clicks are cheap, and they make the consent visible and recorded. **Lawyer to confirm**. A cheaper option: platform admin plus a typed consent note, without the source's click |
| **M13-D7** | **Cost and cleanliness** | A copy is a **background job** in chunks of 200 questions under one batch id. If it fails, the **batch is archived as a whole** (nothing is ever deleted) and can be started again. A temporary map from old to new ids lives **only while the job runs** and is deleted at the end, so **nothing remembers where a copy came from** | "No ongoing link" means no source id left in any target row |
| **M13-D8** | **Who is the author of a copied question** | The **target Owner who accepted the batch**, with the label "Copied dataset, 17 Dec 2026" and **without naming the source coaching** to target users. Platform admins can see the source in the audit log | Questions need an author. The source's faculty names must not travel |
| **M13-D9** | **How a copy is proven** | Tests: counts match; **no foreign key crosses coachings** (a query over every table); an isolation test over the target; **the source is unchanged**; **no user id of the source appears in any target row**; a published question arrives as an **unreviewed draft** | These are the plan's own tests, made specific |
| **M13-D10** | **SMS vendor** | **Do not choose yet.** Build behind a small `SmsSender` interface with a **pretend** sender for tests and the demo; the vendor adapter is the **last** slice and waits for your DLT approval. I will compare two or three vendors in **ADR-0033** when you start the DLT application. **I have not checked prices or DLT support of any vendor** | The vendor decision should not stop the code, and DLT approval takes days |
| **M13-D11** | **OTP rules** | 6 digits, valid **5 minutes**, **5 wrong tries** then that code dies, stored **only as a keyed hash**, one live code per number, resend after **60 seconds**. Limits **in the database**: **5 sends an hour and 10 a day per number**, **20 an hour per IP address**, and a **platform-wide cap of 500 SMS a day** (my proposals; you pay the bill) that stops all sending and raises an alarm | The cap is the defence against SMS pumping. The numbers are a guess until you know your size |
| **M13-D12** | **Linking a number** (ADR-0015) | A person links a number **only** while signed in **and typing their current password into the request**, or while redeeming an activation link; the number is **verified by an OTP**. A number belongs to **one person platform-wide**. Signing in by OTP finds a person **only by a linked, verified number**; it **never** creates an account and never matches by anything else | Same rule as Google: a matching value never takes an account over |
| **M13-D13** | **Recycled numbers and lost phones** | An admin can **remove** a member's number any time; a person can remove their own. A number **unused for 12 months stops working** until it is verified again. **Platform admins cannot use OTP at all** | Carriers reissue numbers. SIM swapping is a known attack; faculty accounts accept that risk, platform admins do not |
| **M13-D14** | **Reset by OTP (B-06)** | "Forgot password": type your number, get a code, choose a new password; **all sessions end**, as with the admin link. The reply is **identical** whether the number is linked or not. **Email reset is not built** (no email provider exists, and Phase 1 chose no notification email) | No guessing which numbers are known. Email stays an open option, not a promise |
| **M13-D15** | **Privacy text** | Add the phone number to the privacy review's table (what, why, retention), to the activation notice, and to the deletion rules (removed with the person's link); add "originals deleted, backups keep them" to the notice | Phone numbers are personal data; the notice must be true on the day they are first stored |
| **M13-D16** | **Dropped by the owner, 2026-12-21: phone OTP and the lawyer check** | **13h to 13l are not built** (B-03 mobile OTP, B-06 self-service reset, ADR-0033, the SMS vendor and DLT). Sign-in stays email and password (and Google), the platform admin keeps the second factor, and an admin still makes reset links. **K-15 no longer gates anything:** the deletion flag (13c) and the copy (13e to 13g) are switched on by the owner when ready. Reason given: the content is the owner's own and AI will rewrite most delivered questions | The owner's call. One thing stays true and is only recorded: the privacy review concerns **personal data** (teacher accounts now, students later), not question content, and DPDP's main duties start 13 May 2027; the owner accepts that risk. Student accounts (Phase 4) will need their own decision |

## 4. Part 1: storage and deleting originals (G-10)

- **13a** `ingest_pages.image_bytes` (new, filled by the renderer, measured once for old rows by a clean-up job) and `GET /api/v1/storage` (admins): the totals and the file list of M13-D2. Integration tests with two coachings (one must never see the other's numbers).
- **13b** The **Storage** screen under Admin. Read-only.
- **13c** `purge` in the storage layer (every S3 version; fake S3 with versions in tests), `POST /api/v1/ingest/files/{id}/purge` behind the flag `original_deletion` (**404 while off**, like every flag), the job, audit, the counts in the warning, and the Terraform change for the two extra rights (its own file, applied by you). **Test: delete an original, then read every question it produced.**
- **13d** The confirmation dialog (type the name, the backups sentence), shown only when the flag is on.

## 5. Part 2: one-time copy (A-08)

- **13e** The copy engine as a function with no web in it: reads the source's published set (M13-D5) and writes drafts into the target. Its tests are M13-D9 and run on two coachings.
- **13f** The batch job, the Approve and Accept steps (M13-D6), audit, archive-on-failure (M13-D7). Behind the flag `dataset_copy`.
  Built in two pull requests: the service and the job first (no route, so nothing to switch on), then the routes behind the flag.
  Each copy is one row in `dataset_copies`, which both coachings' Owners can read (row-level security: source or target). The row keeps
  both coachings' names for the platform admin; the target's screens show only the counts, never the source's name (M13-D8). Every
  copied question carries the free note `src.copied` ("Copied dataset, 26 Dec 2026") with the copy's id as its batch, so a failed copy
  is archived as a whole and 13g can show the label. A copy that a stopped worker left half done is archived and marked failed on the
  next pick-up, never resumed.
- **13g** Platform-admin screen to start a copy; the two screens to approve and accept; the "Copied dataset" label.
  Built as one screen, Admin › Dataset copies: a platform admin (not acting in a coaching) asks and follows every copy; an Owner
  sees only the copies their coaching takes part in, with the counts and the list of what is not copied, and approves or accepts.
  The label is the note `src.copied` in the question's extras panel.

## 6. Part 3: phone OTP (B-03, B-06)

- **13h** `user_phones` (verified number, one person each, last used) and `otp_codes` (hashed, expiry, tries) and `sms_sends` (the counters of M13-D11), `SmsSender` with the pretend sender, the code rules and the limits. **No route yet.**
- **13i** Link a number (send, verify) and **sign in by OTP**; sign-in stays blocked for platform admins; same session and Principal as a password login (ADR-0006). Web screens.
- **13j** Reset by OTP (B-06). Web screen "Forgot password".
- **13k** The real vendor adapter and **ADR-0033**; the daily cap alarm; the DLT checklist in `docs/operations/`. **Starts only after your DLT approval.**
- **13l** Demo notes (`docs/operations/m13-demo.md`) and one browser journey (T-numbers continue after T99).

About **12 pull requests**, each under 400 changed lines. Migration numbers are taken when each slice is built (main is at 0066 today; M12's build may use the next ones).

## 7. Risks and what I cannot check here

| Risk | What we do |
|---|---|
| **Deleting the wrong thing is permanent** | Per file only, a typed name, a job that is safe to repeat, an audit event first, the flag off until you switch it on |
| **S3 delete rights are broader than today** | Granted only on the two folders (`org/*/ingest/*`, `org/*/ingest-pages/*`); a Terraform plan shown to you before applying |
| **Backups still hold a deleted file** | Stated on screen and in the notice; **deletion from backups is not built** (privacy review §6) |
| **The copy leaks personal data or crosses a coaching** | The M13-D9 tests, including one query over every table for foreign keys and for the source's user ids |
| **SMS pumping and surprise bills** | Limits in the database, the platform-wide daily cap, an alarm; no route is public before 13h's limits exist |
| **A recycled or stolen number takes an account** | Link only with the password typed in; 12-month expiry; admins can remove a number; platform admins excluded |
| **Not verified:** that the app's AWS role really lacks the two version rights (read from `iam.tf`, not tried), any SMS vendor's price or DLT rules, the privacy-review points (a lawyer has not confirmed them), and nothing here has run on the live server | Each is checked in the slice that needs it, and reported plainly |

## 8. What I need from you

1. Approve this note, or change any **M13-D**. The ones I would look at first: **D3** (also deleting page text), **D6** (the source Owner's click), **D11** (the daily SMS cap).
2. **Owner steps that unblock switching on, not building:** applying the Terraform change when 13c is ready. (The lawyer's answer, K-15, and the DLT application were dropped on 2026-12-21, M13-D16.)
3. M12's build (12d on) still waits for you to judge the diagram spike. That is separate and does not block M13.
