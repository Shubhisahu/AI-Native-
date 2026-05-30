import asyncio
from logging.config import fileConfig
import os
import sys

from sqlalchemy import pool, text
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Add current directory to path so we can import backbone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
from backbone.db.models import Base
target_metadata = Base.metadata

def get_url():
    return os.getenv(
        "DATABASE_URL", 
        "postgresql+asyncpg://gtm:gtm_password@localhost:5432/gtm_platform"
    )

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()
        
        # Quality Gate Check: Enable PostgreSQL Row Level Security (RLS) on all tables as a second layer
        tables_with_tenant = [
            "icps", 
            "accounts", 
            "contacts", 
            "opportunities", 
            "signals", 
            "activities", 
            "agent_traces", 
            "integration_credentials"
        ]
        
        for table in tables_with_tenant:
            # Enable RLS
            connection.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;"))
            
            # Create policy to restrict rows by tenant_id using database session context
            # We set 'app.current_tenant_id' inside the session context at request start
            connection.execute(text(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};"))
            connection.execute(text(
                f"CREATE POLICY tenant_isolation_policy ON {table} "
                f"USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);"
            ))


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    ini_section = config.get_section(config.config_ini_section) or {}
    ini_section["sqlalchemy.url"] = get_url()
    
    connectable = async_engine_from_config(
        ini_section,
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
