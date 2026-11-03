import pytest
from pydantic import ValidationError

from app.config import Settings


def test_parses_comma_separated_origins(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://localhost:5173, https://app.example.com")
    s = Settings(_env_file=None)
    assert s.ALLOWED_ORIGINS == ["http://localhost:5173", "https://app.example.com"]
    assert s.OPENAI_EMBEDDING_DIMENSIONS == 1536
    assert s.OPENAI_API_KEY.get_secret_value() == "sk-test"


def test_missing_required_var_raises(monkeypatch):
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(_env_file=None)
