"""Pydantic v2 request and response schemas for CIVIC-X."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, EmailStr, Field


# --- Auth & Users ---

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    preferred_language: str = Field(default="en", max_length=16)
    consent_accepted: bool = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str


class RoleAssignmentOut(BaseModel):
    role: str
    organization_id: str | None = None
    department_id: str | None = None


class UserOut(BaseModel):
    id: str
    full_name: str
    email: str
    phone: str | None = None
    status: str
    preferred_language: str
    roles: list[str]
    role_assignments: list[RoleAssignmentOut] = []
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class UpdateProfileRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    preferred_language: str | None = Field(default=None, max_length=16)
    phone: str | None = Field(default=None, max_length=32)


# --- Issues ---

class IssueCreate(BaseModel):
    title: str = Field(min_length=4, max_length=240)
    description: str = Field(min_length=8, max_length=5000)
    category_name: str | None = Field(default=None, max_length=120)
    subcategory_name: str | None = Field(default=None, max_length=120)
    priority: str | None = Field(default=None, pattern="^(low|medium|high|critical)$")
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    address: str | None = Field(default=None, max_length=300)
    city: str = Field(default="Lucknow", max_length=120)
    state_code: str = Field(default="UP", max_length=16)
    country_code: str = Field(default="IND", max_length=8)
    is_anonymous_public: bool = False


class IssueUpdate(BaseModel):
    status: str | None = None
    priority: str | None = Field(default=None, pattern="^(low|medium|high|critical)$")
    category_name: str | None = None
    department_id: str | None = None
    remarks: str | None = None


class IssueAssignRequest(BaseModel):
    department_id: str
    assigned_to: str | None = None
    remarks: str | None = None


class StatusActionRequest(BaseModel):
    remarks: str | None = None


class WorkOrderCreate(BaseModel):
    assigned_worker_id: str
    description: str = Field(min_length=5, max_length=2000)


class EvidenceCreate(BaseModel):
    evidence_type: str = Field(default="after", pattern="^(before|during|after|document)$")
    notes: str | None = Field(default=None, max_length=2000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    media_id: str | None = None


class VerificationRequest(BaseModel):
    feedback: str | None = Field(default=None, max_length=2000)


class ReopenRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=2000)


class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comments: str | None = Field(default=None, max_length=2000)


class SupportRequest(BaseModel):
    follow: bool = True
    support: bool = True


class IssueMediaOut(BaseModel):
    id: str
    media_type: str
    storage_key: str
    original_filename: str
    mime_type: str
    size_bytes: int
    url: str
    ai_analysis_json: dict[str, Any] | None = None
    created_at: datetime


class IssueHistoryOut(BaseModel):
    id: str
    previous_status: str | None
    new_status: str
    changed_by: str | None
    remarks: str | None
    created_at: datetime


class WorkOrderOut(BaseModel):
    id: str
    issue_id: str
    department_id: str
    assigned_worker_id: str
    description: str
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class ResolutionEvidenceOut(BaseModel):
    id: str
    issue_id: str
    work_order_id: str | None
    submitted_by: str
    media_id: str | None
    evidence_type: str
    notes: str | None
    latitude: float | None
    longitude: float | None
    submitted_at: datetime


class IssueOut(BaseModel):
    id: str
    issue_code: str
    title: str
    description: str
    category_name: str
    subcategory_name: str | None
    priority: str
    status: str
    latitude: float | None
    longitude: float | None
    address: str | None
    city: str
    state_code: str
    country_code: str
    is_anonymous_public: bool
    department_id: str | None
    department_name: str | None = None
    master_issue_id: str | None
    reported_by_name: str
    ai_confidence: float | None
    ai_summary: str | None
    ai_provider_mode: str | None
    human_review_required: bool
    supporter_count: int
    sla_ack_due_at: datetime | None
    sla_resolve_due_at: datetime | None
    acknowledged_at: datetime | None
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime


class IssueDetailOut(IssueOut):
    media: list[IssueMediaOut] = []
    history: list[IssueHistoryOut] = []
    work_orders: list[WorkOrderOut] = []
    evidence: list[ResolutionEvidenceOut] = []
    sdg_mappings: list[dict[str, Any]] = []
    duplicate_candidates: list[dict[str, Any]] = []


class PaginatedIssuesOut(BaseModel):
    items: list[IssueOut]
    total: int
    page: int
    page_size: int


# --- AI Endpoints ---

class AIClassifyRequest(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    description: str = Field(min_length=2, max_length=5000)
    language_hint: str | None = None


class AIDuplicateRequest(BaseModel):
    title: str
    description: str
    category: str
    latitude: float | None = None
    longitude: float | None = None


class AISummaryRequest(BaseModel):
    title: str
    description: str
    category: str | None = None


# --- Departments & Admin ---

class DepartmentCreate(BaseModel):
    organization_id: str
    name: str = Field(min_length=2, max_length=180)
    code: str = Field(min_length=2, max_length=48)
    category: str = Field(min_length=2, max_length=64)
    jurisdiction_id: str | None = None
    contact_details: dict[str, Any] | None = None


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    organization_type: str = Field(default="municipal_corporation")
    country_code: str = Field(default="IND")
    region_code: str = Field(default="UP")
    city: str = Field(default="Lucknow")


class RoleUpdateRequest(BaseModel):
    role: str
    organization_id: str | None = None
    department_id: str | None = None


class DuplicateReviewRequest(BaseModel):
    decision: str = Field(pattern="^(confirmed|rejected)$")


class SettingsUpdateRequest(BaseModel):
    settings: dict[str, Any]

