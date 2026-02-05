from __future__ import annotations
import json, re
from typing import Any, Dict

# Some model outputs contain stray backslashes (e.g., \"path\foo\") that break json.loads.
# We defensively double-escape any backslash that is not starting a valid escape sequence.
_INVALID_ESCAPE = re.compile(r'\\(?![\"\\/bfnrtu])')

def _sanitize_json(s: str) -> str:
    return _INVALID_ESCAPE.sub(r'\\\\', s)

def extract_json_object(text: str) -> Any:
    # Try direct parse
    try:
        return json.loads(text)
    except Exception:
        pass
    # Try fenced ```json
    m = re.search(r"```json\s*(\{.*?\}|\[.*?\])\s*```", text, re.DOTALL | re.IGNORECASE)
    if m:
        body = m.group(1)
        try:
            return json.loads(body)
        except Exception:
            return json.loads(_sanitize_json(body))
    # Try first {...} or [...]
    m2 = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if m2:
        body = m2.group(1)
        try:
            return json.loads(body)
        except Exception:
            return json.loads(_sanitize_json(body))
    raise ValueError("Could not extract JSON from model output")
