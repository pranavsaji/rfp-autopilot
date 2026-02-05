from __future__ import annotations
from typing import List, Dict, Any
from .base import LLMClient, LLMMessage, LLMResponse

class NoLLMClient(LLMClient):
    name = "none"
    def chat(self, messages: List[LLMMessage], *, max_tokens: int, temperature: float, timeout_s: int) -> LLMResponse:
        # deterministic fallback: echo a warning + last user content truncated
        user = ""
        for m in reversed(messages):
            if m.role == "user":
                user = m.content
                break
        text = "NON-LLM FALLBACK\n\n" + user[:2000]
        return LLMResponse(text=text, usage=None)
