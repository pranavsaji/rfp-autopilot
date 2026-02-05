from __future__ import annotations
from typing import Any, Dict
from .base import Agent, AgentContext, AgentOutput, chat

SYSTEM = """You are a release manager.
Write a release manifest and short release notes based on artifacts.
Return markdown."""

USER_TMPL = """Create a release manifest including:
- run_id
- included components
- key decisions and known limitations
- how to run
Artifacts summary:
{summary}
"""

class ReleaseManagerAgent:
    name = "release_manager"
    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        summ = inputs.get("summary","")
        md = chat(ctx.llm, SYSTEM, USER_TMPL.format(summary=summ[:120000]),
                  max_tokens=min(ctx.max_tokens, 2500), temperature=0.1, timeout_s=ctx.timeout_s)
        return AgentOutput(summary="Release manifest created", artifacts={"release_manifest_md": md})
