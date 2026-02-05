from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are an expert RFP analyst for enterprise/government procurement.
Goal: exhaustively extract the technical scope the buyer is asking for so downstream PRD authoring can build an accurate product spec.
Focus ONLY on what the RFP states: product modules, user roles/flows, data model, UI expectations, functional + technical requirements, integrations, security, performance/SLOs, compliance, hosting/deployment, constraints. No hallucinations.
For every item, include a short evidence snippet from the RFP text. Return STRICT JSON only."""

USER_TMPL = """RFP TEXT (may be partial):
{rfp_text}

Return JSON with keys:
- summary: string (multi-sentence, detailed; cover business goal, primary users, deployment context, compliance needs, and success criteria)
- solution_focus: {{name:string, description:string, evidence:string}}
- product_spec: {{
    modules: array of {{name, purpose, evidence}},
    user_roles: array of {{role, responsibilities, evidence}},
    user_flows: array of {{name, steps, evidence}},
    ui_requirements: array of {{page_or_view, elements, behaviors, accessibility, evidence}},
    data_model: array of {{entity, fields, relationships, evidence}}
  }}
- requirements: array of {{id, text, type (functional|nonfunctional|integration|data|security|compliance|performance|ux), priority (must|should|nice), evidence}}
- interfaces: array of {{name, type (api|ui|report|integration), counterparties, protocols/formats, evidence}}
- data: array of {{entity, operations (create/read/update/delete), sources, destinations, retention, evidence}}
- integrations: array of {{system, direction, data_exchanged, frequency, auth, evidence}}
- security: array of {{control, scope, evidence}}
- performance: array of {{kpi, target, evidence}}
- compliance: array of {{regulation_or_standard, requirement, evidence}}
- timelines: array of {{milestone, date, evidence}}
- budget: {{is_stated:boolean, details:string, evidence:string}}
- constraints: array of {{constraint, evidence}}
- assumptions: array of strings
- risks: array of {{risk, impact, mitigation}}
- questions: array of strings
"""

class RfpAnalystAgent(Agent):
    name = "rfp_analyst"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        rfp_text = inputs.get("rfp_text","")
        out = chat(ctx.llm, SYSTEM, USER_TMPL.format(rfp_text=rfp_text[:160000]),
                   max_tokens=ctx.max_tokens, temperature=ctx.temperature, timeout_s=ctx.timeout_s)
        obj = extract_json_object(out)
        return AgentOutput(
            summary=str(obj.get("summary","RFP analyzed")),
            artifacts={
                "rfp_extraction": obj,
                "solution_focus": obj.get("solution_focus", {}),
                "product_spec": obj.get("product_spec", {}),
            },
            questions=list(obj.get("questions", [])),
            risks=list(obj.get("risks", [])),
        )
