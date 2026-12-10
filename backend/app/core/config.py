from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    app_name: str = "ApplyPilot AI"
    app_env: str = "development"
    app_debug: bool = True
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"

    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # Security
    secret_key: str = "change-me-to-a-long-random-secret"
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

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
