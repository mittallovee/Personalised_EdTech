# Phase 4 Plan: Students and practice

> Status: **Draft for the owner's review, written 2026-12-28 on the owner's instruction "take decisions yourself".** Each
> decision below carries the choice I made, marked **decided (Claude, for review)**; change any of them by editing this
> page. **Nothing in this plan is built.** Same rule as Phase 2: each milestone gets its own design note before it is built.
> Phase plan row: [02-phase-plan.md](../product/02-phase-plan.md) §2 (P4 "Students & practice"). Requirements: **J-02**
> (students: identity, batches, parental consent, student app, practice, assignments, payments), **B-13** (token login
> for non-web clients) and **N-12** (privacy; minors' consent from P4). Privacy reference:
> [privacy-review-dpdp.md](../product/privacy-review-dpdp.md) item 9.
>
> Terms: a **batch** is a group of students a coaching teaches together; **enrolment** puts a student in a batch;
> **practice** is a student answering published questions on their own and seeing if they were right; an
> **assignment** is a set of questions a teacher gives a batch, with a due date; a **PWA** (progressive web app) is a
> website a phone can install like an app; **OIDC with PKCE** is the standard, safe way for a mobile app to sign in
> without holding a password.
>
> I have **not** checked prices of any payment or SMS company and I give **no legal advice**: the notes on India's DPDP
> Act below are what the repository's privacy review already says, plus the plain reading that the Act asks for a
> parent's verifiable consent before a child's data is processed and forbids tracking or targeted advertising aimed at
> children. A lawyer should confirm before real students sign up.

## 1. Goal

A coaching puts its students into batches, gives them practice and assignments from its own published bank, and sees
who did what. A student signs in on a phone or a laptop, practises, does assignments and sees their own results. No
online exam engine yet (that is Phase 5), no analytics beyond simple counts (Phase 6).

## 2. What is in and what is not

**In:** student accounts made by the coaching, batches and enrolment, parental consent for students under 18, a student
web app that phones can install (PWA), practice by chapter or concept with instant checking, assignments with a due date,
a teacher's view of results, the student's own history, export and deletion of a student's data.

**Not in Phase 4:** native Android and iOS apps (the PWA comes first; the token login B-13 is designed so a native app can
follow), timed online tests with ranks (P5), mastery and recommendations (P6), live classes (P7), and **payments**: I
recommend a separate small milestone after the first real coaching uses student accounts, because a payment company,
GST invoices and refunds need decisions only the owner can make.

## 3. What the code already gives us

| Already built | Use in Phase 4 |
|---|---|
| Coachings, roles, grants, row-level security per coaching (ADR-0005) | Students are a new role inside the same coaching; every new table gets the same isolation and tests |
| Sign-in by email and password, Google, sessions (ADR-0006) | Students sign in the same way; OTP was dropped on 2026-12-21 (M13-D16) |
| Published, frozen question versions (ADR-0020) | Practice and assignments always show a published version, never a draft |
| Answer checking with numerical tolerance (the answer check of Dec 12) | Instant feedback in practice, marks in assignments |
| The quick test builder and paper blueprints (M14 14i, M15) | An assignment is a saved quick test given to a batch |
| Notifications (I-01, in-app only) | "New assignment", "due tomorrow" |
| The audit log, export and the privacy review | A student's data can be exported and deleted on request |

## 4. Decisions (decided by Claude for the owner's review)

| # | Question | Decision | Why |
|---|---|---|---|
| **P4-D1** | **How students get an account** | **The coaching makes it** (one at a time or a CSV roster), with a one-time activation link the coaching hands over, as faculty are invited today. **No self sign-up.** | No open registration means no spam accounts and no unknown minors; it reuses the activation links that already exist |
| **P4-D2** | **How students sign in** | **Email or a coaching-made user name, and a password**; Google where the student has it. Phone OTP stays out until the owner revisits M13-D16 (it needs an SMS company and DLT) | Works today with no new vendor |
| **P4-D3** | **Students under 18** | The coaching records a **date of birth**; for anyone under 18 the account stays **locked until a parent consents** through their own one-time link (name, relation, a tick of the plain consent text, time and the link's address recorded). The coaching can also record consent it collected on paper, with who recorded it. | The DPDP Act asks for a parent's verifiable consent; a link to the parent plus the coaching's own records is the simplest honest version. **A lawyer should confirm this is enough** |
| **P4-D4** | **What we never do with students' data** | **No tracking for advertising, no third-party analytics scripts, no selling or sharing**; only what practice and assignments need (answers, time taken per question, results). Students see their own data; their teachers see their batch's | The Act forbids tracking and targeted advertising aimed at children; keeping it minimal is also cheaper |
| **P4-D5** | **Who sees a student's results** | Admins and the Owner see everyone in the coaching; **faculty see the batches they are assigned to**; a student sees only their own. A **parent account** comes later | Least access; parents add a third kind of account, better after the first real use |
| **P4-D6** | **The student app** | **A PWA** in the same Next.js web app, under its own part of the site, with a phone-first layout, working through `/api/v1` like everything else | One code base; installable on a phone; native apps later need only the token login (B-13) |
| **P4-D7** | **Practice** | A student picks a subject and a chapter (or a concept); gets one question at a time from the published bank, answers, sees right or wrong and the solution; nothing is ranked. A question's answer is checked on the server, so the answer never reaches the browser before the student answers | Server-side checking keeps answer keys from leaking through the browser |
| **P4-D8** | **Assignments** | A teacher turns a saved quick test into an assignment for one or more batches with a due date; students answer in their own time, can change answers until they submit, and see marks and solutions after the due date (or at once, the teacher's choice) | Reuses the test builder; no live timer until P5 |
| **P4-D9** | **Where data lives** | The servers are in AWS `us-east-1` today. **Before the first real student, move to Mumbai (`ap-south-1`)**, which the privacy review already lists as open question 1 | Students' data, including minors', is the most sensitive data the app will hold |
| **P4-D10** | **Payments** | **Not in Phase 4's first build.** Planned as milestone S7 after real use, with the owner choosing the payment company | Money needs the owner's decisions: provider, GST, refunds |

## 5. Milestones

| M | Name | What you can do at the end | Needs from outside |
|---|---|---|---|
| **S1** | Student role, batches, enrolment | Make students one by one or from a CSV, put them in batches, give faculty batches | Nothing |
| **S2** | Consent and student sign-in | Under-18 accounts wait for a parent's link; students activate and sign in; an admin records paper consent | A lawyer's look at the consent text (recommended, not a gate) |
| **S3** | Student app shell (PWA) | Students install it on a phone, see their batches and what is due | Nothing |
| **S4** | Practice | Practise by chapter or concept with instant checking and solutions; own history | Nothing |
| **S5** | Assignments | Give a saved test to a batch; students do it; teachers see marks per student and per question | Nothing |
| **S6** | Privacy tools and hardening | Export and delete a student's data, retention rules, the move to `ap-south-1`, a load test with 1,000 students | The owner's go for the region move (it costs a little more) |
| **S7** | Payments (later) | Students or parents pay a coaching's fee | The owner picks the payment company |

About 20 to 28 pull requests for S1 to S6 (my estimate). Migration numbers are taken when each slice is built.

## 6. Data sketch (for S1 to S5, to be detailed in the design notes)

- `students` (coaching, user, date of birth, roll number, state: invited, waiting for consent, active, left)
- `guardian_consents` (student, parent's name and relation, how given: link or paper, recorded by, when, the consent text's version)
- `batches`, `batch_members` (students), `batch_teachers` (faculty)
- `practice_attempts` (student, question version, answer, right or wrong, time taken, when)
- `assignments` (a saved quick test, batches, due date, when results show) and `assignment_answers`

Every table has `organization_id`, forced row-level security and a place in the isolation test; a student is a member
with role `STUDENT` and none of the faculty permissions.

## 7. Risks

- **Minors' data:** the most serious one. Mitigated by P4-D3, P4-D4, the region move and a lawyer's look before real use.
- **Answer leakage:** a key must never reach a student's browser before they answer (P4-D7); tested at the API.
- **Load:** a coaching's whole batch answering at once is the first real concurrency the app sees; S6 measures it.

## 8. What happens next

When you are back: read the decisions, change any you disagree with, and say **go** for S1. I then write the S1 design
note for your approval, as for every milestone so far.
