from functools import cache
from pathlib import Path

from psycopg.conninfo import make_conninfo
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433
    postgres_user: str
    postgres_password: SecretStr
    postgres_db: str

    llm_provider: str = "google_genai"
    llm_model: str = "gemini-3.1-flash-lite"
    llm_api_key: SecretStr = SecretStr("")

    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_revision: str | None = None

    @property
    def database_url(self) -> str:
        return make_conninfo(
            host=self.postgres_host,
            port=self.postgres_port,
            user=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            dbname=self.postgres_db,
            connect_timeout=5,
        )


@cache
def get_settings() -> Settings:
    return Settings()
