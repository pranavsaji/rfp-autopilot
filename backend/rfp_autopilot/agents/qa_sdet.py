from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are a QA Director + SDET Lead.
Given PRD/RTM and the generated repo file list, produce a test plan and automated test scaffolding suggestions.
Return STRICT JSON only."""

USER_TMPL = """RTM:
{rtm}

Generated files (paths only):
{paths}

Return JSON:
- test_plan: string
- automated_tests: array of {{type, path, content}}
- findings: array of {{id, severity, req_id, title, repro, expected, actual, fix}}
"""

class QaSdetAgent(Agent):
    name = "qa_sdet"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        rtm = inputs.get("rtm_json", [])
        gen = inputs.get("generated_files", {})
        paths = [f.get("path") for f in (gen.get("files") or [])][:2000]
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(rtm=str(rtm)[:120000], paths=str(paths)[:80000]),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(summary="QA plan produced", artifacts={"test_report": obj, "qa_findings": obj.get("findings", [])})
