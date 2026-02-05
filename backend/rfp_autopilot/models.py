from __future__ import annotations
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class RunStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    FAILED = "failed"
    SUCCEEDED = "succeeded"

class RunEvent(BaseModel):
    ts: float
    stage: str
    message: str
    data: Dict[str, Any] = Field(default_factory=dict)

class RunRecord(BaseModel):
    run_id: str
    status: RunStatus
    created_at: float
    updated_at: float
    events: List[RunEvent] = Field(default_factory=list)
    artifacts: Dict[str, str] = Field(default_factory=dict)  # logical -> path
    download_path: Optional[str] = None
    error: Optional[str] = None

class RunRequest(BaseModel):
    llm_provider: str | None = None
    llm_model: str | None = None
    mode: str | None = None   # single|distributed
    debate_mode: bool = False
