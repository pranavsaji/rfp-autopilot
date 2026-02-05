import re
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*([^\s\n\r]+)"),
    re.compile(r"(?i)Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*"),
]

def redact_secrets(text: str) -> str:
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub(lambda m: f"{m.group(1)}=***REDACTED***" if m.lastindex and m.lastindex >= 2 else "***REDACTED***", out)
    return out

def redact_payload(obj: Any) -> Any:
    if isinstance(obj, str):
        return redact_secrets(obj)
    if isinstance(obj, dict):
        return {k: redact_payload(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_payload(x) for x in obj]
    return obj
