"""Alembic environment. Migrations run as the table-owner role, never as the runtime app role."""

import os

from alembic import context
from sqlalchemy import create_engine

config = context.config


def database_url() -> str:
    # Tests pass the URL through the Alembic config; normal runs use the environment.
    url = config.get_main_option("sqlalchemy.url") or os.environ.get("MIGRATION_DATABASE_URL")
    if not url:
        raise RuntimeError("Set MIGRATION_DATABASE_URL (table-owner role) to run migrations.")
    return url


def run_migrations() -> None:
    engine = create_engine(database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, transaction_per_migration=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


def run_migrations_offline() -> None:
    """Print the SQL of a range of migrations instead of running it.

    ``alembic upgrade a:b --sql``: only for reading and for the migration safety linter (squawk,
    K-07). Nothing is ever applied this way, and a migration that must look at the live database
    (``op.get_bind()``) cannot be printed.
    """
    context.configure(
        url="postgresql://offline/none",
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        transaction_per_migration=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations()
