"""
Alembic's entrypoint. Two non-default things happen here versus a stock
Alembic setup:

1. We pull DATABASE_URL from our own app.core.config.Settings instead of
   alembic.ini, so there's exactly one place DB connection info lives.
2. We use an ASYNC engine/connection for migrations, since our app's
   SQLAlchemy setup (app/db/session.py) is fully async (asyncpg driver).
   Stock Alembic templates assume a sync engine, so this file looks a bit
   different from tutorials you'll find online — that's expected.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Import Base + every model so Base.metadata is fully populated before
# autogenerate compares it against the live database.
from app.core.config import get_settings
from app.db.database import Base
from app.models import *  # noqa: F401, F403  (imports register models on Base.metadata)

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# This is what autogenerate diffs the database against.
target_metadata = Base.metadata

# Inject our app's real DATABASE_URL (from .env) into Alembic's config,
# overriding the blank value in alembic.ini.
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url)


def run_migrations_offline() -> None:
    """Generates SQL scripts without a live DB connection (rarely used here,
    but kept for completeness — e.g. reviewing migration SQL before running it)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """The path actually used in dev/prod: connects async, runs migrations."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())