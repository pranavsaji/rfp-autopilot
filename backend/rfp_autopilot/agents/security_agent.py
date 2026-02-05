from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are an application security engineer.
Review the generated code (paths + key files) and identify security gaps, then suggest patches/tests.
Return STRICT JSON only."""

USER_TMPL = """PRD NFR targets:
{nfr}

Key files (subset):
{keyfiles}

Return JSON:
- security_findings: array of {{id, severity, title, evidence, impact, fix}}
- recommended_controls: array of strings
"""

class SecurityAgent(Agent):
    name = "security"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        nfr = inputs.get("nfr_targets", {})
        gen = inputs.get("generated_files", {})
        files = gen.get("files") or []
        # include only key files (limit)
        key = [f for f in files if f.get("path","").endswith(("app.py","main.tsx","package.json","README.md"))][:20]
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(nfr=str(nfr)[:8000], keyfiles=str(key)[:120000]),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(summary="Security review complete", artifacts={"security_report": obj})
