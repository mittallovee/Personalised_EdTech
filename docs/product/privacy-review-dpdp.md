# Privacy review (K-15): personal data, India's DPDP Act, deletion and export

> **DRAFT written by Claude on 2026-11-30. It is not legal advice and must be confirmed by a lawyer** before the first feature that deletes originals (Phase 2, G-10),
> before any feature that exports a coaching's data (Phase 3), and before any student data (Phase 4, J-02). Requirement **K-15**, N-12; related: ADR-0019 (what is never logged),
> ADR-0023 (AI keys), the [uploads threat model](../architecture/threat-model-uploads.md), the [security checklist](../operations/security-checklist.md).
> Everything here describes **what the system does today**, checked against the repository; each "open question" is for the owner and the lawyer.

## 1. Who is who (the DPDP words, in plain terms)

| DPDP term | Here |
|---|---|
| **Data principal** (the person the data is about) | Faculty and admins of a coaching today. **Students from Phase 4**, including minors (parental consent) |
| **Data fiduciary** (decides why and how data is used) | **The coaching** for its own faculty and its own content; likely **the platform operator** (you) for the platform's accounts and logs. *The split has to be decided in writing with a lawyer.* |
| **Data processor** (handles data for the fiduciary) | AWS (hosting), Cloudflare (DNS, and R2 backups), the AI providers each coaching chooses with its own key (OpenAI, Anthropic, Google, OpenRouter), healthchecks.io if used for backup monitoring, and an error-tracking service (Sentry or GlitchTip) **only if** the owner turns it on: it receives error types and code locations, never request data or messages ([error-tracking.md](../operations/error-tracking.md)) |

## 2. What personal data exists today

| Data | Where | Why | Notes |
|---|---|---|---|
| **Faculty and admin name, email address** | database (`users`, login methods) | sign-in, invitations, showing who did what | needed; no phone number, no address, no date of birth |
| **Password** | database, **hashed** (argon2); never stored or logged in plain form | sign-in | |
| **Google account link** (if used) | database (provider id, verified email) | sign in with Google | no Google data is read beyond identity |
| **Sessions** (cookie token, hashed, with expiry) | database | stay signed in | idle 12 h, absolute 7 days |
| **Audit log**: who did what, when, with before/after of settings and states | database | accountability (I-03) | holds user ids, not message text; kept for the life of the coaching |
| **Request log lines**: request id, route template, method, status, duration, user id, coaching id | application logs in CloudWatch (14 days) | security, debugging | never logged: passwords, tokens, links, question text, query strings (ADR-0019) |
| **Visitor IP address**, in **security events only**: a failed sign-in (`login_failed`) and a rate-limited attempt (`rate_limited`) | application logs in CloudWatch (14 days) | detect and limit password guessing | **an IP address is personal data**. It is not written for ordinary requests and not stored in the database; the sign-in rate limiter otherwise holds it in memory only. *To confirm with the owner: Caddy's access log is off by default, and AWS flow logs are not enabled.* |
| **AI usage ledger**: who ran which AI action, model, tokens, cost | database | budgets, accountability (H-05) | the question text sent to a provider is **not** copied into the ledger |
| **Question content** written by faculty | database, S3 pictures | the product | teaching content, normally no personal data |
| **Uploaded documents** (papers, scans, photos) and the pictures/text made from them | S3, database | extract questions (G-xx) | **may contain personal data by accident** (a student's name or phone number on a marked paper): see open question 4 |
| **AI provider keys** (each coaching's own) | database, **encrypted** with a master key outside the database | AI features | write-only in the app; never shown again |
| **Backups** of all of the above | AWS (RDS backups, S3 versions), Cloudflare R2 (restic, **encrypted before upload**) | recovery | retention 7 days (RDS), 30 days (old file versions), 14 daily / 8 weekly / 6 monthly (R2) |

**Not collected today:** student data of any kind, payment data, location, device fingerprints, tracking or advertising cookies (the only cookies are the session and the CSRF cookie, both needed for sign-in), analytics scripts.

## 3. What AI providers see

When a faculty member runs an AI action, the **question text, and for document reading the page picture and its text**, go to the provider the coaching chose, using the **coaching's own key**. Providers may have their own retention (for example, OpenAI keeps batch input files for 30 days by default). A coaching should be told this before it uses AI on content that might hold personal data, and an admin can switch the AI features off by not entering keys. *Open question 5.*

## 4. Where the data is

The cloud server, database and files are in **AWS `us-east-1` (Virginia, USA)**, chosen for cost during development; backups are in Cloudflare R2. The DPDP Act allows transfers abroad except to countries the government restricts, but a coaching's contracts or its own policy may require data in India. **Before real users, the owner must decide** whether to move to Mumbai (`ap-south-1`; about US$7 a month more at this size; the database must be moved, not just reconfigured). *Open question 1.*

## 5. The rights of a person, and what the system can do today

| Right (DPDP) | Today | Gap / plan |
|---|---|---|
| **Access** to what is held about them | An admin can see a member's name, email and role in the app; there is no "download my data" button | Phase 3 export (A-08, with this review confirmed first) |
| **Correction** | A person edits their display name; email changes by an admin | fine for faculty; *open question 3* |
| **Erasure** | **Removing a user** (B-10) revokes access at once, keeps their content and history (needed for the audit trail and for questions that others reviewed). There is **no erasure of the name and email** from the audit trail and no deletion of original files (G-10 is Phase 2) | needs a rule: erase or *anonymise* a removed person's name and email while keeping their user id in the audit (open question 2) |
| **Grievance contact** | none in the app yet | add a contact address and a short privacy notice before real users (open question 6) |
| **Consent / notice** | none shown to faculty at account activation | a short notice at activation: what is held, why, who processes it |
| **Children** | none (no student data) | **verifiable parental consent and no tracking or targeted ads for under-18s** are legal requirements before Phase 4; the design must come first |
| **Breach notification** | no written procedure | write one: who is told (the Data Protection Board and affected persons), within what time, who decides (open question 7) |

## 6. Deleting originals and exporting data (the two features K-15 gates)

- **Deleting originals (G-10, Phase 2).** Safe rule: deletion is **per file**, by an admin, after a warning that pages and candidates made from it stay (questions never depend on the original), **and** it must remove the file's S3 object and **all its old versions** (versioning keeps 30 days), its page pictures, and mention the backups: **backups hold the file until they expire** (up to 6 months in R2), which must be stated in the privacy notice, since deleting from backups is not practical.
- **Exporting a coaching's data (A-08, Phase 3).** Export contains questions and their metadata, **not** user accounts, sessions, keys or audit rows of other people; the file must be handed over through an authenticated, short-lived link, never emailed; every export is an audit event. A one-time copy to another coaching must not carry personal data of faculty.

## 7. Open questions (owner and lawyer)

1. **Data location:** is storing faculty data in the USA acceptable for your coachings and their contracts, or must it be in India?
2. **Erasure vs the audit trail:** may a removed person's name and email be replaced by "Former member" while the audit keeps a user id? Which records must be kept, and how long?
3. **Correction of email:** who may change it, with what proof?
4. **Documents with personal data:** may faculty upload marked papers or student lists? Should the upload screen warn them? Should documents be deletable (pull G-10 forward)?
5. **AI providers as processors:** is each coaching's use of its own key enough, or does the platform need data-processing terms with each provider?
6. **Notice and contact:** the wording of the privacy notice, the grievance contact, and who is the fiduciary for platform accounts.
7. **Breach procedure** and the time limits that apply.
8. **Retention:** how long audit and AI-ledger rows, logs and backups may be kept after a coaching leaves.
9. **Students (Phase 4):** age checks, parental consent, no behavioural tracking for minors: needs its own design review before any student feature.

## 8. What I will build once the owner and lawyer decide (not before)
Erasure/anonymisation of a removed person; an activation-time privacy notice and a contact page; a documented breach procedure; the export and the original-deletion features with the safe rules in section 6; a retention job for logs and old rows. None is built today, deliberately: the rules above must be settled first.
