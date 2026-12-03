# CIVIC-X System Architecture

## 1. Overview
CIVIC-X (Civic Intelligence & Resolution Network) is architected as a **modular monolith** with cleanly separated domain services, an independent Python **AI Intelligence Engine**, and a **Next.js App Router** frontend. The system is designed for city-level pilot deployments in India (with localized jurisdictions, DPDPA 2023 privacy safeguards, and multilingual support) while scaling horizontally to a national and global observatory network.

## 2. Monorepo Structure
```
CIVIC-X/
├── frontend/               # Next.js 15 + React + TypeScript + Tailwind CSS
├── backend/                # FastAPI modular monolith + SQLAlchemy + Alembic
├── ai-engine/              # Modular AI services (classification, vision, embeddings, duplicates, risk)
├── infrastructure/         # Dockerfiles, Nginx reverse proxy config, deployment scripts
├── documentation/          # Architecture, Database Schema, API Spec, Design System, Deployment
├── docker-compose.yml      # Production multi-container stack (Postgres/PostGIS, Redis, MinIO, Backend, Frontend)
├── .env.example            # Environment configuration template
├── DEVELOPMENT_PROGRESS.md # Live milestone and verification tracking
└── README.md               # Setup, development, and deployment guide
```

## 3. Core Backend Domain Modules (`backend/app/services/`)
1. **Authentication Service** — Argon2id password hashing, JWT access/refresh tokens with secure HttpOnly cookies & bearer support, session revocation, RBAC enforcement.
2. **User Management Service** — User profiles, language preferences, role assignments across organizations/jurisdictions, account deletion/privacy workflows.
3. **Issue Management Service** — Unique `CIV-<COUNTRY>-<REGION>-<SEQ>` code generation, strict 17-state lifecycle state machine, media attachment metadata, community following/support with rate-limit/abuse protection.
4. **AI Intelligence Service** — Bridge to `ai-engine/` supporting configurable OpenAI-compatible / Gemini / local heuristic fallback providers when API keys are absent (explicitly tagged as fallback/unavailable mode without blocking reporting).
5. **Duplicate Detection Service** — Haversine geographic proximity + TF-IDF/embedding text similarity + category + time-window scoring, master-issue linking, and admin review queue for uncertain matches.
6. **Department Routing Service** — Jurisdiction + category configurable routing rules with administrative review queue fallback when no jurisdiction department matches.
7. **Resolution Verification Service** — Work orders, field worker before/after timestamped & geolocated evidence, citizen verify/dispute loop, escalation rules.
8. **Notification Service** — In-app persistent notifications with async retry queue abstraction and optional email/SMS provider hooks.
9. **Analytics & Performance Service** — Transparent, documented Department Performance Index (DPI), SLA overdue tracking, category/city/trend aggregations from real DB rows.
10. **SDG Mapping Service** — UN SDG (3, 6, 7, 9, 11, 13, 16) goal/target mapping with methodology, confidence, and independent disclaimer.
11. **Civic Transparency Ledger (Audit Service)** — Append-only `audit_logs` with SHA-256 hash chaining (`previous_hash` + `record_hash`) for tamper-evident verification.
12. **Organization & Jurisdiction Service** — Multi-tenant municipalities, departments, SLAs, and geographic boundaries.

## 4. Security & Privacy Architecture (DPDPA 2023 Ready)
- **Password Hashing**: Argon2id via `argon2-cffi` / `passlib`.
- **Server-side RBAC**: Every endpoint validates authenticated user roles and organization/department scope via FastAPI dependencies.
- **PII Protection**: Public APIs and Observatory endpoints strip personal emails, phone numbers, exact home coordinates (obfuscated/truncated where requested), and internal administrative remarks.
- **File Uploads**: Strict MIME type allowlist, size limits, sanitized storage keys, served from S3-compatible object storage (or local `./uploads` dev store behind an authenticated/validated media route).
- **Tamper-Evident Audit Trail**: Every state change, assignment, escalation, verification, and admin action records an immutable audit event with cryptographic hash chaining.

## 5. Database Portability (PostgreSQL+PostGIS & SQLite Dev)
- Production targets **PostgreSQL 16 + PostGIS + Redis + S3/MinIO** via `docker-compose.yml`.
- Local development and CI/CD test suites run out-of-the-box against **SQLite** (or any `DATABASE_URL`) using portable UUID string/type adapters and Haversine spatial queries when PostGIS is not attached, ensuring zero-friction local verification while keeping full Alembic migration compatibility.

