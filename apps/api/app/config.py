from decimal import Decimal
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    database_url: str = "postgresql+asyncpg://lingua_app:lingua_app_dev_pw@localhost:5432/linguaos"
    database_migration_url: str = (
        "postgresql+asyncpg://lingua_admin:lingua_admin_dev_pw@localhost:5432/linguaos"
    )
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: str = "dev-only-secret-change-in-production-32-chars"
    jwt_access_ttl_min: int = 30
    jwt_refresh_ttl_days: int = 14
    step_up_ttl_min: int = 5
    webauthn_rp_id: str = "localhost"

    livekit_url: str = "ws://localhost:7880"
    livekit_api_key: str = "devkey"
    livekit_api_secret: str = "secret-dev-key-at-least-32-characters"

    object_store_endpoint: str = "http://localhost:9000"
    object_store_ephemeral_bucket: str = "ephemeral-audio"
    object_store_archival_bucket: str = "exam-audio"

    daily_cost_budget_usd: Decimal = Decimal("50.00")
    payment_provider: str = "payos"


@lru_cache
def get_settings() -> Settings:
    return Settings()
