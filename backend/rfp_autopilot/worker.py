from __future__ import annotations
from celery import Celery
from .config import settings
from .store import RunStore
from .orchestrator import run_agents_pipeline
from .utils import extract_text_from_files

celery_app = Celery(
    "rfp_autopilot",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

run_store = RunStore(settings.ARTIFACT_ROOT)

@celery_app.task(name="rfp_autopilot.run_pipeline")
def run_pipeline_task(run_id: str, uploaded_files: list[str], llm_provider: str | None, llm_model: str | None, debate_mode: bool):
    rfp_text = extract_text_from_files(uploaded_files)
    return run_agents_pipeline(run_id, rfp_text, uploaded_files, run_store, settings.ARTIFACT_ROOT,
                              llm_provider=llm_provider, llm_model=llm_model, debate_mode=debate_mode)
