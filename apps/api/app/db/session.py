from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@asynccontextmanager
async def rls_session_scope(
    *,
    account_id: UUID | None = None,
    coach_id: UUID | None = None,
) -> AsyncGenerator[AsyncSession, None]:
    """Open an async transaction with PostgreSQL SET LOCAL tenant/coach context for RLS."""
    async with AsyncSessionLocal() as session:
        async with session.begin():
            await session.execute(
                text("SELECT set_config('app.account_id', :aid, true)"),
                {"aid": str(account_id) if account_id else ""},
            )
            await session.execute(
                text("SELECT set_config('app.coach_id', :cid, true)"),
                {"cid": str(coach_id) if coach_id else ""},
            )
            yield session
