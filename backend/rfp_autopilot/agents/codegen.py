from __future__ import annotations
from typing import Any, Dict, List
from pathlib import Path
import json, re
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are a Staff Engineer generating a production-ready mixed codebase.
Rules:
- Return STRICT JSON only.
- Provide files as an array of objects: {path, content}.
- Keep files minimal but runnable (backend FastAPI + frontend React/Vite).
- Include README with run instructions and .env.example files.
- Build the solution that satisfies the PRD/RTM requirements; do NOT build an RFP submission portal or bid-management tool unless explicitly requested.
- Prefer enterprise-grade patterns: config via env, health checks, logging, auth hooks, error handling, testing scaffolds, lint/format scripts.
- Use lightweight, common dependencies; avoid vendor lock-in unless the PRD demands it.
"""

USER_TMPL = """PRD:
{prd}

RTM:
{rtm}

ARCHITECTURE:
{arch}

Generate a runnable repository with:
- python_service/ (FastAPI)
- ts_web/ (React+Vite)
- docker-compose.yml (optional)
- Ensure backend routes, models, and services map to RTM requirements; include at least smoke tests for critical endpoints.
- Keep UX aligned to PRD; no generic RFP uploader screens unless requested.
- Batch related outputs (group utilities/helpers) to stay within token limits; prefer concise files over verbosity.
Return JSON:
{{
  "repo_name": "delivery",
  "files": [{{"path":"...", "content":"..."}}, ...],
  "notes": "short"
}}
"""

class CodeGenAgent(Agent):
    name = "codegen"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        prd = inputs.get("prd_md","")
        rtm = inputs.get("rtm_json", [])
        arch = inputs.get("architecture", {})
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(prd=prd[:100000], rtm=str(rtm)[:120000], arch=str(arch)[:120000]),
                   max_tokens=ctx.max_tokens, temperature=max(0.1, ctx.temperature), timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(summary="Code generated", artifacts={"generated_files": obj})
