# Migration rehearsal (K-19)

A **migration** changes the database's structure (a new table, a new column, a filled-in value) when new code is deployed. A
**rehearsal** runs the new migrations on a **copy** of the live database first, so a migration that fails, is slow, or weakens
tenant isolation is found before the live data is touched. Decision and trade-offs: [ADR-0026](../architecture/adr/0026-migration-rehearsal-on-a-template-copy.md).

## 1. What happens on a deploy

`sudo /opt/qbank/deploy.sh` does this by itself; there is nothing extra to run.

1. It builds the new version.
2. `qbank rehearse-migrations --check` compares the live database's migration with the new code's. If they are the same, it prints
   `No new migrations ... nothing to rehearse.` and the deploy goes on as before.
3. If there are new migrations, it **pauses** the API and the two workers. PostgreSQL copies a database only while nobody is
   connected to it, so the pages show an error for those seconds.
4. `qbank rehearse-migrations` copies the database into `rehearsal_<date>_<code>` on the same RDS instance and runs the new
   migrations on the copy. It checks three things:
   - the copy is at the new code's latest migration;
   - no table lost its row-level security;
   - every table with an `organization_id` is still isolated per coaching.

   Then it **deletes the copy**.
5. **PASS:** the deploy continues, and starting the new version migrates the live database.
   **FAIL:** the old version is started again, the live database is unchanged, and the deploy stops.

A passing rehearsal prints, for example:

```
New migrations: the database is at 0046, this code at 0047.
Copied the database into rehearsal_20261201101500_3fa2 in 0.8 s.
Migrated the copy from 0046 to 0047 in 1.9 s (74 tables); expect about as long on the live database.
The copy is deleted.
RESULT: PASS. Every tenant table still has its row-level security.
```

The migration time is the useful number: the live migration will take about as long, and the site is not fully usable during it.

## 2. When it fails

| Message | What it means | What to do |
|---|---|---|
| `the migrations failed on the copy: ...` | A migration does not work on the real data (for example, old rows break a new rule) | Nothing live changed. Send the message to Claude or the developer; the migration needs a fix |
| `...: lost its row-level security` or `has an organization_id but no forced row-level security` | A migration would weaken tenant isolation | **Do not skip the rehearsal.** The migration must be fixed |
| `Could not copy qbank: ... Still connected: ...` | Something other than the app is connected to the database, such as a backup or a console session | Wait for it to finish, close it, and deploy again |
| `Could not copy qbank: permission denied ...` or `... no space ...` | The admin may not copy the database here, or there is not enough free database storage | Nothing live changed. Tell Claude: this was "not yet proved" (section 4) |

## 3. Skipping it (an emergency only)

`sudo /opt/qbank/deploy.sh --skip-rehearsal` deploys without the rehearsal. Use it only for an urgent fix when the rehearsal itself
cannot run, never because it found a problem. Write down why in the phase plan or the pull request.

## 4. Limits

- **The first deploy after this change still runs the old `deploy.sh`:** the script updates itself at the end of a deploy. The deploy
  after that rehearses.
- **Not yet proved on RDS:** that its admin may copy the database (it owns it, so PostgreSQL should allow it). The first deploy that
  brings a new migration proves it; if the copy is refused, the deploy stops and nothing live changes.
- The copy needs free database storage about as large as the database. RDS storage grows by itself up to three times its size.
- The pause grows with the database. At a few gigabytes, move to a copy restored from an RDS snapshot instead (ADR-0026).
- Rows are not counted, because without a role that bypasses row-level security the admin cannot see a coaching's rows. The checks
  are about the structure and the isolation rules.
- On your own PC there is nothing to rehearse against: migrations run on your local data, and CI runs every migration on an empty
  database.
