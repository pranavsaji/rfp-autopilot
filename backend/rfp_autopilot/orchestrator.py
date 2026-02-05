from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List
from .llm.factory import build_llm
from .config import settings
from .audit import AuditLogger
from .store import RunStore
from .models import RunStatus
from .artifacts import ArtifactStore

from .agents.base import AgentContext
from .agents.rfp_analyst import RfpAnalystAgent
from .agents.compliance_submission import ComplianceSubmissionAgent
from .agents.prd_rtm_author import PrdRtmAuthorAgent
from .agents.enterprise_architect import EnterpriseArchitectAgent
from .agents.codegen import CodeGenAgent
from .agents.qa_sdet import QaSdetAgent
from .agents.security_agent import SecurityAgent
from .agents.performance_agent import PerformanceAgent
from .agents.patch_fix import PatchFixAgent
from .agents.release_manager import ReleaseManagerAgent
from .agents.ui_polish import UiPolishAgent
from .agents.runtime_executor import RuntimeExecutionAgent
from .agents.backend_tester import BackendTesterAgent
from .agents.api_smoke_tester import ApiSmokeTesterAgent

STAGES = [
    ("rfp_analysis", RfpAnalystAgent()),
    ("compliance_submission", ComplianceSubmissionAgent()),
    ("prd_rtm_generation", PrdRtmAuthorAgent()),
    ("architecture_selection", EnterpriseArchitectAgent()),
    ("code_generation", CodeGenAgent()),
    ("ui_polish", UiPolishAgent()),
    ("automated_testing", QaSdetAgent()),
    ("security_review", SecurityAgent()),
    ("performance_review", PerformanceAgent()),
    ("runtime_execution", RuntimeExecutionAgent()),
    ("backend_tests", BackendTesterAgent()),
    ("api_smoke_tests", ApiSmokeTesterAgent()),
    ("auto_fix_patches", PatchFixAgent()),
    ("release_manifest", ReleaseManagerAgent()),
]

def _summarize_list(items, limit=5):
    out = []
    for it in items[:limit]:
        if isinstance(it, dict):
            # try common shapes: risk/impact/mitigation or generic text
            parts = []
            for k in ("risk", "impact", "mitigation", "text", "detail"):
                if it.get(k):
                    parts.append(str(it[k]))
            out.append(" | ".join(parts) if parts else str(it))
        else:
            out.append(str(it))
    return out

def _debate_merge(primary: Dict[str, Any], challenger: Dict[str, Any]) -> Dict[str, Any]:
    # conservative merge: keep primary keys, append questions/risks if present
    out = dict(primary)
    for k in ["questions", "risks", "decisions"]:
        if k in challenger:
            out.setdefault(k, [])
            if isinstance(out[k], list) and isinstance(challenger[k], list):
                out[k].extend(challenger[k])
    return out

def _stage_model(stage: str) -> str:
    heavy = settings.LLM_MODEL_HEAVY or settings.LLM_MODEL
    if stage == "code_generation":
        return settings.LLM_MODEL_CODEGEN or heavy
    if stage == "architecture_selection":
        return settings.LLM_MODEL_ARCH or heavy
    if stage == "ui_polish":
        return settings.LLM_MODEL_UI or heavy
    return settings.LLM_MODEL

def run_agents_pipeline(run_id: str, rfp_text: str, uploaded_files: List[str], store: RunStore, artifact_root: str,
                        *, llm_provider: str | None, llm_model: str | None, debate_mode: bool) -> Dict[str, Any]:
    audit = AuditLogger()
    artifacts = ArtifactStore(artifact_root, run_id)

    provider = (llm_provider or settings.LLM_PROVIDER).lower()
    base_model = llm_model or settings.LLM_MODEL

    store.set_status(run_id, RunStatus.RUNNING)
    audit.log(run_id, "run_start", {"provider": provider, "model": base_model, "debate_mode": debate_mode, "files": uploaded_files})

    # Persist input files
    store.add_event(run_id, "rfp_ingestion", "Storing uploaded files")
    for f in uploaded_files:
        artifacts.put_file("rfp_source", f)

    # Store merged plain text for downstream (if multiple docs, use concatenated content from uploads when possible)
    artifacts.put_text("rfp_text", rfp_text if rfp_text else "No text extracted from files; provide TXT for best results.")

    shared: Dict[str, Any] = {"rfp_text": rfp_text, "artifact_root": artifact_root}
    artifact_map: Dict[str, str] = {}
    summary_lines: List[str] = []

    try:
        # Orchestration loop
        for stage_name, agent in STAGES:
            # stage-specific LLM selection
            stage_model = _stage_model(stage_name) or base_model
            store.add_event(run_id, stage_name, f"Agent started: {getattr(agent,'name','agent')}",
                            {"provider": provider, "model": stage_model, "debate_mode": debate_mode})
            audit.log(run_id, "stage_start", {"stage": stage_name, "agent": getattr(agent,'name','agent')})

            llm = build_llm(provider, stage_model)
            ctx = AgentContext(
                run_id=run_id,
                llm=llm,
                provider=provider,
                model=stage_model,
                max_tokens=settings.LLM_MAX_TOKENS,
                temperature=settings.LLM_TEMPERATURE,
                timeout_s=settings.LLM_TIMEOUT_S,
                debate_mode=debate_mode,
            )

            # primary run
            out = agent.run(ctx, shared).model_dump()
            # optional debate: run a challenger with slightly different temperature to challenge assumptions
            if debate_mode and provider != "none":
                ctx2 = AgentContext(**{**ctx.__dict__, "temperature": min(0.6, ctx.temperature + 0.2)})
                challenger_out = agent.run(ctx2, shared).model_dump()
                out = _debate_merge(out, challenger_out)

            # Pull artifacts dict once for reuse
            arts = out.get("artifacts", {}) if isinstance(out.get("artifacts", {}), dict) else {}

            # Emit a compact event so users can verify step output without opening artifacts
            store.add_event(
                run_id,
                stage_name,
                "Agent output ready",
                {
                    "summary": out.get("summary", "")[:400],
                    "artifacts": sorted(list(arts.keys()))[:15],
                    "questions": _summarize_list(out.get("questions", [])),
                    "risks": _summarize_list(out.get("risks", [])),
                },
            )

            # Write artifacts
            if arts:
                for logical, payload in arts.items():
                    if payload is None:
                        continue
                    if isinstance(payload, (dict, list)):
                        artifact_map[logical] = artifacts.put_json(logical, payload)
                    else:
                        # markdown for obvious keys
                        if logical.endswith("_md") or logical in ("prd_md", "release_manifest_md"):
                            artifact_map[logical] = artifacts.put_md(logical, str(payload))
                        else:
                            artifact_map[logical] = artifacts.put_text(logical, str(payload))

            # Merge artifacts into shared, preserving/combining patches
            if "patches" in arts and isinstance(arts["patches"], dict):
                existing = shared.get("patches")
                merged = {}
                if isinstance(existing, dict):
                    merged.update(existing)
                    merged_list = list(existing.get("patches", []))
                else:
                    merged_list = []
                merged_list.extend(arts["patches"].get("patches", []))
                merged["patches"] = merged_list
                if arts["patches"].get("notes"):
                    merged_notes = "\n".join([n for n in [existing.get("notes") if isinstance(existing, dict) else None, arts["patches"].get("notes")] if n])
                    merged["notes"] = merged_notes
                shared["patches"] = merged
            shared.update({k: v for k, v in arts.items() if k != "patches"})
            shared.update({
                "questions": out.get("questions", []),
                "risks": out.get("risks", []),
                "decisions": out.get("decisions", []),
            })
            summary_lines.append(f"- {stage_name}: {out.get('summary','done')}")

            store.add_event(run_id, stage_name, "Agent completed", {"summary": out.get("summary","")})
            audit.log(run_id, "stage_end", {"stage": stage_name, "summary": out.get("summary","")})
    except Exception as e:
        # Fail fast but record context for UI debugging
        store.add_event(run_id, "error", f"Pipeline error: {e}")
        audit.log(run_id, "run_failed", {"error": str(e)})
        store.set_status(run_id, RunStatus.FAILED)
        return {"error": str(e)}

    # Post-processing: materialize generated repo + apply patches + add tests/perf scripts
    store.add_event(run_id, "materialize_repo", "Writing generated repository to disk")
    from pathlib import Path
    gen_dir = Path(artifact_root) / run_id / "generated_repo"
    if gen_dir.exists():
        import shutil
        shutil.rmtree(gen_dir)
    gen_dir.mkdir(parents=True, exist_ok=True)

    gen = shared.get("generated_files", {})
    files = (gen.get("files") or []) if isinstance(gen, dict) else []
    for f in files:
        path = f.get("path")
        content = f.get("content", "")
        if not path or ".." in path or path.startswith("/"):
            continue
        p = gen_dir / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    # Add automated tests suggested by QA agent
    test_report = shared.get("test_report", {})
    if isinstance(test_report, dict):
        for t in test_report.get("automated_tests", [])[:200]:
            path = t.get("path")
            content = t.get("content","")
            if path and ".." not in path and not path.startswith("/"):
                p = gen_dir / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")

    # Add k6 scripts if any
    perf = shared.get("perf_report", {})
    if isinstance(perf, dict):
        for s in perf.get("k6_scripts", [])[:50]:
            path = s.get("path")
            content = s.get("content","")
            if path and ".." not in path and not path.startswith("/"):
                p = gen_dir / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")

    # Apply patches
    patches = shared.get("patches", {})
    if isinstance(patches, dict):
        for pch in patches.get("patches", [])[:200]:
            path = pch.get("path")
            content = pch.get("content","")
            if path and ".." not in path and not path.startswith("/"):
                p = gen_dir / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")

    artifact_map["generated_repo_dir"] = str(gen_dir)

    # Create release zip
    store.add_event(run_id, "release_candidate", "Packaging release ZIP")
    import zipfile
    release_dir = Path(artifact_root) / run_id / "release"
    release_zip = release_dir / "release.zip"
    release_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(release_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for p in gen_dir.rglob("*"):
            if p.is_file():
                z.write(p, p.relative_to(gen_dir))
        # include manifest if present
        man = artifacts.get_latest_path("release_manifest_md")
        if man:
            z.write(man, Path("release_manifest.md"))

    artifact_map["release_zip"] = str(release_zip)

    # Persist run record
    rec = store.get(run_id)
    rec.artifacts = artifact_map
    rec.download_path = str(release_zip)
    store.update(rec)
    store.set_status(run_id, RunStatus.SUCCEEDED)

    store.add_event(run_id, "release_candidate", "Release ZIP ready")
    audit.log(run_id, "run_succeeded", {"download": str(release_zip)})
    # Save pipeline summary
    artifacts.put_md("pipeline_summary_md", "# Pipeline Summary\n\n" + "\n".join(summary_lines))
    return artifact_map
