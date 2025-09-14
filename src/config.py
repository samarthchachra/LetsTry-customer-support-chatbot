from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/lets_try"
    sync_database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/lets_try"
    checkpoint_database_url: str = "postgresql://postgres:postgres@localhost:5432/lets_try"

    weaviate_host: str = "localhost"
    weaviate_port: int = 8080

    google_api_key: str = ""
    cohere_api_key: str = ""

    session_secret: str = "dev-secret-change-me"

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
