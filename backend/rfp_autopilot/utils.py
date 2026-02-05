from __future__ import annotations
from typing import List
from pathlib import Path

def extract_text_from_files(paths: List[str]) -> str:
    parts = []
    for p in paths:
        path = Path(p)
        if not path.exists():
            continue
        if path.suffix.lower() in [".txt", ".md"]:
            try:
                parts.append(path.read_text(encoding="utf-8", errors="ignore"))
            except Exception:
                continue
        else:
            # For PDFs/DOCX: integrate a real parser (e.g. pypdf, pdfplumber, python-docx) if desired.
            # Keeping dependencies minimal. The UI accepts .pdf but best results are with .txt for now.
            parts.append(f"[NON-TEXT FILE UPLOADED: {path.name}]")
    return "\n\n".join(parts)
