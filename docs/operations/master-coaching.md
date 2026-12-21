# The Master coaching (M14 14a, L-01)

The **Master coaching** is the one coaching you run yourself as platform owner. Its questions are the source other coachings copy from
(M13's one-time copy). It is a normal coaching (syllabus, review, AI keys, storage) with three differences: there is **only one**, it
**cannot be suspended**, and **you are its Owner** with the same login as your platform-admin account (and the same authenticator-app second factor).

Words used here: the **table owner** is the database login that may change the database's structure and privileged rows; the app itself
never uses it. **Idempotent** means running a command twice has the same effect as once.

## Making it

- **New install:** `qbank create-platform-admin` creates your admin account **and** the Master with you as Owner. A second platform admin
  does not become a second Owner (a coaching has one); with `--no-master` (used by the browser tests) no Master is made at all.
- **An install that already has its admin (yours today):** run once, in the stack:

```powershell
docker compose run --rm migrate qbank ensure-master
```

  If there is more than one platform admin, add `--email you@example.com`. On the AWS server run the same command through Session Manager
  in the same way as `create-platform-admin` in [aws-deploy.md](./aws-deploy.md). It is safe to repeat: with the Master and its Owner in
  place it says "already exists" and changes nothing.

## What you should see

1. The command prints `Master coaching created (id …)` and `… is the Owner of the Master coaching.`
2. Sign in as yourself (password, then the authenticator code). You should now see the coaching items (Syllabus, Questions, Users and so on)
   as well as the platform ones, and work in the Master without the "acting in a coaching" switch. (The API test
   proves your `/me` shows the Master and the Owner role; I have not clicked through the screens yet.)
3. The list of coachings (platform) shows "Master bank" with `is_master: true`; trying to **suspend** it answers 409 `MASTER_COACHING_PROTECTED`.

## Rules the database enforces (so no bug in the app can break them)

- At most one coaching has `is_master`. A second one is refused.
- A suspended Master is refused (a check on the table).
- The app's database login **cannot write** `is_master` at all (migration 0069 replaced its table-wide insert and update right on
  `organizations` by rights on named columns). Only the table owner, through this command, can make it.

## If it fails

- `This person already belongs to another coaching and cannot also own the Master` (`MASTER_OWNER_HAS_COACHING`): a person belongs to one
  coaching (B-07). Use a platform admin who is in no coaching, or remove that membership first.
- `Need exactly one platform admin`: pass `--email`.
