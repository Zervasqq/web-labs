from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Lab 8 — Nginx Reverse Proxy & Security API"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg2://app_user:app_password@db:5432/lab8_db"
    jwt_secret_key: str = "change-me-in-production-super-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    slow_query_threshold_ms: float = 100.0
    cors_allowed_origins: str = "http://localhost:3000,https://localhost"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]


settings = Settings()
