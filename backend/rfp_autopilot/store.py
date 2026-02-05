from __future__ import annotations
import os, json, time, threading
from typing import Dict, Optional
from .models import RunRecord, RunStatus, RunEvent

class RunStore:
    """In-memory store with JSON persistence. Replace with DB for production deployments."""
    def __init__(self, root: str):
        self.root = root
        os.makedirs(root, exist_ok=True)
        self.path = os.path.join(root, "runs.json")
        self._lock = threading.Lock()
        self._runs: Dict[str, RunRecord] = {}
        self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return
        try:
            data = json.loads(open(self.path, "r", encoding="utf-8").read() or "{}")
            for run_id, rec in data.items():
                self._runs[run_id] = RunRecord.model_validate(rec)
        except Exception:
            self._runs = {}

    def _save(self):
        tmp = {k: v.model_dump() for k, v in self._runs.items()}
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(tmp, f, ensure_ascii=False, indent=2)

    def create(self, run_id: str) -> RunRecord:
        now = time.time()
        rec = RunRecord(run_id=run_id, status=RunStatus.QUEUED, created_at=now, updated_at=now)
        with self._lock:
            self._runs[run_id] = rec
            self._save()
        return rec

    def get(self, run_id: str) -> Optional[RunRecord]:
        with self._lock:
            return self._runs.get(run_id)

    def update(self, rec: RunRecord) -> None:
        with self._lock:
            rec.updated_at = time.time()
            self._runs[rec.run_id] = rec
            self._save()

    def add_event(self, run_id: str, stage: str, message: str, data: Dict | None = None) -> None:
        with self._lock:
            rec = self._runs[run_id]
            rec.events.append(RunEvent(ts=time.time(), stage=stage, message=message, data=data or {}))
            rec.updated_at = time.time()
            self._runs[run_id] = rec
            self._save()

    def set_status(self, run_id: str, status: RunStatus, error: str | None = None) -> None:
        with self._lock:
            rec = self._runs[run_id]
            rec.status = status
            rec.error = error
            rec.updated_at = time.time()
            self._runs[run_id] = rec
            self._save()
