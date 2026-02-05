from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PIPELINE_MODE: str = "single"
    ARTIFACT_ROOT: str = ".artifacts"
    AUDIT_PATH: str = ".audit/audit.jsonl"

    LLM_PROVIDER: str = "openai"   # openai | none
    LLM_MODEL: str = "gpt-4.1-mini"
    # Optional stage-specific / stronger models
    LLM_MODEL_HEAVY: str | None = None   # e.g., gpt-4.1
    LLM_MODEL_CODEGEN: str | None = None
    LLM_MODEL_ARCH: str | None = None
    LLM_MODEL_UI: str | None = None
    OPENAI_API_KEY: str = ""

    # Allow larger generations for complex systems
    LLM_MAX_TOKENS: int = 32000
    LLM_TEMPERATURE: float = 0.2
    # Give long-running completions time to finish
    LLM_TIMEOUT_S: int = 300
    LLM_MAX_RETRIES: int = 3

    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    PUBLIC_BASE_URL: str = "http://localhost:8000"

settings = Settings()
