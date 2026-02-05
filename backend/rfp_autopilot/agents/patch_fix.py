from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are a Principal Engineer fixing code based on QA + security + performance findings.
Return STRICT JSON only:
- patches: array of {path, content} (full file replacements or new files)
- notes: string
"""

USER_TMPL = """Generated repo files (paths only):
{paths}

QA findings:
{qa}

Security report:
{sec}

Performance report:
{perf}

Runtime errors (if any):
{runtime_errors}

Backend test results (if any):
{backend_tests}

Return JSON:
- patches: array of {{path, content}}
- notes: string
"""

class PatchFixAgent(Agent):
    name = "patch_fix"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        gen = inputs.get("generated_files", {})
        paths = [f.get("path") for f in (gen.get("files") or [])][:2000]
        qa = inputs.get("qa_findings", [])
        sec = inputs.get("security_report", {})
        perf = inputs.get("perf_report", {})
        runtime_errors = inputs.get("runtime_report", {})
        backend_tests = inputs.get("backend_test_report", {})
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(
            paths=str(paths)[:80000],
            qa=str(qa)[:80000],
            sec=str(sec)[:80000],
            perf=str(perf)[:80000],
            runtime_errors=str(runtime_errors)[:80000],
            backend_tests=str(backend_tests)[:80000],
        ),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(summary="Patches generated", artifacts={"patches": obj})
