import pytest
from pydantic import ValidationError

from app.core.config import Settings, cors_origins_for


def _production_settings(**overrides):
    values = {
        "app_env": "production",
        "app_debug": False,
        "frontend_url": "https://applypilot-web.vercel.app",
        "storage_backend": "vercel_blob",
        "blob_proxy_secret": "test-private-blob-proxy-secret-123456",
        "database_url": "postgresql://user:password@ep-example.neon.tech/app?sslmode=require",
        "secret_key": "test-production-secret-123456789012345678901234567890",
        "cron_secret": "test-cron-secret-12345678901234567890123456789012",
    }
    return Settings(**(values | overrides))


def test_production_allows_one_configured_mail_provider():
    settings = _production_settings(
        enable_email_integration=True,
        google_client_id="google-client-id",
        google_client_secret="google-client-secret",
        google_redirect_uri="https://applypilot-api.vercel.app/api/v1/integrations/email/gmail/callback",
    )

    assert settings.enable_email_integration


def test_production_rejects_partial_mail_provider_credentials():
    with pytest.raises(ValidationError, match="requires both a client ID and client secret"):
        _production_settings(enable_email_integration=True, google_client_id="google-client-id")


def test_production_rejects_local_database():
    with pytest.raises(ValidationError, match="managed database"):
        _production_settings(database_url="postgresql://user:password@localhost/app")


def test_production_requires_blob_resume_storage():
    with pytest.raises(ValidationError, match="private Vercel Blob"):
        _production_settings(storage_backend="local")


def test_production_requires_private_blob_proxy_secret():
    with pytest.raises(ValidationError, match="private Blob proxy secret"):
        _production_settings(blob_proxy_secret="too-short")


def test_cors_excludes_localhost_in_production():
    assert cors_origins_for("production", "https://applypilot-web.vercel.app") == [
        "https://applypilot-web.vercel.app"
    ]
    assert cors_origins_for("development", "http://localhost:3000") == [
        "http://localhost:3000",
    ]
