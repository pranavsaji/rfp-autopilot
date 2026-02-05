from __future__ import annotations
from typing import List, Dict, Any
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from .base import LLMClient, LLMMessage, LLMResponse

class OpenAIClient(LLMClient):
    name = "openai"

    def __init__(self, api_key: str, model: str, max_retries: int = 2):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for OpenAIClient")
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.HTTPError)),
        reraise=True,
    )
    def chat(self, messages: List[LLMMessage], *, max_tokens: int, temperature: float, timeout_s: int) -> LLMResponse:
        # Uses Responses API if available is provider-specific; we implement a safe Chat Completions compatible call.
        # You can swap this with your preferred OpenAI API path.
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        with httpx.Client(timeout=timeout_s) as client:
            r = client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            j = r.json()
        text = j["choices"][0]["message"]["content"]
        usage = j.get("usage")
        return LLMResponse(text=text, usage=usage)
