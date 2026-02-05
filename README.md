# RFP Autopilot Agents (Full multi-agent, LLM-powered)

This is a fully running, end-to-end **RFP → Analysis → Compliance → PRD/RTM → Architecture → CodeGen → Tests → Fix → Release ZIP**
system with a live UI.

## What’s new vs the earlier stub

- Real **LLM-powered agents** per pipeline stage (configurable provider/model)
- Agent orchestration with **debate + consensus** options (Coordinator)
- Tool layer (optional) and artifact store with versioning
- UI supports:
  - Upload RFP docs
  - Choose provider/model and run mode (single or distributed)
  - Watch step-by-step progress
  - Inspect generated artifacts (PRD/RTM/Reports) in the browser
  - Download final generated code ZIP

## Architecture

- **Backend (Python/FastAPI)**: orchestrator + agents + artifact store + SSE progress
- **Distributed mode**: Celery workers + Redis (so LLM calls don’t block API)
- **Frontend (Node/TS)**: React + Vite UI

---

## Quick start (single-process)

### Requirements

- Python 3.11+
- Node 18+

### 1) Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your LLM key (recommended):
# OPENAI_API_KEY=...
python -m uvicorn rfp_autopilot.app:app --host 0.0.0.0 --port 8000
```

### 2) Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open:

- http://localhost:5173

Upload an RFP PDF/TXT and start the pipeline.

---

## Distributed mode (queue + workers)

### 1) Start Redis

```bash
docker compose up -d redis
```

### 2) Backend API

```bash
cd backend
source .venv/bin/activate
cp .env.example .env
# Set:
# PIPELINE_MODE=distributed
# CELERY_BROKER_URL=redis://localhost:6379/0
# CELERY_RESULT_BACKEND=redis://localhost:6379/0
uvicorn rfp_autopilot.app:app --host 0.0.0.0 --port 8000
```

### 3) Worker

```bash
cd backend
source .venv/bin/activate
celery -A rfp_autopilot.worker.celery_app worker -l INFO
```

---

## Environment variables (backend)

See `backend/.env.example`.

- `LLM_PROVIDER`: `openai` (implemented) or `none` (fallback)
- `OPENAI_API_KEY`: required for OpenAI
- `LLM_MODEL`: e.g. `gpt-4.1-mini` (or your preferred available model)

If no key is set, agents fall back to deterministic heuristics and mark outputs as "NON-LLM FALLBACK".

---

## Security + safety

- Secrets are redacted from logs
- LLM outputs are schema-validated (JSON where required)
- Code generation writes only inside the run’s sandbox folder
- The system can run without network access by switching `LLM_PROVIDER=none`

---

## Output

For each run:

- `.artifacts/<run_id>/` contains all artifacts and intermediate outputs
- `.audit/audit.jsonl` has audit events
- `.../release/release.zip` is downloadable from the UI and API

---

## API

- `POST /runs` upload docs + config
- `GET /runs/{run_id}` status
- `GET /runs/{run_id}/events` SSE event stream
- `GET /runs/{run_id}/artifacts` list artifacts
- `GET /runs/{run_id}/artifacts/{name}` fetch artifact content
- `GET /runs/{run_id}/download` download release ZIP

License: MIT
