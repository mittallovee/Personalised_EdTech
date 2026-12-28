"""Administrative commands (``qbank``). Run inside the stack, e.g.:

    docker compose run --rm migrate qbank create-platform-admin --email you@example.com

Commands that create privileged accounts connect as the table owner (MIGRATION_DATABASE_URL),
because the runtime role is deliberately not allowed to do that.

``qbank create-platform-admin`` also makes the Master coaching (M14); ``qbank ensure-master``
does it for an install that already has its admin.

``qbank rehearse-migrations`` runs new migrations on a copy of the live database first (K-19);
``deploy.sh`` calls it before each deploy.

``qbank export-openapi`` is a developer command (``make openapi``): it writes the API contract.
"""

import argparse
import getpass
import os
import sys
from pathlib import Path
from uuid import UUID

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import text

from qbank.core.db import Database
from qbank.core.errors import Conflict
from qbank.core.rehearsal import RehearsalError, plan, rehearse
from qbank.core.secretbox import build_keyring
from qbank.core.tenancy import TenantContext
from qbank.modules.ai.public import (
    BatchProvider,
    KeyUnreadable,
    Provider,
    SpikeError,
    open_key,
    provider_for,
    reseal_all,
    run_spike,
    scan_from,
    score_spike,
    smoke,
    smoke_batch,
    spike_estimate,
)
from qbank.modules.identity import second_factor
from qbank.modules.identity.service import create_platform_admin, list_platform_admins
from qbank.modules.ingestion.golden import live_reader, measure, sign_off_table
from qbank.modules.ingestion.golden_score import Report
from qbank.modules.ingestion.models import GoldenCase, GoldenSet
from qbank.modules.ingestion.public import measure_pages
from qbank.modules.organizations.public import ensure_master
from qbank.modules.questions.public import reindex_bank

MIN_PASSWORD_LENGTH = 12
NOTHING_TO_REHEARSE = 10  # `rehearse-migrations --check`: the live database already has them all
_email = TypeAdapter(EmailStr)


def _ask_password() -> str:
    while True:
        password = getpass.getpass("Password (min 12 characters): ")
        if len(password) < MIN_PASSWORD_LENGTH:
            print("Too short, try again.", file=sys.stderr)
            continue
        if getpass.getpass("Repeat password: ") != password:
            print("Passwords do not match, try again.", file=sys.stderr)
            continue
        return password


def _create_platform_admin(args: argparse.Namespace) -> int:
    try:
        email = _email.validate_python(args.email)
    except ValidationError:
        print(f"Not a valid email address: {args.email}", file=sys.stderr)
        return 2
    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    name = args.name or input("Display name: ").strip()
    if not 1 <= len(name) <= 200:
        print("Display name must be 1-200 characters.", file=sys.stderr)
        return 2
    database = Database(owner_url)
    try:
        user_id = create_platform_admin(database, email, name, _ask_password())
    except Conflict as exc:
        print(exc.message, file=sys.stderr)
        return 1
    finally:
        database.dispose()
    print(f"Platform admin created: {email} (user id {user_id})")
    if args.no_master:
        return 0
    return _make_master(owner_url, user_id, email)


def _make_master(owner_url: str, user_id: UUID, email: str) -> int:
    """Make the Master coaching and its Owner (M14 L-01). Repeating it changes nothing."""
    database = Database(owner_url)
    try:
        result = ensure_master(database, user_id)
    except Conflict as exc:
        print(f"{exc.message} Run `qbank ensure-master` after fixing this.", file=sys.stderr)
        return 1
    finally:
        database.dispose()
    if result.created:
        print(f"Master coaching created (id {result.organization_id}).")
    if result.owner_added:
        print(f"{email} is the Owner of the Master coaching.")
    if result.other_owner:
        print(
            f"The Master coaching (id {result.organization_id}) already has an Owner."
            f" {email} can work in it by acting in the coaching, like in any coaching."
        )
    elif not (result.created or result.owner_added):
        print(f"The Master coaching already exists (id {result.organization_id}); nothing to do.")
    return 0


def _ensure_master(args: argparse.Namespace) -> int:
    """For an install that already has its platform admin: make the Master and its Owner."""
    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    database = Database(owner_url)
    try:
        admins = list_platform_admins(database)
    finally:
        database.dispose()
    if args.email:
        admins = [(uid, mail) for uid, mail in admins if mail == args.email.strip().lower()]
    if len(admins) != 1:
        found = ", ".join(mail for _uid, mail in admins) or "none"
        print(
            f"Need exactly one platform admin (found: {found}); pass --email to choose.",
            file=sys.stderr,
        )
        return 1
    return _make_master(owner_url, *admins[0])


def _reset_platform_2fa(args: argparse.Namespace) -> int:
    """Remove a platform admin's second factor when the phone and the recovery codes are lost."""
    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    database = Database(owner_url)
    try:
        done = second_factor.reset(database, args.email)
    finally:
        database.dispose()
    if not done:
        print(f"No platform admin with the email {args.email}.", file=sys.stderr)
        return 1
    print(
        f"Second factor removed for {args.email}; their sessions are ended."
        " They must set it up again at their next sign-in."
    )
    return 0


def _reindex_bank(args: argparse.Namespace) -> int:
    """Rebuild the bank index from the questions: after a fix or a change to what is indexed."""
    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    only: UUID | None = None
    if args.organization:
        try:
            only = UUID(args.organization)
        except ValueError:
            print(f"Not a coaching id: {args.organization}", file=sys.stderr)
            return 2
    database = Database(owner_url)
    try:
        if only is not None:
            organizations = [only]
        else:
            with database.transaction(TenantContext(is_platform=True)) as session:
                organizations = list(
                    session.scalars(text("SELECT id FROM organizations ORDER BY id"))
                )
        for organization_id in organizations:
            rebuilt, after = 0, None
            while True:
                # One transaction per batch, so a long rebuild never holds one open.
                with database.transaction(
                    TenantContext(organization_id=organization_id)
                ) as session:
                    done, after = reindex_bank(session, organization_id, after=after)
                rebuilt += done
                if after is None:
                    break
            print(f"Coaching {organization_id}: {rebuilt} questions indexed")
    finally:
        database.dispose()
    return 0


def _measure_pages(args: argparse.Namespace) -> int:
    """Count the pages made before migration 0067 (M13 13a): read each stored picture once and keep
    its size, so the storage dashboard can add them up. Safe to repeat; it only touches pages not
    counted yet. It reads files from storage but changes nothing else."""
    from qbank.core.config import get_settings

    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    database = Database(owner_url)
    storage = get_settings().storage()
    try:
        with database.transaction(TenantContext(is_platform=True)) as session:
            organizations = list(session.scalars(text("SELECT id FROM organizations ORDER BY id")))
        for organization_id in organizations:
            counted = 0
            while True:  # one transaction per batch, so a long run never holds one open
                with database.transaction(
                    TenantContext(organization_id=organization_id)
                ) as session:
                    done = measure_pages(session, storage, organization_id)
                counted += done
                if done == 0:
                    break
            if counted:
                print(f"Coaching {organization_id}: {counted} pages counted")
    finally:
        database.dispose()
    return 0


def _rotate_ai_keys(args: argparse.Namespace) -> int:
    """Seal every stored AI key again under the current master key (ADR-0023). Add the new key as
    AI_KEYS_MASTER_KEY with a new AI_KEYS_MASTER_KEY_ID, put the old one in AI_KEYS_PREVIOUS, run
    this, then remove the old one."""
    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    try:
        keyring = build_keyring(
            os.environ.get("AI_KEYS_MASTER_KEY"),
            os.environ.get("AI_KEYS_MASTER_KEY_ID", "k1"),
            os.environ.get("AI_KEYS_PREVIOUS"),
        )
    except ValueError as problem:
        print(f"AI_KEYS_MASTER_KEY / AI_KEYS_PREVIOUS: {problem}", file=sys.stderr)
        return 2
    if keyring is None:
        print("Set AI_KEYS_MASTER_KEY first.", file=sys.stderr)
        return 2
    database = Database(owner_url)
    failed = 0
    try:
        with database.transaction(TenantContext(is_platform=True)) as session:
            organizations = list(session.scalars(text("SELECT id FROM organizations ORDER BY id")))
        for organization_id in organizations:
            try:
                with database.transaction(
                    TenantContext(organization_id=organization_id)
                ) as session:
                    resealed, current = reseal_all(session, keyring, organization_id)
            except KeyUnreadable:
                failed += 1
                print(
                    f"Coaching {organization_id}: a key could not be opened with the keys given;"
                    " nothing was changed for it.",
                    file=sys.stderr,
                )
                continue
            if resealed or current:
                print(f"Coaching {organization_id}: {resealed} resealed, {current} already current")
        # The platform admins' second-factor secrets are sealed with the same master key.
        try:
            with database.transaction(TenantContext(is_platform=True)) as session:
                resealed, current = second_factor.reseal_all(session, keyring)
        except KeyUnreadable:
            failed += 1
            print(
                "Platform admins' second factors: a secret could not be opened with the keys"
                " given; nothing was changed for them.",
                file=sys.stderr,
            )
        else:
            if resealed or current:
                print(f"Platform admins' second factors: {resealed} resealed, {current} current")
    finally:
        database.dispose()
    return 1 if failed else 0


def _ai_smoke(args: argparse.Namespace) -> int:
    """Try one provider with the coaching's stored key (ADR-0023). CI never calls a provider, so
    this is how to learn that an adapter and a key really work. Prints what happened, never the
    key."""
    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    try:
        organization_id = UUID(args.organization)
        provider = Provider(args.provider.upper())
        keyring = build_keyring(
            os.environ.get("AI_KEYS_MASTER_KEY"),
            os.environ.get("AI_KEYS_MASTER_KEY_ID", "k1"),
            os.environ.get("AI_KEYS_PREVIOUS"),
        )
    except ValueError as problem:
        print(f"Cannot use those values: {problem}", file=sys.stderr)
        return 2
    database = Database(owner_url)
    try:
        with database.transaction(TenantContext(organization_id=organization_id)) as session:
            try:
                key = open_key(session, keyring, organization_id, provider)
            except KeyUnreadable:
                print(
                    "The stored key could not be opened with the master keys given.",
                    file=sys.stderr,
                )
                return 1
    finally:
        database.dispose()
    if key is None:
        print(f"This coaching has no {provider.value} key stored.", file=sys.stderr)
        return 1
    adapter = provider_for(provider)
    if args.batch:
        if not isinstance(adapter, BatchProvider):
            print(f"{provider.value} has no batch service we can use: Economy is not offered.")
            return 1
        if not args.model:
            print("Name the model to try with --model.", file=sys.stderr)
            return 2
        worked, lines = smoke_batch(adapter, key, args.model, wait_seconds=args.wait)
    else:
        worked, lines = smoke(adapter, key, args.model)
    print(f"{provider.value}:")
    for line in lines:
        print(f"  {line}")
    return 0 if worked else 1


def _diagram_spike(args: argparse.Namespace) -> int:
    """The M12 spike: ask one model to draw the 15 test figures (design note §5). It needs no
    database: the key comes from the environment, is used for the calls and is never written or
    printed. Without --yes it only says what a run could cost."""
    from decimal import Decimal, InvalidOperation

    api_key = os.environ.get("QBANK_SPIKE_API_KEY")
    if not api_key:
        print("Set QBANK_SPIKE_API_KEY to the provider's key, in this terminal only.")
        return 2
    try:
        provider = Provider(args.provider.upper())
        prices = None
        if (args.price_in is None) != (args.price_out is None):
            raise ValueError("give both --price-in and --price-out, or neither")
        if args.price_in is not None:
            prices = (Decimal(args.price_in), Decimal(args.price_out))
        scan = scan_from(Path(args.scan)) if args.scan else None
        print(spike_estimate(args.model, prices))
        if not args.yes:
            print("Nothing was called. Run it again with --yes to go ahead.")
            return 0
        run_spike(
            provider_for(provider), api_key, args.model, Path(args.out), prices=prices, scan=scan
        )
    except (ValueError, InvalidOperation, SpikeError) as problem:
        print(f"Cannot run the spike: {problem}", file=sys.stderr)
        return 2
    return 0


def _diagram_spike_score(args: argparse.Namespace) -> int:
    try:
        lines = score_spike(Path(args.out))
    except SpikeError as problem:
        print(problem, file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


def _ingest_measure(args: argparse.Namespace) -> int:
    """Score a model's reading of the pages in golden sets against the key (M6 6j, K-14; M9 9j).
    Run it before and after a change to the prompt or the model; it calls the real provider with
    the coaching's stored key and prints what it found, never the key. The report is given **per
    kind** of paper (printed, scanned, photo, handwritten), with the calls, tokens and cost per
    page of reading, so no number claims more than it measured."""
    from decimal import Decimal, InvalidOperation

    from sqlalchemy import select

    from qbank.core.config import get_settings
    from qbank.modules.ingestion.golden import Prices

    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    try:
        organization_id = UUID(args.organization)
        provider = Provider(args.provider.upper())
        keyring = build_keyring(
            os.environ.get("AI_KEYS_MASTER_KEY"),
            os.environ.get("AI_KEYS_MASTER_KEY_ID", "k1"),
            os.environ.get("AI_KEYS_PREVIOUS"),
        )
        prices = None
        if (args.price_in is None) != (args.price_out is None):
            raise ValueError("give both --price-in and --price-out, or neither")
        if args.price_in is not None:
            prices = Prices(Decimal(args.price_in), Decimal(args.price_out))
    except (ValueError, InvalidOperation) as problem:
        print(f"Cannot use those values: {problem}", file=sys.stderr)
        return 2
    if not args.set and not args.all:
        print("Name a set with --set (repeat it for several), or use --all.", file=sys.stderr)
        return 2
    database = Database(owner_url)
    reports: dict[str, list[tuple[str, Report]]] = {}
    try:
        with database.transaction(TenantContext(organization_id=organization_id)) as session:
            sets = list(session.scalars(select(GoldenSet).order_by(GoldenSet.kind, GoldenSet.name)))
            if not args.all:
                missing = set(args.set) - {row.name for row in sets}
                if missing:
                    print(
                        f"This coaching has no golden set called {sorted(missing)[0]!r}.",
                        file=sys.stderr,
                    )
                    return 1
                sets = [row for row in sets if row.name in args.set]
            try:
                key = open_key(session, keyring, organization_id, provider)
            except KeyUnreadable:
                print(
                    "The stored key could not be opened with the master keys given.",
                    file=sys.stderr,
                )
                return 1
            if key is None:
                print(f"This coaching has no {provider.value} key stored.", file=sys.stderr)
                return 1
            reader = live_reader(
                session, get_settings().storage(), provider_for(provider), key, args.model
            )
            for row in sets:
                cases = list(session.scalars(select(GoldenCase).where(GoldenCase.set_id == row.id)))
                if cases:
                    reports.setdefault(row.kind, []).append(
                        (row.name, measure(cases, reader, prices=prices))
                    )
    finally:
        database.dispose()
    if not reports:
        print("Those sets have no questions yet.", file=sys.stderr)
        return 1
    print(f"Model {args.model} ({provider.value}):")
    for kind, named in reports.items():
        print(f"\nKind {kind}:")
        for name, report in named:
            print(f"  Set {name!r}:")
            for line in report.lines():
                print(f"    {line}")
    print("\nFor the sign-off page:\n")
    print(sign_off_table(args.model, reports))
    return 0


def _rehearse_migrations(args: argparse.Namespace) -> int:
    """Run this code's new migrations on a copy of the live database (K-19, ADR-0026). The live
    database is only read; nobody else may be connected to it while it is copied."""
    owner_url = os.environ.get("MIGRATION_DATABASE_URL")
    if not owner_url:
        print("Set MIGRATION_DATABASE_URL (table-owner connection).", file=sys.stderr)
        return 2
    waiting = plan(owner_url)
    if not waiting.waiting:
        print(
            f"No new migrations (database at {waiting.live_revision or 'no schema yet'}):"
            " nothing to rehearse."
        )
        return NOTHING_TO_REHEARSE if args.check else 0
    print(
        f"New migrations: the database is at {waiting.live_revision},"
        f" this code at {', '.join(sorted(waiting.heads))}."
    )
    if args.check:
        return 0
    try:
        report = rehearse(owner_url)
    except RehearsalError as error:
        print(f"RESULT: FAIL. {error}", file=sys.stderr)
        return 1
    print(f"Copied the database into {report.copy} in {report.copy_seconds:.1f} s.")
    print(
        f"Migrated the copy from {report.from_revision} to {report.to_revision}"
        f" in {report.migrate_seconds:.1f} s ({report.tables} tables); expect about as long"
        " on the live database."
    )
    print("The copy is deleted.")
    if report.ok:
        print("RESULT: PASS. Every tenant table still has its row-level security.")
        return 0
    for finding in report.problems:
        print(f"  - {finding}", file=sys.stderr)
    print("RESULT: FAIL. The live database was not changed.", file=sys.stderr)
    return 3


def _load_dataset(args: argparse.Namespace) -> int:
    import json
    import sqlite3
    from contextlib import redirect_stdout

    from sqlalchemy.exc import SQLAlchemyError

    from qbank.core.config import Settings
    from qbank.core.storage import StorageError
    from qbank.modules.master_dataset.public import MasterRequired, dry_run, load_dataset

    full = args.pictures is not None
    if (full and args.batch is None) or (args.only_chapter is not None and not full):
        print("DATASET_OPTIONS_INVALID", file=sys.stderr)
        return 2
    if args.batch is None and not args.dry_run:
        print("Writing requires --batch.", file=sys.stderr)
        return 2
    if args.batch is not None and not -(2**31) <= args.batch < 2**31:
        print("Invalid --batch.", file=sys.stderr)
        return 2
    if args.limit is not None and not 0 <= args.limit <= sys.maxsize:
        print("Invalid --limit.", file=sys.stderr)
        return 2
    try:
        if args.batch is None:
            report = dry_run(args.source, args.limit)
        else:
            # Question services rely on RLS, including when reading coaching settings.
            settings = Settings() if full else None
            url = settings.database_url if settings else os.environ.get("MIGRATION_DATABASE_URL")
            if not url:
                print("DATASET_DATABASE_REQUIRED", file=sys.stderr)
                return 2
            database = Database(url)
            try:
                # The default structlog printer writes audit IDs to stdout before app setup.
                with open(os.devnull, "w") as sink, redirect_stdout(sink):
                    report = load_dataset(
                        database,
                        args.source,
                        args.batch,
                        pictures=args.pictures,
                        tags=args.tags,
                        storage=settings.storage() if settings and not args.dry_run else None,
                        only_chapter=args.only_chapter,
                        text_only=args.text_only,
                        limit=args.limit,
                        preview=args.dry_run,
                        progress=lambda line: print(line, file=sys.stderr, flush=True),
                    )
            finally:
                database.dispose()
    except MasterRequired:
        print("Master or active Owner missing. Run qbank ensure-master.", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("DATASET_DATABASE_FAILED", file=sys.stderr)
        return 1
    except sqlite3.Error, OSError, ValueError, IndexError:
        print("DATASET_READ_FAILED", file=sys.stderr)
        return 1
    except StorageError:
        print("DATASET_STORAGE_FAILED", file=sys.stderr)
        return 1
    except Exception:
        # A library traceback may include source text or bound parameters.
        print("DATASET_LOAD_FAILED", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report))
    else:
        for name, value in report.items():
            print(name, json.dumps(value))
    return 0


def _publish_loaded(args: argparse.Namespace) -> int:
    import json

    from sqlalchemy.exc import SQLAlchemyError

    from qbank.core.config import Settings
    from qbank.modules.master_dataset.public import MasterRequired, publish_loaded

    if args.limit is not None and not 0 <= args.limit <= sys.maxsize:
        print("Invalid --limit.", file=sys.stderr)
        return 2
    database = Database(Settings().database_url)
    try:
        result = publish_loaded(
            database,
            limit=args.limit,
            progress=lambda line: print(line, file=sys.stderr, flush=True),
        )
    except MasterRequired:
        print("Master or active Owner missing. Run qbank ensure-master.", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("DATASET_DATABASE_FAILED", file=sys.stderr)
        return 1
    finally:
        database.dispose()
    print(json.dumps(dict(result)))
    return 0


def _correct_loaded(args: argparse.Namespace) -> int:
    """Convert loaded questions again from the dataset (L-07); safe to run again."""
    import json
    import sqlite3

    from sqlalchemy.exc import SQLAlchemyError

    from qbank.core.config import Settings
    from qbank.modules.master_dataset.public import MasterRequired, correct_loaded

    database = Database(Settings().database_url)
    try:
        codes = None
        if args.codes is not None:  # one code a line, or a CSV whose first column is the code
            lines = args.codes.read_text(encoding="utf-8-sig").splitlines()
            values = [line.split(",")[0].strip() for line in lines]
            codes = {value for value in values if value and value.lower() != "code"}
        result = correct_loaded(
            database,
            args.source,
            codes=codes,
            preview=args.dry_run,
            progress=lambda line: print(line, file=sys.stderr, flush=True),
        )
    except MasterRequired:
        print("Master or active Owner missing. Run qbank ensure-master.", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("DATASET_DATABASE_FAILED", file=sys.stderr)
        return 1
    except sqlite3.Error, OSError, UnicodeError:
        print("DATASET_READ_FAILED", file=sys.stderr)
        return 1
    finally:
        database.dispose()
    print(json.dumps(dict(result)))
    return 0


def _dataset_source_names(args: argparse.Namespace) -> int:
    """M15 15a2: a one-time update, safe to run again (it never changes a note already there)."""
    import json
    import sqlite3

    from sqlalchemy.exc import SQLAlchemyError

    from qbank.core.config import Settings
    from qbank.modules.master_dataset.public import MasterRequired, backfill_source_names

    database = Database(Settings().database_url)
    try:
        result = backfill_source_names(
            database,
            args.source,
            preview=args.dry_run,
            progress=lambda line: print(line, file=sys.stderr, flush=True),
        )
    except MasterRequired:
        print("Master or active Owner missing. Run qbank ensure-master.", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("DATASET_DATABASE_FAILED", file=sys.stderr)
        return 1
    except sqlite3.Error, OSError:
        print("DATASET_READ_FAILED", file=sys.stderr)
        return 1
    finally:
        database.dispose()
    print(json.dumps(dict(result)))
    return 0


def _export_packet(args: argparse.Namespace) -> int:
    """M14 14m: write a work packet of the Master's questions for the chat to correct."""
    import json

    from sqlalchemy.exc import SQLAlchemyError

    from qbank.core.config import Settings
    from qbank.core.errors import AppError
    from qbank.modules.master_dataset.public import MasterRequired, export_packet

    database = Database(Settings().database_url)
    try:
        packet = export_packet(
            database,
            flags=args.flag,
            no_flags=args.no_flag,
            has=args.has_extra,
            chapter_ids=args.chapter,
            after=args.after,
            limit=args.limit,
        )
    except MasterRequired:
        print("Master or active Owner missing. Run qbank ensure-master.", file=sys.stderr)
        return 1
    except AppError as exc:  # an unknown flag or label name
        print(exc.code, file=sys.stderr)
        return 2
    except SQLAlchemyError:
        print("DATASET_DATABASE_FAILED", file=sys.stderr)
        return 1
    finally:
        database.dispose()
    text = json.dumps(packet, ensure_ascii=False, indent=1)
    if args.out is None:
        print(text)
    else:
        args.out.write_text(text + "\n", encoding="utf-8")
        print(f"{len(packet['questions'])} questions written", file=sys.stderr)
    return 0


def _apply_corrections(args: argparse.Namespace) -> int:
    """M14 14m: put a corrections file from the chat back, through the normal steps."""
    import json

    from pydantic import ValidationError
    from sqlalchemy.exc import SQLAlchemyError

    from qbank.core.config import Settings
    from qbank.modules.master_dataset.public import (
        CorrectionsFile,
        MasterRequired,
        apply_corrections,
    )

    try:
        corrections = CorrectionsFile.model_validate_json(args.file.read_bytes())
    except OSError:
        print("CORRECTIONS_READ_FAILED", file=sys.stderr)
        return 1
    except ValidationError as exc:  # where and why, never the text of the file
        for error in exc.errors()[:20]:
            where = ".".join(str(part) for part in error["loc"])
            print(f"CORRECTIONS_INVALID {where}: {error['msg']}", file=sys.stderr)
        return 2
    database = Database(Settings().database_url)
    try:
        result = apply_corrections(
            database,
            corrections,
            preview=args.dry_run,
            progress=lambda line: print(line, file=sys.stderr, flush=True),
        )
    except MasterRequired:
        print("Master or active Owner missing. Run qbank ensure-master.", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("DATASET_DATABASE_FAILED", file=sys.stderr)
        return 1
    finally:
        database.dispose()
    print(json.dumps(dict(result)))
    return 0


def _load_pyq(args: argparse.Namespace) -> int:
    """M16 16b: load one past-year paper bundle into the Master as drafts; never publishes."""
    import json
    from contextlib import redirect_stdout

    from pydantic import ValidationError
    from sqlalchemy.exc import SQLAlchemyError

    from qbank.core.config import Settings
    from qbank.core.storage import StorageError
    from qbank.modules.master_dataset.public import MasterRequired, load_pyq

    settings = Settings()
    database = Database(settings.database_url)
    try:
        with open(os.devnull, "w") as sink, redirect_stdout(sink):
            report = load_pyq(
                database,
                args.bundle,
                storage=None if args.dry_run else settings.storage(),
                preview=args.dry_run,
                progress=lambda line: print(line, file=sys.stderr, flush=True),
            )
    except MasterRequired:
        print("Master or active Owner missing. Run qbank ensure-master.", file=sys.stderr)
        return 1
    except OSError:
        print("PYQ_BUNDLE_READ_FAILED", file=sys.stderr)
        return 1
    except ValidationError as exc:  # where and why, never the text of the paper
        for error in exc.errors()[:20]:
            where = ".".join(str(part) for part in error["loc"])
            print(f"PYQ_BUNDLE_INVALID {where}: {error['msg']}", file=sys.stderr)
        return 2
    except SQLAlchemyError:
        print("DATASET_DATABASE_FAILED", file=sys.stderr)
        return 1
    except StorageError:
        print("DATASET_STORAGE_FAILED", file=sys.stderr)
        return 1
    finally:
        database.dispose()
    print(json.dumps(report))
    return 0


def _export_openapi(args: argparse.Namespace) -> int:
    # Builds the whole app, so it is imported only when this command runs.
    from qbank.contract import OPENAPI_FILE, render_openapi

    target = Path(args.output) if args.output else OPENAPI_FILE
    document = render_openapi()
    if args.check:
        if not target.is_file() or target.read_text(encoding="utf-8") != document:
            print(f"{target} is out of date: run `make openapi` and commit it.", file=sys.stderr)
            return 1
        print(f"{target} matches the code.")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
    print(f"Wrote {target}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="qbank", description="Question bank admin commands")
    commands = parser.add_subparsers(dest="command")
    dataset = commands.add_parser("load-dataset", help="Preview or load the Master dataset")
    dataset.add_argument("--source", type=Path, required=True)
    dataset.add_argument("--batch", type=int, help="Batch number for a load or preview")
    dataset.add_argument("--pictures", type=Path, help="Include questions using these archives")
    published = commands.add_parser(
        "publish-loaded", help="Publish the loaded Master drafts that are ready (no errors or gaps)"
    )
    published.add_argument("--limit", type=int)
    published.set_defaults(handler=_publish_loaded)
    dataset.add_argument("--tags", type=Path, help="AI tags file (one JSON object per line)")
    dataset.add_argument(
        "--text-only", action="store_true", help="Leave out questions that are only a picture"
    )
    dataset.add_argument("--only-chapter", help="Dataset chapter ID for a question rehearsal")
    dataset.add_argument("--dry-run", action="store_true")
    dataset.add_argument("--limit", type=int)
    dataset.add_argument("--json", action="store_true")
    dataset.set_defaults(handler=_load_dataset)
    correct = commands.add_parser(
        "correct-loaded",
        help="Convert loaded questions again and publish the corrected ones; edited ones are kept",
    )
    correct.add_argument("--source", type=Path, required=True, help="The dataset file")
    correct.add_argument("--codes", type=Path, help="Only these questions (one code per line)")
    correct.add_argument("--dry-run", action="store_true", help="Count only; write nothing")
    correct.set_defaults(handler=_correct_loaded)
    names = commands.add_parser(
        "dataset-source-names",
        help="Give questions loaded before 2026-12-26 their dataset source name (one-time)",
    )
    names.add_argument("--source", type=Path, required=True, help="The dataset file")
    names.add_argument("--dry-run", action="store_true", help="Count only; write nothing")
    names.set_defaults(handler=_dataset_source_names)
    packet = commands.add_parser(
        "export-packet",
        help="Write up to 50 of the Master's questions as a work packet for the chat (M14 14m)",
    )
    packet.add_argument("--flag", action="append", help="Has this flag (repeat for all of them)")
    packet.add_argument("--no-flag", action="append", help="Has not this flag")
    packet.add_argument("--has-extra", action="append", help="Has this label or note")
    packet.add_argument("--chapter", action="append", type=UUID, help="In this chapter (an id)")
    packet.add_argument("--after", type=UUID, help="Start after this question (next_after)")
    packet.add_argument("--limit", type=int, default=50, help="At most this many (50 at most)")
    packet.add_argument("--out", type=Path, help="Write here instead of printing")
    packet.set_defaults(handler=_export_packet)
    apply_cmd = commands.add_parser(
        "apply-corrections",
        help="Apply a corrections file from the chat; never publishes (M14 14m)",
    )
    apply_cmd.add_argument("file", type=Path, help="The corrections file (qbank-corrections-1)")
    apply_cmd.add_argument("--dry-run", action="store_true", help="Count only; write nothing")
    apply_cmd.set_defaults(handler=_apply_corrections)

    pyq = commands.add_parser(
        "load-pyq",
        help="Load one past-year paper bundle into the Master as drafts (M16 16b)",
    )
    pyq.add_argument("--bundle", type=Path, required=True, help="Folder with paper.json")
    pyq.add_argument("--dry-run", action="store_true", help="Check and count only; write nothing")
    pyq.set_defaults(handler=_load_pyq)

    admin = commands.add_parser("create-platform-admin", help="Create a platform admin account")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", help="Display name (asked if omitted)")
    admin.add_argument(
        "--no-master",
        action="store_true",
        help="Do not also make the Master coaching (for test setups; run ensure-master later)",
    )
    admin.set_defaults(handler=_create_platform_admin)

    master = commands.add_parser(
        "ensure-master",
        help="Make the Master coaching and make a platform admin its Owner (safe to repeat)",
    )
    master.add_argument("--email", help="The platform admin's email (not needed if there is one)")
    master.set_defaults(handler=_ensure_master)

    reset_2fa = commands.add_parser(
        "reset-platform-2fa",
        help="Remove a platform admin's second factor (lost phone and recovery codes)",
    )
    reset_2fa.add_argument("--email", required=True, help="The platform admin's email address")
    reset_2fa.set_defaults(handler=_reset_platform_2fa)

    reindex = commands.add_parser(
        "reindex-bank", help="Rebuild the bank index (the question list) from the questions"
    )
    reindex.add_argument("--organization", help="Only this coaching (its id); default: all")
    reindex.set_defaults(handler=_reindex_bank)

    measure_pages_cmd = commands.add_parser(
        "measure-pages",
        help="Count the stored size of page pictures made before sizes were kept (M13 13a)",
    )
    measure_pages_cmd.set_defaults(handler=_measure_pages)

    rotate = commands.add_parser(
        "rotate-ai-keys",
        help="Seal every stored AI provider key again under the current master key",
    )
    rotate.set_defaults(handler=_rotate_ai_keys)

    smoke_check = commands.add_parser(
        "ai-smoke", help="Try one AI provider with a coaching's stored key (not run in CI)"
    )
    smoke_check.add_argument("--organization", required=True, help="The coaching's id")
    smoke_check.add_argument(
        "--provider", required=True, help="anthropic, openai, google or openrouter"
    )
    smoke_check.add_argument("--model", help="Also ask this model for a tiny answer")
    smoke_check.add_argument(
        "--batch",
        action="store_true",
        help="Try Economy instead: send one tiny batch (needs --model), find it, read its state",
    )
    smoke_check.add_argument(
        "--wait",
        type=int,
        default=0,
        metavar="SECONDS",
        help="With --batch: wait up to this long for the answer, else cancel the batch",
    )
    smoke_check.set_defaults(handler=_ai_smoke)

    measure_cmd = commands.add_parser(
        "ingest-measure",
        help="Score a model's reading of a golden set (calls the real provider; not run in CI)",
    )
    measure_cmd.add_argument("--organization", required=True, help="The coaching's id")
    measure_cmd.add_argument(
        "--set", action="append", help="A golden set's name (repeat for several)"
    )
    measure_cmd.add_argument("--all", action="store_true", help="Every golden set of the coaching")
    measure_cmd.add_argument("--price-in", help="USD per million input tokens (if not reported)")
    measure_cmd.add_argument("--price-out", help="USD per million output tokens (if not reported)")
    measure_cmd.add_argument(
        "--provider", required=True, help="anthropic, openai, google or openrouter"
    )
    measure_cmd.add_argument("--model", required=True, help="The provider's model id")
    measure_cmd.set_defaults(handler=_ingest_measure)

    spike_cmd = commands.add_parser(
        "diagram-spike", help="M12: ask a model to draw the test figures (calls the real provider)"
    )
    spike_cmd.add_argument(
        "--provider", required=True, help="anthropic, openai, google or openrouter"
    )
    spike_cmd.add_argument("--model", required=True, help="The provider's model id")
    spike_cmd.add_argument("--out", required=True, help="An empty folder for the results")
    spike_cmd.add_argument("--price-in", help="USD per million input tokens")
    spike_cmd.add_argument("--price-out", help="USD per million output tokens")
    spike_cmd.add_argument("--scan", help="A picture of a hand drawing to use for the last request")
    spike_cmd.add_argument("--yes", action="store_true", help="Go ahead: without it, only estimate")
    spike_cmd.set_defaults(handler=_diagram_spike)

    spike_score = commands.add_parser(
        "diagram-spike-score", help="M12: count the marks in a spike's scores.csv"
    )
    spike_score.add_argument("--out", required=True, help="The spike's results folder")
    spike_score.set_defaults(handler=_diagram_spike_score)

    rehearsal = commands.add_parser(
        "rehearse-migrations",
        help="Run this code's new migrations on a copy of the live database first (K-19)",
    )
    rehearsal.add_argument(
        "--check",
        action="store_true",
        help=f"Only say whether there are new migrations (exit 0: yes, {NOTHING_TO_REHEARSE}: no)",
    )
    rehearsal.set_defaults(handler=_rehearse_migrations)

    openapi = commands.add_parser("export-openapi", help="Write the API contract (OpenAPI JSON)")
    openapi.add_argument("--output", help="Default: api/openapi.json in the repository")
    openapi.add_argument("--check", action="store_true", help="Fail if the file is out of date")
    openapi.set_defaults(handler=_export_openapi)

    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    exit_code: int = args.handler(args)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())


def run() -> None:
    """Console-script entry point (``qbank``)."""
    sys.exit(main())
