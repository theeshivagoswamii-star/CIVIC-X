# CIVIC-X REST API Specification (`/api/v1`)

All endpoints enforce Pydantic v2 request/response validation, structured error envelopes, pagination (`page`, `page_size`), and server-side RBAC.

## Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Register a citizen account (Argon2id hash, consent flag, default `citizen` role).
- `POST /api/v1/auth/login` — Authenticate with email & password; returns access + refresh tokens and user roles.
- `POST /api/v1/auth/logout` — Revoke current session/refresh token and record audit event.
- `POST /api/v1/auth/refresh` — Rotate refresh token and issue new access token.
- `GET /api/v1/auth/me` — Return authenticated user profile, roles, and organization/department scope.
- `PATCH /api/v1/auth/me` — Update profile, language preference, or privacy settings.
- `DELETE /api/v1/auth/me` — DPDPA account anonymization / soft-deletion request.

## Issues (`/api/v1/issues`)
- `POST /api/v1/issues` — Submit a new civic issue, generate `CIV-<COUNTRY>-<STATE>-<SEQ>` ID, run AI classification (graceful fallback if external AI unavailable), run duplicate check, auto-route to matching jurisdiction department or admin queue.
- `GET /api/v1/issues` — List issues with filters (`status`, `category`, `priority`, `city`, `department_id`, `mine`, `search`, `bbox`). Public callers only receive privacy-redacted fields.
- `GET /api/v1/issues/{id}` — Full issue details, media references, timeline, SDG mappings, resolution evidence, duplicate links.
- `PATCH /api/v1/issues/{id}` — Authorized update (status transition via state machine, priority, department reassignment).
- `POST /api/v1/issues/{id}/media` — Upload photo/video/audio evidence (validated MIME + size).
- `GET /api/v1/issues/{id}/history` — Immutable status history + related audit trail.
- `POST /api/v1/issues/{id}/support` — Support or follow an issue (rate-limited, one support per user).
- `POST /api/v1/issues/{id}/reopen` — Reopen a resolved/closed issue with reason (creates audit event).
- `POST /api/v1/issues/{id}/feedback` — Submit citizen satisfaction rating (1–5) and feedback.

## AI Civic Intelligence (`/api/v1/ai`)
- `POST /api/v1/ai/classify` — Multilingual text classification -> category, subcategory, priority, department suggestion, SDG mapping, confidence, human_review_required.
- `POST /api/v1/ai/detect-duplicates` — Compare candidate issue against existing issues using geo + text + category + time window.
- `POST /api/v1/ai/analyze-image` — Vision analysis (LLM vision provider if configured, or explicit metadata/unavailable indicator).
- `POST /api/v1/ai/generate-summary` — Concise institutional summary + action brief.
- `GET /api/v1/ai/status` — Current AI provider configuration & availability status.

## Departments & Routing (`/api/v1/departments`)
- `GET /api/v1/departments` — List departments with jurisdiction & SLA summaries.
- `POST /api/v1/departments` — Create department (Municipal Admin / Super Admin).
- `GET /api/v1/departments/{id}/issues` — Issues assigned to department.
- `GET /api/v1/departments/{id}/workers` — Field workers scoped to department.
- `POST /api/v1/issues/{id}/assign` — Assign issue to department and/or officer (admin/officer).
- `POST /api/v1/issues/{id}/acknowledge` — Officer acknowledges issue (`ASSIGNED -> ACKNOWLEDGED`).
- `POST /api/v1/issues/{id}/request-info` — Request more info (`NEEDS_INFORMATION`).
- `POST /api/v1/issues/{id}/escalate` — Escalate overdue or disputed issue (`ESCALATED`).

## Resolution Verification & Work Orders (`/api/v1/issues` & `/api/v1/work-orders`)
- `POST /api/v1/issues/{id}/work-orders` — Create work order and assign field worker.
- `GET /api/v1/work-orders` — List work orders (scoped to field worker / department officer).
- `POST /api/v1/issues/{id}/start-work` — Start work (`ACKNOWLEDGED -> IN_PROGRESS`).
- `POST /api/v1/issues/{id}/evidence` — Field worker uploads before/during/after timestamped geolocated evidence.
- `POST /api/v1/issues/{id}/submit-resolution` — Department submits resolution (`IN_PROGRESS -> RESOLUTION_SUBMITTED -> AWAITING_CITIZEN_VERIFICATION`).
- `POST /api/v1/issues/{id}/verify` — Citizen confirms resolution (`AWAITING_CITIZEN_VERIFICATION -> RESOLVED`).
- `POST /api/v1/issues/{id}/dispute` — Citizen disputes resolution (`AWAITING_CITIZEN_VERIFICATION -> DISPUTED`).

## Analytics & Global Observatory (`/api/v1/analytics`)
- `GET /api/v1/analytics/platform` — Real-time platform KPIs, status distribution, trend series.
- `GET /api/v1/analytics/departments` — Department Performance Index (DPI) with documented scoring weights & breakdown.
- `GET /api/v1/analytics/cities` — City & state-level aggregations + heatmap points.
- `GET /api/v1/analytics/categories` — Category breakdown & resolution times.
- `GET /api/v1/analytics/sdg` — UN SDG distribution, target mapping, methodology, disclaimer.
- `GET /api/v1/analytics/risk` — Recurring civic risk hotspots & anomaly indicators (explicitly labelled as statistical estimates).
- `GET /api/v1/analytics/export` — CSV export of privacy-protected public analytics.

## Notifications (`/api/v1/notifications`)
- `GET /api/v1/notifications` — Authenticated user's notifications.
- `POST /api/v1/notifications/{id}/read` — Mark notification read.

## Administration (`/api/v1/admin`)
- `GET /api/v1/admin/users` — User directory & role assignments.
- `PATCH /api/v1/admin/users/{id}/role` — Assign/update roles.
- `GET /api/v1/admin/organizations` / `POST /api/v1/admin/organizations` — Organization & jurisdiction management.
- `GET /api/v1/admin/duplicates` / `POST /api/v1/admin/duplicates/{id}/review` — Review uncertain duplicate matches.
- `GET /api/v1/admin/audit-logs` — Tamper-evident hash-chained audit ledger with chain verification status.
- `GET /api/v1/admin/settings` / `PATCH /api/v1/admin/settings` — Platform, SLA, AI, and DPI configuration.

