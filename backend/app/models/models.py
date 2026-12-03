"""SQLAlchemy ORM models for CIVIC-X."""

from __future__ import annotations

from datetime import datetime, timezone
import uuid
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    consent_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user_roles: Mapped[list["UserRole"]] = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    organization_type: Mapped[str] = mapped_column(String(64), nullable=False)
    country_code: Mapped[str] = mapped_column(String(8), default="IND", nullable=False)
    region_code: Mapped[str] = mapped_column(String(16), default="UP", nullable=False)
    city: Mapped[str] = mapped_column(String(120), default="Lucknow", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class GeographicJurisdiction(Base):
    __tablename__ = "geographic_jurisdictions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    country_code: Mapped[str] = mapped_column(String(8), default="IND", nullable=False)
    state_code: Mapped[str] = mapped_column(String(16), default="UP", nullable=False)
    city_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    radius_km: Mapped[float] = mapped_column(Float, default=25.0, nullable=False)
    boundary_geometry: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    jurisdiction_id: Mapped[str | None] = mapped_column(ForeignKey("geographic_jurisdictions.id"), nullable=True)
    contact_details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserRole(Base):
    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role_id", "organization_id", name="uq_user_role_org"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    role_id: Mapped[str] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    organization_id: Mapped[str | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="user_roles")
    role: Mapped["Role"] = relationship("Role")


class IssueCategory(Base):
    __tablename__ = "issue_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    default_department_category: Mapped[str] = mapped_column(String(64), nullable=False)
    subcategories_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)


class CivicIssue(Base):
    __tablename__ = "civic_issues"
    __table_args__ = (
        Index("ix_civic_issues_geo", "latitude", "longitude"),
        Index("ix_civic_issues_city_status", "city", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[str | None] = mapped_column(ForeignKey("issue_categories.id"), nullable=True)
    category_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    subcategory_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    priority: Mapped[str] = mapped_column(String(24), default="medium", index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="SUBMITTED", index=True, nullable=False)

    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    address: Mapped[str | None] = mapped_column(String(300), nullable=True)
    city: Mapped[str] = mapped_column(String(120), default="Lucknow", index=True, nullable=False)
    state_code: Mapped[str] = mapped_column(String(16), default="UP", nullable=False)
    country_code: Mapped[str] = mapped_column(String(8), default="IND", nullable=False)
    is_anonymous_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    organization_id: Mapped[str | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    jurisdiction_id: Mapped[str | None] = mapped_column(ForeignKey("geographic_jurisdictions.id"), nullable=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), index=True, nullable=True)
    master_issue_id: Mapped[str | None] = mapped_column(ForeignKey("civic_issues.id"), nullable=True)
    reported_by: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)

    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_provider_mode: Mapped[str | None] = mapped_column(String(48), nullable=True)
    human_review_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supporter_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    sla_ack_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_resolve_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class IssueMedia(Base):
    __tablename__ = "issue_media"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    media_type: Mapped[str] = mapped_column(String(24), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    ai_analysis_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class IssueAssignment(Base):
    __tablename__ = "issue_assignments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"), nullable=False)
    assigned_to: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    assigned_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    assignment_status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class IssueStatusHistory(Base):
    __tablename__ = "issue_status_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    new_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"), nullable=False)
    assigned_worker_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    assigned_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="assigned", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ResolutionEvidence(Base):
    __tablename__ = "resolution_evidence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    work_order_id: Mapped[str | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True)
    submitted_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    media_id: Mapped[str | None] = mapped_column(ForeignKey("issue_media.id"), nullable=True)
    evidence_type: Mapped[str] = mapped_column(String(24), default="after", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class CitizenVerification(Base):
    __tablename__ = "citizen_verifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    citizen_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(24), nullable=False)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class IssueSupporter(Base):
    __tablename__ = "issue_supporters"
    __table_args__ = (UniqueConstraint("issue_id", "user_id", name="uq_issue_supporter"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    is_following: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_supporting: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class IssueDuplicate(Base):
    __tablename__ = "issue_duplicates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    master_issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    duplicate_issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    similarity_breakdown_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    review_status: Mapped[str] = mapped_column(String(24), default="pending_review", nullable=False)
    reviewed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    issue_id: Mapped[str | None] = mapped_column(ForeignKey("civic_issues.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(48), default="issue_update", nullable=False)
    channel: Mapped[str] = mapped_column(String(24), default="in_app", nullable=False)
    delivery_status: Mapped[str] = mapped_column(String(24), default="sent", nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class SDGMapping(Base):
    __tablename__ = "sdg_mappings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_category_id: Mapped[str | None] = mapped_column(ForeignKey("issue_categories.id"), nullable=True)
    category_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    sdg_goal: Mapped[str] = mapped_column(String(16), nullable=False)
    sdg_title: Mapped[str] = mapped_column(String(160), nullable=False)
    sdg_target: Mapped[str] = mapped_column(String(32), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.85, nullable=False)
    methodology: Mapped[str] = mapped_column(String(120), default="CIVIC-X Taxonomy Mapping v1.0", nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    sequence_number: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_role: Mapped[str] = mapped_column(String(48), default="system", nullable=False)
    organization_id: Mapped[str | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    previous_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    record_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class ServiceLevelAgreement(Base):
    __tablename__ = "service_level_agreements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    issue_category_id: Mapped[str | None] = mapped_column(ForeignKey("issue_categories.id"), nullable=True)
    category_name: Mapped[str] = mapped_column(String(120), nullable=False)
    acknowledgement_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    resolution_target_hours: Mapped[int] = mapped_column(Integer, default=72, nullable=False)


class CitizenFeedback(Base):
    __tablename__ = "citizen_feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("civic_issues.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PlatformSetting(Base):
    __tablename__ = "platform_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    value_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    updated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    jti: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

