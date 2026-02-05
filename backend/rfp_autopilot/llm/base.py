from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

@dataclass
class LLMMessage:
    role: str  # system|user|assistant
    content: str

@dataclass
class LLMResponse:
    text: str
    usage: Dict[str, Any] | None = None

class LLMClient:
    name: str = "base"
    def chat(self, messages: List[LLMMessage], *, max_tokens: int, temperature: float, timeout_s: int) -> LLMResponse:
        raise NotImplementedError
