from functools import lru_cache
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


def cors_origins_for(app_env: str, frontend_url: str) -> list[str]:
    origins = [frontend_url]
    if app_env.strip().casefold() != "production" and "http://localhost:3000" not in origins:
        origins.append("http://localhost:3000")
    return origins


class Settings(BaseSettings):
    # Application
    app_name: str = "ApplyPilot AI"
    app_env: str = "development"
    app_debug: bool = True
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"
    cors_origin_regex: str = ""

    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # Security
    secret_key: str = "change-me-to-a-long-random-secret"
    cron_secret: str = ""
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    bcrypt_rounds: int = 12

    # Database
    database_url: str = "postgresql+asyncpg://applypilot:applypilot@localhost:5432/applypilot"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # AI / LLM
    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 2000

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"

    # File Storage
    storage_backend: str = "local"
    local_storage_path: str = "./data/uploads"
    max_upload_size_mb: int = 10
    blob_proxy_secret: str = ""

    # Google OAuth
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/integrations/email/gmail/callback"

    # Microsoft OAuth
    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""
    microsoft_redirect_uri: str = "http://localhost:8000/api/v1/integrations/email/outlook/callback"
    email_token_encryption_key: str = ""

    # Email / SMTP
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@applypilot.ai"

    # Feature Flags
    enable_email_integration: bool = False
    enable_external_submission: bool = True
    enable_demo_mode: bool = False
    agent_cycle_interval_hours: int = 24

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.app_env.casefold() != "production":
            return self

        if len(self.secret_key) < 32 or "change-me" in self.secret_key.casefold():
            raise ValueError("Production requires a unique SECRET_KEY of at least 32 characters")
        if self.app_debug:
            raise ValueError("APP_DEBUG must be false in production")
        if not self.frontend_url.startswith("https://"):
            raise ValueError("Production FRONTEND_URL must use HTTPS")
        if self.storage_backend.strip().casefold() not in {"vercel_blob", "vercel-blob"}:
            raise ValueError("Production requires private Vercel Blob resume storage")
        if len(self.blob_proxy_secret) < 32:
            raise ValueError("Production requires a private Blob proxy secret")
        try:
            database_host = make_url(self.database_url).host
        except Exception as exc:
            raise ValueError("Production DATABASE_URL must be a valid managed database URL") from exc
        if not database_host or database_host.casefold() in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Production DATABASE_URL must point to a managed database")
        if len(self.cron_secret) < 32:
            raise ValueError("Production requires a CRON_SECRET of at least 32 characters")
        if self.enable_email_integration:
            providers = (
                ("Gmail", self.google_client_id, self.google_client_secret, self.google_redirect_uri),
                ("Microsoft", self.microsoft_client_id, self.microsoft_client_secret, self.microsoft_redirect_uri),
            )
            configured_providers = 0
            for provider, client_id, client_secret, redirect_uri in providers:
                if bool(client_id) != bool(client_secret):
                    raise ValueError(f"{provider} OAuth requires both a client ID and client secret")
                if client_id and client_secret:
                    if not redirect_uri.startswith("https://"):
                        raise ValueError(f"{provider} OAuth redirect URI must use HTTPS in production")
                    configured_providers += 1
            if not configured_providers:
                raise ValueError("Enable at least one complete Gmail or Microsoft OAuth integration")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
