from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = Field(default="local", alias="APP_ENV")
    app_name: str = Field(default="event-discovery-api", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    api_prefix: str = Field(default="/v1", alias="API_PREFIX")

    database_url: str = Field(
        default="postgresql+asyncpg://user:password@localhost:5432/events_db",
        alias="DATABASE_URL",
    )

    jwt_secret_key: str = Field(default="change_me", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=30, alias="REFRESH_TOKEN_EXPIRE_DAYS")

    storage_provider: str = Field(default="local-signed-url-stub", alias="STORAGE_PROVIDER")
    storage_bucket: str = Field(default="event-posters", alias="STORAGE_BUCKET")
    storage_public_base_url: str = Field(default="http://localhost:8000/static", alias="STORAGE_PUBLIC_BASE_URL")
    storage_endpoint_url: str = Field(default="http://localhost:8000/uploads", alias="STORAGE_ENDPOINT_URL")

    default_radius_km: float = Field(default=10, alias="DEFAULT_RADIUS_KM")
    max_radius_km: float = Field(default=50, alias="MAX_RADIUS_KM")
    cors_origins: str = Field(default="http://localhost:3000,http://localhost:5173", alias="CORS_ORIGINS")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
