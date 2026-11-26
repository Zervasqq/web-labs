from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Lab 4 — Layered Architecture API"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg2://app_user:app_password@db:5432/lab4_db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
