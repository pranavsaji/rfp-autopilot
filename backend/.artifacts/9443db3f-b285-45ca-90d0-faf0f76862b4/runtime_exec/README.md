# Enterprise Procurement Management System

## Overview
This repository contains the backend and frontend code for the Enterprise Procurement Management System, designed to automate procurement workflows, manage vendors and contracts, ensure compliance, and provide secure role-based access.

## Architecture
- Backend: FastAPI service exposing REST APIs with OAuth2 security.
- Frontend: React + Vite SPA with Section 508 accessibility compliance.
- In-memory mock DB for demo; replace with PostgreSQL and Redis in production.

## Prerequisites
- Python 3.11+
- Node.js 20+
- Docker & Docker Compose (optional, recommended for easy setup)

## Running Locally

### Backend
1. Navigate to `python_service` folder.
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   venv\Scripts\activate   # Windows
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the backend server:
   ```bash
   uvicorn app.main:app --reload
   ```

### Frontend
1. Navigate to `ts_web` folder.
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the frontend dev server:
   ```bash
   npm run dev
   ```
4. Open browser at `http://localhost:5173`

## Using the Application
- Login with any username containing role keywords (e.g., "proc_officer" for Procurement Officer).
- Procurement Officers can create purchase requests.
- The UI and backend enforce role-based access control.

## Testing

### Backend
Run tests with:
```bash
pytest python_service/app/tests
```

### Frontend
Run tests with:
```bash
npm run test
```

## Environment Variables
See `.env.example` files in both `python_service` and `ts_web` for required environment variables.

## Notes
- This is a minimal runnable prototype focusing on purchase request creation and RBAC.
- Replace in-memory stores with persistent DB and implement OAuth2 token issuance for production.
- Accessibility features included in UI per Section 508 requirements.
- Integration with financial systems and MFA not implemented in this prototype.
