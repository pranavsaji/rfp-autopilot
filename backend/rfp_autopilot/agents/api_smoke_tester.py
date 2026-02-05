from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import os
import socket
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from .base import Agent, AgentContext, AgentOutput
from .runtime_executor import _materialize_repo


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _resolve_ref(ref: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    # Only supports internal refs like "#/components/schemas/X".
    if not ref.startswith("#/"):
        return {}
    cur: Any = spec
    for part in ref[2:].split("/"):
        if not isinstance(cur, dict):
            return {}
        cur = cur.get(part)
    return cur if isinstance(cur, dict) else {}


def _example_for_schema(schema: Dict[str, Any], spec: Dict[str, Any], depth: int = 0) -> Any:
    if depth > 4:
        return None
    if not isinstance(schema, dict):
        return None

    if "$ref" in schema:
        return _example_for_schema(_resolve_ref(schema["$ref"], spec), spec, depth + 1)

    t = schema.get("type")
    fmt = schema.get("format")

    if "enum" in schema and isinstance(schema["enum"], list) and schema["enum"]:
        return schema["enum"][0]

    if t == "string":
        if fmt in ("date-time", "datetime"):
            return "2025-01-01T00:00:00Z"
        if fmt == "date":
            return "2025-01-01"
        if fmt == "email":
            return "test@example.com"
        if fmt == "uuid":
            return "00000000-0000-0000-0000-000000000000"
        return "test"
    if t == "integer":
        return 1
    if t == "number":
        return 1.0
    if t == "boolean":
        return True
    if t == "array":
        items = schema.get("items", {})
        ex = _example_for_schema(items, spec, depth + 1)
        return [] if ex is None else [ex]
    if t == "object" or "properties" in schema:
        props = schema.get("properties", {}) if isinstance(schema.get("properties"), dict) else {}
        required = schema.get("required", []) if isinstance(schema.get("required"), list) else []
        out: Dict[str, Any] = {}
        for k in required:
            if k in props:
                out[k] = _example_for_schema(props[k], spec, depth + 1)
            else:
                out[k] = "test"
        return out

    # oneOf/anyOf: pick first
    for k in ("oneOf", "anyOf", "allOf"):
        if isinstance(schema.get(k), list) and schema[k]:
            return _example_for_schema(schema[k][0], spec, depth + 1)

    return None


def _auth_headers_from_openapi(spec: Dict[str, Any]) -> Dict[str, str]:
    comps = spec.get("components", {}) if isinstance(spec.get("components"), dict) else {}
    sec = comps.get("securitySchemes", {}) if isinstance(comps.get("securitySchemes"), dict) else {}
    # If any bearer/http scheme exists, use a dummy bearer token. Many generated apps accept this for demo auth.
    for v in sec.values():
        if not isinstance(v, dict):
            continue
        if v.get("type") == "http" and str(v.get("scheme", "")).lower() == "bearer":
            return {"Authorization": "Bearer user1"}
    return {}


@dataclass
class _CallResult:
    method: str
    path: str
    status_code: Optional[int]
    ok: bool
    note: str = ""


class ApiSmokeTesterAgent(Agent):
    name = "api_smoke_tester"

    def run(self, ctx: AgentContext, inputs: Dict[str, Any]) -> AgentOutput:
        gen = inputs.get("generated_files", {})
        artifact_root = inputs.get("artifact_root", ".")
        # Prefer runtime repo if already materialized
        repo_dir = Path(inputs.get("runtime_repo_dir") or (Path(artifact_root) / ctx.run_id / "runtime_exec"))
        if not repo_dir.exists():
            repo_dir = Path(artifact_root) / ctx.run_id / "api_smoke_tests"
            _materialize_repo(gen, repo_dir)

        py_dir = repo_dir / "python_service"
        if not py_dir.exists():
            report = {"errors": ["python_service directory missing"], "repo_dir": str(repo_dir)}
            return AgentOutput(summary="API smoke tests skipped", artifacts={"api_smoke_report": report})

        port = _pick_free_port()
        base_url = f"http://127.0.0.1:{port}"

        # Default FastAPI path used by our codegen templates; fall back to scanning is possible later.
        app_import = os.environ.get("RFP_AUTOPILOT_API_APP", "app.main:app")

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"

        proc: Optional[subprocess.Popen[str]] = None
        server_logs = ""
        results: List[_CallResult] = []
        errors: List[str] = []

        try:
            proc = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", app_import, "--host", "127.0.0.1", "--port", str(port)],
                cwd=str(py_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )

            # Wait for server readiness
            client = httpx.Client(timeout=10.0)
            ready = False
            for _ in range(60):
                if proc.poll() is not None:
                    break
                try:
                    r = client.get(f"{base_url}/health")
                    if r.status_code < 500:
                        ready = True
                        break
                except Exception:
                    pass
                time.sleep(0.25)

            if not ready:
                errors.append("server did not become ready on /health")

            # Always collect some logs
            if proc.stdout is not None:
                try:
                    server_logs = (proc.stdout.read() or "")[-6000:]
                except Exception:
                    server_logs = ""

            if ready:
                # Fetch OpenAPI and smoke endpoints
                openapi: Dict[str, Any] = {}
                try:
                    r = client.get(f"{base_url}/openapi.json")
                    if r.status_code == 200:
                        openapi = r.json()
                    results.append(_CallResult("GET", "/openapi.json", r.status_code, r.status_code < 500))
                except Exception as e:
                    results.append(_CallResult("GET", "/openapi.json", None, False, note=str(e)))

                # Health endpoint
                try:
                    r = client.get(f"{base_url}/health")
                    results.append(_CallResult("GET", "/health", r.status_code, r.status_code < 500))
                except Exception as e:
                    results.append(_CallResult("GET", "/health", None, False, note=str(e)))

                headers = _auth_headers_from_openapi(openapi) if openapi else {}

                paths = openapi.get("paths", {}) if isinstance(openapi.get("paths"), dict) else {}
                for path, methods in list(paths.items())[:120]:
                    if not isinstance(methods, dict):
                        continue
                    # Skip templated paths (require params)
                    if "{" in path and "}" in path:
                        continue
                    for method, op in methods.items():
                        m = str(method).upper()
                        if m not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                            continue
                        if path in ("/openapi.json", "/health"):
                            continue

                        url = f"{base_url}{path}"
                        body: Any = None
                        if m in ("POST", "PUT", "PATCH"):
                            body = {}
                            try:
                                req = op.get("requestBody", {}) if isinstance(op, dict) else {}
                                content = req.get("content", {}) if isinstance(req.get("content"), dict) else {}
                                app_json = content.get("application/json", {}) if isinstance(content.get("application/json"), dict) else {}
                                schema = app_json.get("schema", {}) if isinstance(app_json.get("schema"), dict) else {}
                                ex = _example_for_schema(schema, openapi) if schema else {}
                                if ex is not None:
                                    body = ex
                            except Exception:
                                body = {}

                        try:
                            resp = client.request(m, url, headers=headers, json=body)
                            ok = resp.status_code < 500
                            results.append(_CallResult(m, path, resp.status_code, ok))
                        except Exception as e:
                            results.append(_CallResult(m, path, None, False, note=str(e)))

                # Determine failure criteria: any 5xx or transport errors
                for r in results:
                    if r.status_code is None or (r.status_code >= 500):
                        errors.append(f"{r.method} {r.path} failed ({r.status_code}) {r.note}".strip())

        except FileNotFoundError as e:
            errors.append(f"runtime missing dependency: {e}")
        except Exception as e:
            errors.append(f"api smoke tests error: {e}")
        finally:
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=5)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass

        report = {
            "base_url": base_url,
            "app_import": app_import,
            "repo_dir": str(repo_dir),
            "results": [r.__dict__ for r in results],
            "errors": errors,
            "server_logs_tail": server_logs,
        }
        summary = "API smoke tests passed" if not errors else "API smoke tests failed"
        return AgentOutput(summary=summary, artifacts={"api_smoke_report": report})

