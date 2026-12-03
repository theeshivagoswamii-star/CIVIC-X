# CIVIC-X — Civic Intelligence & Resolution Network

CIVIC-X is an AI-powered civic intelligence and public issue resolution platform connecting citizens, municipal departments, field engineers, NGOs, researchers, and administrators.

## Monorepo Layout
- `frontend/` — Next.js 15 + React 19 + TypeScript + Tailwind CSS + Leaflet Maps
- `backend/` — FastAPI modular monolith + SQLAlchemy 2.0 + Alembic + Argon2id + JWT RBAC
- `ai-engine/` — Multilingual classification, vision/audio adapter, n-gram/API embeddings, duplicate detection, and spatial-temporal civic risk estimation
- `infrastructure/` — Production Dockerfiles for backend and frontend
- `documentation/` — Architecture, Database Schema, API Spec, Design System, Deployment, and Testing guides

## Quick Local Start (Zero External Dependencies)

### 1. Backend (`http://localhost:8000`)
```powershell
cd backend
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -e ../ai-engine -r pyproject.toml
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs available at `http://localhost:8000/docs`.

### 2. Frontend (`http://localhost:3000`)
```powershell
cd frontend
npm install
npm run dev
```

### 3. Production Stack (PostgreSQL + PostGIS + Redis + MinIO S3)
```bash
cp .env.example .env
docker compose up --build -d
```

## Seeded Pilot Role Accounts (Password: `CivicX@2026`)
- Citizen: `citizen@civicx.org`
- Department Officer (Lucknow PWD): `officer@civicx.org`
- Field Worker: `worker@civicx.org`
- Municipal Admin: `municipal@civicx.org`
- NGO Observer: `ngo@civicx.org`
- Researcher: `researcher@civicx.org`
- Super Admin: `admin@civicx.org`

