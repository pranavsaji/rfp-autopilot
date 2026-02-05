from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are an enterprise architect.
Given PRD, RTM, and NFR targets, propose an enterprise-grade architecture and recommended stack.
Return STRICT JSON only."""

USER_TMPL = """PRD (markdown):
{prd}

RTM:
{rtm}

NFR targets:
{nfr}

Return JSON:
- architecture_overview: string
- services: array of objects with keys {{name, responsibility}}
- data_stores: array of objects with keys {{name, type, purpose}}
- integrations: array of objects with keys {{system, method, notes}}
- stack_recommended: object (frontend, backend, db, cache, auth, ci_cd, observability)
- stack_alternative: object
- adr_list: array of objects with keys {{id, decision, rationale, consequences}}
"""

class EnterpriseArchitectAgent(Agent):
    name = "enterprise_architect"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        prd = inputs.get("prd_md","")
        rtm = inputs.get("rtm_json", [])
        nfr = inputs.get("nfr_targets", {})
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(prd=prd[:120000], rtm=str(rtm)[:120000], nfr=str(nfr)[:8000]),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(summary="Architecture selected", artifacts={"architecture": obj, "adrs": obj.get("adr_list", [])})
