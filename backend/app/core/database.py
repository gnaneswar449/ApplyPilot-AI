from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool
import os

from app.core.config import settings


def normalize_async_database_url(value: str) -> str:
    url = make_url(value)
    if url.drivername in {"postgres", "postgresql"}:
        query = dict(url.query)
        sslmode = query.pop("sslmode", None)
        query.pop("channel_binding", None)
        if sslmode and sslmode != "disable":
            query.setdefault("ssl", sslmode)
        url = url.set(drivername="postgresql+asyncpg", query=query)
    return url.render_as_string(hide_password=False)


_database_url = normalize_async_database_url(settings.database_url)
_pool_options = {"poolclass": NullPool} if os.getenv("VERCEL") == "1" else {}


class Base(DeclarativeBase):
    pass


engine = create_async_engine(
    _database_url,
    echo=settings.app_debug,
    pool_pre_ping=True,
    **_pool_options,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
