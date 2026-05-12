from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = "postgresql+asyncpg://eatsync:password@localhost:5432/eatsync"
    redis_url: str = "redis://localhost:6379/0"

    # LLM
    google_api_key: str = ""
    openai_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash-latest"
    openai_model: str = "gpt-4o-mini"

    # WhatsApp
    whatsapp_phone_number_id: str = ""
    whatsapp_access_token: str = ""
    whatsapp_webhook_secret: str = ""
    whatsapp_business_account_id: str = ""

    # Memory
    mem0_api_key: str = ""
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""

    # Voice
    exotel_sid: str = ""
    exotel_token: str = ""
    exotel_from_number: str = ""

    # Auth
    secret_key: str = "changeme"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 43200

    # Firebase
    firebase_project_id: str = ""
    firebase_private_key: str = ""
    firebase_client_email: str = ""

    # Monitoring
    sentry_dsn: str = ""

    # App
    environment: str = "development"
    allowed_hosts: str = "localhost,127.0.0.1"
    vercel_url: str = ""

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.allowed_hosts.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
