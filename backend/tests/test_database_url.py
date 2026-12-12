from sqlalchemy.engine import make_url

from app.core.database import normalize_async_database_url


def test_normalize_managed_postgres_url_for_asyncpg():
    normalized = make_url(normalize_async_database_url(
        "postgresql://applypilot:secret@db.example/app?sslmode=require&channel_binding=require"
    ))

    assert normalized.drivername == "postgresql+asyncpg"
    assert normalized.query == {"ssl": "require"}


def test_existing_asyncpg_url_is_preserved():
    normalized = make_url(normalize_async_database_url("postgresql+asyncpg://applypilot:secret@localhost/app"))

    assert normalized.drivername == "postgresql+asyncpg"
    assert normalized.host == "localhost"
