from __future__ import annotations
from .base import LLMClient
from .openai_client import OpenAIClient
from .fallback import NoLLMClient
from ..config import settings

def build_llm(provider: str | None = None, model: str | None = None) -> LLMClient:
    prov = (provider or settings.LLM_PROVIDER).lower().strip()
    mdl = model or settings.LLM_MODEL
    if prov == "openai":
        if not settings.OPENAI_API_KEY:
            return NoLLMClient()
        return OpenAIClient(settings.OPENAI_API_KEY, mdl, max_retries=settings.LLM_MAX_RETRIES)
    return NoLLMClient()
