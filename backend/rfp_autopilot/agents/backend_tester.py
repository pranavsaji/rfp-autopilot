from __future__ import annotations
from typing import Any, Dict, List
from pathlib import Path
import shutil, subprocess, sys
from .base import Agent, AgentContext, AgentOutput
from .runtime_executor import _materialize_repo


class BackendTesterAgent(Agent):
    name = "backend_tester"

    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        gen = inputs.get("generated_files", {})
        artifact_root = inputs.get("artifact_root", ".")
        # Prefer runtime repo if already materialized
        repo_dir = Path(inputs.get("runtime_repo_dir") or (Path(artifact_root) / ctx.run_id / "runtime_exec"))
        if not repo_dir.exists():
            repo_dir = Path(artifact_root) / ctx.run_id / "backend_tests"
            _materialize_repo(gen, repo_dir)

        results: List[Dict[str, Any]] = []
        errors: List[str] = []

        py_dir = repo_dir / "python_service"
        if py_dir.exists():
            try:
                res = subprocess.run(
                    [sys.executable, "-m", "pytest"],
                    cwd=py_dir,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                results.append(
                    {
                        "target": "python_service",
                        "returncode": res.returncode,
                        "stdout": res.stdout[-4000:],
                        "stderr": res.stderr[-4000:],
                    }
                )
                if res.returncode != 0:
                    errors.append("python_service tests failed")
            except FileNotFoundError:
                errors.append("pytest not installed for backend tests")
            except subprocess.TimeoutExpired:
                errors.append("python_service tests timed out")
            except Exception as e:
                errors.append(f"python_service tests error: {e}")
        else:
            results.append({"target": "python_service", "skipped": True, "reason": "directory missing"})

        summary = "Backend tests passed" if not errors else "Backend tests failed"
        report = {"results": results, "errors": errors, "repo_dir": str(repo_dir)}
        return AgentOutput(summary=summary, artifacts={"backend_test_report": report, "runtime_repo_dir": str(repo_dir)})
