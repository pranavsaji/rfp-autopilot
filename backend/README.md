# Backend (FastAPI + Agents)

## Run (single-process)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# set OPENAI_API_KEY to enable real agents
uvicorn rfp_autopilot.app:app --host 0.0.0.0 --port 8000
```

## Distributed
```bash
docker compose up -d redis
cp .env.example .env
# set PIPELINE_MODE=distributed and OPENAI_API_KEY
uvicorn rfp_autopilot.app:app --host 0.0.0.0 --port 8000
celery -A rfp_autopilot.worker.celery_app worker -l INFO
```

## Notes on PDFs/DOCX
For best results, upload `.txt` RFP text.
The system keeps dependencies minimal; integrate a PDF/DOCX parser in `utils.extract_text_from_files` if needed.
