# CIVIC-X Deployment Guide

## Environment Variables
See `.env.example` at repository root. Key production overrides:
- `SECRET_KEY`: Cryptographically random 64-byte string.
- `DATABASE_URL`: `postgresql+psycopg://civicx:<password>@postgres:5432/civicx`
- `REDIS_URL`: `redis://redis:6379/0`
- `STORAGE_BACKEND`: `s3` with `S3_ENDPOINT_URL`, `S3_BUCKET_NAME`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`.
- `OPENAI_API_KEY` or `GEMINI_API_KEY`: Optional LLM & Vision AI providers. If omitted, the AI engine transparently uses `heuristic_fallback` mode and flags low-confidence reports for human review.

## Docker Compose Deployment
```bash
docker compose up --build -d
docker compose logs -f backend frontend
```

## Database Migrations
```bash
cd backend
alembic upgrade head
```

## Security & DPDPA 2023 Checklist
- Run behind TLS reverse proxy (HTTPS) in production.
- Configure `ALLOWED_ORIGINS` strictly to production frontend domain(s).
- Rotate `SECRET_KEY` and DB credentials via secret manager.
- Enable regular automated `pg_dump` backups for PostgreSQL + PostGIS.

