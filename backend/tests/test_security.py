import os
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://applypilot:applypilot@localhost:5432/applypilot")
os.environ.setdefault("SECRET_KEY", "test-secret-key-do-not-use-in-production")

from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token  # noqa: E402


def test_password_hashing():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_access_token():
    token = create_access_token(subject="user-1")
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user-1"
    assert payload["type"] == "access"


def test_refresh_token():
    token = create_refresh_token(subject="user-1")
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user-1"
    assert payload["type"] == "refresh"


def test_invalid_token():
    assert decode_token("not-a-real-token") is None
