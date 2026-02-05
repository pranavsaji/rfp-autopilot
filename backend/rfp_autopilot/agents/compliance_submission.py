from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are a procurement compliance specialist.
Given an RFP extraction and text, produce a complete proposal submission checklist.
Return STRICT JSON only."""

USER_TMPL = """RFP TEXT:
{rfp_text}

EXTRACTION JSON:
{extraction_json}

Return JSON as:
- submission_method: string
- submission_deadline: string (include timezone if known)
- required_documents: array of {{
    name, mandatory:boolean, format, where_mentioned, notes
  }}
- pricing_forms: array of {{name, format, where_mentioned}}
- signatures: array of {{requirement, where_mentioned}}
- compliance_matrix_required: boolean
- questions: array of strings
"""

class ComplianceSubmissionAgent(Agent):
    name = "compliance_submission"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        rfp_text = inputs.get("rfp_text","")
        extraction = inputs.get("rfp_extraction", {})
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(rfp_text=rfp_text[:120000], extraction_json=str(extraction)[:120000]),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(summary="Submission checklist created", artifacts={"submission_checklist": obj}, questions=list(obj.get("questions", [])))
