# CIVIC-X Testing Guide

## Backend Automated Tests (`pytest`)
Tests cover Argon2id auth, RBAC enforcement, unique `CIV-*` ID generation, AI multilingual classification (`Road par bahut bada pothole hai...`), media upload MIME validation, controlled 17-state workflow transitions, work orders, resolution evidence, citizen verification, reopen audit logging, SHA-256 audit chain integrity, and analytics/CSV export.
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## Frontend Automated Tests (`vitest` & `next build`)
```powershell
cd frontend
npm test
npm run build
```

