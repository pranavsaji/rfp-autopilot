from __future__ import annotations
from typing import Any, Dict, List
from pathlib import Path
import shutil, subprocess, sys
from .base import Agent, AgentContext, AgentOutput


def _materialize_repo(gen: Dict[str, Any], base_dir: Path) -> Path:
    """Write generated files to base_dir and return it."""
    if base_dir.exists():
        shutil.rmtree(base_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    files = (gen.get("files") or []) if isinstance(gen, dict) else []
    for f in files:
        path = f.get("path")
        content = f.get("content", "")
        if not path or ".." in path or path.startswith("/"):
            continue
        p = base_dir / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return base_dir


class RuntimeExecutionAgent(Agent):
    name = "runtime_executor"

    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        gen = inputs.get("generated_files", {})
        artifact_root = inputs.get("artifact_root", ".")
        repo_dir = Path(artifact_root) / ctx.run_id / "runtime_exec"
        _materialize_repo(gen, repo_dir)

        errors: List[str] = []
        logs: Dict[str, str] = {}

        # Backend quick compile check
        py_dir = repo_dir / "python_service"
        if py_dir.exists():
            try:
                res = subprocess.run(
                    [sys.executable, "-m", "compileall", "."],
                    cwd=py_dir,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                logs["python_compile"] = (res.stdout + res.stderr)[-4000:]
                if res.returncode != 0:
                    errors.append("python_service compile failed")
            except Exception as e:
                errors.append(f"python_service compile error: {e}")

        # Frontend build (best effort)
        web_dir = repo_dir / "ts_web"
        pkg = web_dir / "package.json"
        if pkg.exists():
            try:
                res = subprocess.run(
                    ["npm", "run", "build", "--", "--mode", "production"],
                    cwd=web_dir,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                logs["frontend_build"] = (res.stdout + res.stderr)[-4000:]
                if res.returncode != 0:
                    errors.append("frontend build failed")
            except FileNotFoundError:
                errors.append("npm not available for frontend build")
            except subprocess.TimeoutExpired:
                errors.append("frontend build timed out")
            except Exception as e:
                errors.append(f"frontend build error: {e}")

        summary = "Runtime checks passed" if not errors else "Runtime checks failed"
        report = {"errors": errors, "logs": logs, "repo_dir": str(repo_dir)}
        return AgentOutput(summary=summary, artifacts={"runtime_report": report, "runtime_repo_dir": str(repo_dir)}, questions=[], risks=[])
