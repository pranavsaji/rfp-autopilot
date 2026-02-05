from __future__ import annotations

import os, uuid, shutil, threading
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, JSONResponse
from sse_starlette.sse import EventSourceResponse

from .config import settings
from .store import RunStore
from .models import RunStatus
from .orchestrator import run_agents_pipeline
from .worker import run_pipeline_task
from .utils import extract_text_from_files
from .artifacts import ArtifactStore

app = FastAPI(title="RFP Autopilot Agents API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = RunStore(settings.ARTIFACT_ROOT)

def _save_uploads(run_id: str, files: List[UploadFile]) -> List[str]:
    tmp_dir = os.path.join(settings.ARTIFACT_ROOT, run_id, "_uploads_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    saved = []
    for f in files:
        if not f.filename:
            continue
        dst = os.path.join(tmp_dir, f.filename)
        with open(dst, "wb") as out:
            out.write(f.file.read())
        saved.append(dst)
    return saved

@app.get("/health")
def health():
    return {
        "ok": True,
        "mode": settings.PIPELINE_MODE,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
    }

@app.post("/runs")
async def create_run(
    files: List[UploadFile] = File(...),
    llm_provider: Optional[str] = Form(default=None),
    llm_model: Optional[str] = Form(default=None),
    debate_mode: bool = Form(default=False),
    mode: Optional[str] = Form(default=None),
):
    run_id = str(uuid.uuid4())
    store.create(run_id)
    saved = _save_uploads(run_id, files)
    store.add_event(run_id, "queued", f"Run queued with {len(saved)} file(s)")

    # override mode per request (API process only; workers still use env mode)
    effective_mode = (mode or settings.PIPELINE_MODE).lower().strip()

    if effective_mode == "distributed":
        run_pipeline_task.delay(run_id, saved, llm_provider, llm_model, debate_mode)
    else:
        def _bg():
            try:
                rfp_text = extract_text_from_files(saved)
                run_agents_pipeline(run_id, rfp_text, saved, store, settings.ARTIFACT_ROOT,
                                   llm_provider=llm_provider, llm_model=llm_model, debate_mode=debate_mode)
            finally:
                tmp_dir = os.path.join(settings.ARTIFACT_ROOT, run_id, "_uploads_tmp")
                if os.path.exists(tmp_dir):
                    shutil.rmtree(tmp_dir, ignore_errors=True)
        threading.Thread(target=_bg, daemon=True).start()

    return {"run_id": run_id}

@app.get("/runs/{run_id}")
def get_run(run_id: str):
    rec = store.get(run_id)
    if not rec:
        raise HTTPException(404, "Run not found")
    return rec.model_dump()

@app.get("/runs/{run_id}/events")
def stream_events(run_id: str):
    rec = store.get(run_id)
    if not rec:
        raise HTTPException(404, "Run not found")

    async def event_gen():
        last_idx = 0
        while True:
            rec2 = store.get(run_id)
            if not rec2:
                break
            while last_idx < len(rec2.events):
                ev = rec2.events[last_idx]
                last_idx += 1
                yield {"event": "message", "data": ev.model_dump_json()}
            if rec2.status in [RunStatus.SUCCEEDED, RunStatus.FAILED]:
                yield {"event": "done", "data": rec2.status.value}
                break
            await __import__("asyncio").sleep(0.5)

    return EventSourceResponse(event_gen())

@app.get("/runs/{run_id}/artifacts")
def list_artifacts(run_id: str):
    rec = store.get(run_id)
    if not rec:
        raise HTTPException(404, "Run not found")
    a = ArtifactStore(settings.ARTIFACT_ROOT, run_id)
    return {"run_id": run_id, "artifacts": a.list_artifacts()}

@app.get("/runs/{run_id}/artifacts/{logical}")
def get_artifact_latest(run_id: str, logical: str):
    rec = store.get(run_id)
    if not rec:
        raise HTTPException(404, "Run not found")
    a = ArtifactStore(settings.ARTIFACT_ROOT, run_id)
    p = a.get_latest_path(logical)
    if not p or not os.path.exists(p):
        raise HTTPException(404, "Artifact not found")
    # return as text or json depending on extension
    if p.endswith(".json"):
        import json
        return JSONResponse(content=json.loads(open(p, "r", encoding="utf-8").read()))
    return PlainTextResponse(content=open(p, "r", encoding="utf-8", errors="ignore").read())

@app.get("/runs/{run_id}/download")
def download_release(run_id: str):
    rec = store.get(run_id)
    if not rec:
        raise HTTPException(404, "Run not found")
    if rec.status != RunStatus.SUCCEEDED or not rec.download_path or not os.path.exists(rec.download_path):
        raise HTTPException(400, "Release not ready")
    return FileResponse(rec.download_path, media_type="application/zip", filename=f"release-{run_id}.zip")
