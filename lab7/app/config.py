from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Lab 7 — Transactions & Query Optimization API"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg2://app_user:app_password@db:5432/lab7_db"
    jwt_secret_key: str = "change-me-in-production-super-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    slow_query_threshold_ms: float = 100.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
