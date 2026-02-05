from __future__ import annotations
import os, json, time, shutil
from typing import Any, Dict, List
from pathlib import Path

class ArtifactStore:
    def __init__(self, root: str, run_id: str):
        self.root = Path(root) / run_id
        self.root.mkdir(parents=True, exist_ok=True)

    def _vpath(self, logical: str, ext: str) -> Path:
        # per-logical versioning: logical/v1.ext ...
        d = self.root / logical
        d.mkdir(parents=True, exist_ok=True)
        existing = sorted([p for p in d.glob("v*.{}".format(ext)) if p.is_file()])
        v = len(existing) + 1
        return d / f"v{v}.{ext}"

    def put_text(self, logical: str, text: str) -> str:
        p = self._vpath(logical, "txt")
        p.write_text(text, encoding="utf-8")
        return str(p)

    def put_md(self, logical: str, text: str) -> str:
        p = self._vpath(logical, "md")
        p.write_text(text, encoding="utf-8")
        return str(p)

    def put_json(self, logical: str, obj: Any) -> str:
        p = self._vpath(logical, "json")
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(p)

    def put_file(self, logical: str, src_path: str) -> str:
        dst_dir = self.root / "input"
        dst_dir.mkdir(parents=True, exist_ok=True)
        dst = dst_dir / os.path.basename(src_path)
        shutil.copy2(src_path, dst)
        return str(dst)

    def list_artifacts(self) -> Dict[str, List[str]]:
        out: Dict[str, List[str]] = {}
        if not self.root.exists():
            return out
        for logical_dir in self.root.iterdir():
            if logical_dir.is_dir() and logical_dir.name != "input":
                out[logical_dir.name] = sorted([str(p) for p in logical_dir.glob("*") if p.is_file()])
        # include input files
        inp = self.root / "input"
        if inp.exists():
            out["input"] = sorted([str(p) for p in inp.glob("*") if p.is_file()])
        return out

    def get_latest_path(self, logical: str) -> str | None:
        d = self.root / logical
        if not d.exists():
            return None
        files = sorted([p for p in d.glob("*") if p.is_file()])
        return str(files[-1]) if files else None
