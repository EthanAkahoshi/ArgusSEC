from pathlib import Path
from typing import Annotated

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # extra="ignore": unrelated keys in .env (e.g. DATABASE_PASSWORD) shouldn't block startup.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", 
        extra="ignore", 
        hide_input_in_errors=True
    )

    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    SUPABASE_SERVICE_ROLE_KEY: SecretStr
    # Direct/session connection; Alembic can't run through the transaction pooler.
    DATABASE_URL: SecretStr
    # The OpenAI SDK would read this from os.environ; pass settings.OPENAI_API_KEY explicitly instead.
    OPENAI_API_KEY: SecretStr
    OPENAI_CHAT_MODEL: str = "gpt-5.4-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_EMBEDDING_DIMENSIONS: int = 1536
    # NoDecode: accept a plain comma-separated string instead of JSON.
    ALLOWED_ORIGINS: Annotated[list[str], NoDecode]
    # SEC EDGAR refuses requests without a contact: "Name email@example.com" (sec.gov/os/accessing-edgar-data).
    # Unset turns off adding 10-Ks by ticker (the live site offers PDF uploads only).
    SEC_USER_AGENT: str | None = None
    # Where added filings' original pages go, for the source panel (Caddy serves it as /filings/).
    # Unset in local dev: the filing is still searchable, its page just isn't shown.
    FILINGS_DIR: Path | None = None
    # Where uploaded PDFs are kept, as <document id>.pdf. Private: only the API reads it, never Caddy.
    # Unset: uploads are turned off (the endpoint answers 503).
    UPLOADS_DIR: Path | None = None

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def sqlalchemy_database_url(self) -> str:
        # psycopg 3 driver (installed); SQLAlchemy's default for postgresql:// is psycopg2.
        return self.DATABASE_URL.get_secret_value().replace("postgresql://", "postgresql+psycopg://", 1)


settings = Settings()
