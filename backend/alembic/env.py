"""Alembic environment configuration for database migrations."""

# 1st party imports
import sys
from logging.config import fileConfig
from pathlib import Path

# 3rd party imports
from alembic import context
from sqlalchemy import create_engine

# Ensure the backend/ directory is on sys.path so app imports resolve
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# local imports
from app.core.config import get_settings
from app.models.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in offline mode (no live DB connection needed)."""
    url = get_settings().sync_database_url
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in online mode with a live DB connection."""
    connectable = create_engine(get_settings().sync_database_url)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
