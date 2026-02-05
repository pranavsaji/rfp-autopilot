from __future__ import annotations
from typing import Any, Dict, List
from .base import Agent, AgentContext, AgentOutput, chat
from .json_utils import extract_json_object

SYSTEM = """You are a Staff Frontend Engineer and Product Designer.
Improve UX/UI polish of the generated frontend without breaking functionality.
Return STRICT JSON only."""

USER_TMPL = """RFP summary (optional):
{rfp}

PRD (optional):
{prd}

Generated files (paths + brief content snippets):
{files}

Goals:
- Make the UI visually strong, accessible, responsive, and performant.
- Keep codebase structure intact; avoid adding heavy dependencies.
- Prefer design tokens/variables, consistent spacing/typography, and semantic HTML.

Return JSON:
{{
  \"patches\": [{{\"path\": \"...\", \"content\": \"full file content\"}}],
  \"notes\": \"short rationale\",
  \"design_checks\": [\"brief bullet improvements applied\"]
}}
"""

class UiPolishAgent(Agent):
    name = "ui_polish"

    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        rfp = inputs.get("rfp_text", "")[:4000]
        prd = inputs.get("prd_md", "")[:6000]
        gen = inputs.get("generated_files", {})
        files: List[Dict[str, Any]] = gen.get("files") or []
        # include only path and initial preview to keep prompt size sane
        previews = []
        for f in files[:150]:
            path = f.get("path", "")
            content = f.get("content", "")
            previews.append({"path": path, "preview": content[:600]})
        out = chat(
            ctx.llm,
            SYSTEM,
            USER_TMPL.format(rfp=rfp, prd=prd, files=str(previews)),
            max_tokens=ctx.max_tokens,
            temperature=ctx.temperature,
            timeout_s=ctx.timeout_s,
        )
        obj = extract_json_object(out)
        return AgentOutput(
            summary="UI polish suggestions generated",
            artifacts={"patches": obj, "ui_notes": obj.get("notes", ""), "ui_design_checks": obj.get("design_checks", [])},
        )
