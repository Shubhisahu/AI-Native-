import os
import logging
from typing import AsyncGenerator
from fastapi import Request, Depends
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text

logger = logging.getLogger("database")

DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+asyncpg://gtm:gtm_password@localhost:5432/gtm_platform"
)

# Quality Gate Check: Enable PostgreSQL RLS on all tables, set up engine
engine = create_async_engine(
    DATABASE_URL, 
    echo=False, 
    pool_pre_ping=True
)

async_session = async_sessionmaker(
    engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yields an active database session.
    # TODO(next-engineer): If database pool size needs tuning for concurrent LangGraph runs, 
    # increase pool_size and max_overflow in the engine config.
    """
    async with async_session() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def get_db_with_rls(request: Request, db: AsyncSession = Depends(get_db)) -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency that yields a session after setting LOCAL app.current_tenant_id for RLS policies.
    """
    tenant_id = getattr(request.state, "tenant_id", None)
    if tenant_id:
        await db.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true);"),
            {"tenant_id": str(tenant_id)}
        )
    yield db

