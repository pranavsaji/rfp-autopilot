from __future__ import annotations
import json, os, time
from typing import Any, Dict
from .security import redact_payload
from .config import settings

class AuditLogger:
    def __init__(self, path: str | None = None):
        self.path = path or settings.AUDIT_PATH
        os.makedirs(os.path.dirname(self.path), exist_ok=True)

    def log(self, run_id: str, event: str, data: Dict[str, Any]):
        payload = {
            "ts": time.time(),
            "run_id": run_id,
            "event": event,
            "data": redact_payload(data),
        }
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
