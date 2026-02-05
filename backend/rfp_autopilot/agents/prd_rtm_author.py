from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are a Principal Product Manager and Solution Architect.
Create a build-ready PRD (markdown) and RTM (JSON) aligned ONLY to the RFP extraction.
Focus strictly on the requested application/solution; do not add features not evidenced in the RFP.
Use the provided product_spec (modules, roles, flows, UI expectations, data model) as ground truth for scope.
Return JSON only."""

USER_TMPL = """RFP SUMMARY/EXTRACTION:
{extraction_json}
Primary Solution / App (ground truth from RFP): {solution_focus}
Product Spec (ground truth): {product_spec}

Produce JSON with keys:
- prd_markdown: string (markdown)
- rtm: array of objects with keys {{req_id, statement, acceptance_criteria, verification, priority, dependencies}}
- nfr_targets: object (availability, latency, rpo, rto, security, observability)
- open_questions: array of strings
"""

class PrdRtmAuthorAgent(Agent):
    name = "prd_rtm_author"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        extraction = inputs.get("rfp_extraction", {})
        solution_focus = inputs.get("solution_focus", {}) or extraction.get("solution_focus", {})
        product_spec = inputs.get("product_spec", {}) or extraction.get("product_spec", {})
        out = chat(
            ctx.llm,
            SYSTEM,
            USER_TMPL.format(
                extraction_json=str(extraction)[:160000],
                solution_focus=str(solution_focus)[:8000],
                product_spec=str(product_spec)[:20000],
            ),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(
            summary="PRD and RTM generated",
            artifacts={"prd_md": obj.get("prd_markdown",""), "rtm_json": obj.get("rtm", []), "nfr_targets": obj.get("nfr_targets", {})},
            questions=list(obj.get("open_questions", [])),
        )
