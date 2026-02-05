from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from ..llm.base import LLMClient, LLMMessage
from ..config import settings

class AgentOutput(BaseModel):
    summary: str
    artifacts: Dict[str, Any] = Field(default_factory=dict)   # logical -> (obj or text)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    questions: List[str] = Field(default_factory=list)
    risks: List[Dict[str, Any]] = Field(default_factory=list)
    decisions: List[Dict[str, Any]] = Field(default_factory=list)

@dataclass
class AgentContext:
    run_id: str
    llm: LLMClient
    provider: str
    model: str
    max_tokens: int
    temperature: float
    timeout_s: int
    debate_mode: bool = False

class Agent:
    name: str = "agent"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        raise NotImplementedError

def chat(llm: LLMClient, system: str, user: str, *, max_tokens: int, temperature: float, timeout_s: int) -> str:
    resp = llm.chat([LLMMessage(role="system", content=system), LLMMessage(role="user", content=user)],
                    max_tokens=max_tokens, temperature=temperature, timeout_s=timeout_s)
    return resp.text
