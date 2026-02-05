from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are a performance and reliability engineer.
Create a performance test plan and resilience recommendations aligned to NFR targets.
Return STRICT JSON only."""

USER_TMPL = """NFR targets:
{nfr}

Architecture:
{arch}

Return JSON:
- perf_plan: string
- k6_scripts: array of {{path, content}}
- resilience_actions: array of strings
"""

class PerformanceAgent(Agent):
    name = "performance"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        nfr = inputs.get("nfr_targets", {})
        arch = inputs.get("architecture", {})
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(nfr=str(nfr)[:10000], arch=str(arch)[:120000]),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(summary="Performance plan complete", artifacts={"perf_report": obj})
