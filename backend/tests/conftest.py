import os

from pydantic_ai import models

# A test that forgets its fake model must fail, not reach OpenAI and spend money.
models.ALLOW_MODEL_REQUESTS = False

# app.config builds `settings` at import time; give it fake values so tests never need a real .env.
os.environ.update(
    {
        "SUPABASE_URL": "https://example.supabase.co",
        "SUPABASE_ANON_KEY": "anon",
        "SUPABASE_SERVICE_ROLE_KEY": "service",
        "DATABASE_URL": "postgresql://u:p@localhost:5432/db",
        "OPENAI_API_KEY": "sk-test",
        "ALLOWED_ORIGINS": "http://localhost:5173",
        "SEC_USER_AGENT": "Test test@example.com",
    }
)
