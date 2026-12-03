"""Administration, Duplicate Review, Audit Ledger, and Platform Settings endpoints (/api/v1/admin)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from ...core.constants import IssueStatus, RoleName
from ...core.database import get_db
from ...models import (
    AuditLog,
    CivicIssue,
    IssueDuplicate,
    Organization,
    PlatformSetting,
    Role,
    User,
    UserRole,
)
from ...schemas import DuplicateReviewRequest, OrganizationCreate, RoleUpdateRequest, SettingsUpdateRequest
from ...services.audit_service import record_audit_event, verify_audit_chain
from ..deps import AuthContext, require_roles

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/users")
def list_users(
    auth: AuthContext = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.MUNICIPAL_ADMIN)),
    db: Session = Depends(get_db),
):
    users = db.execute(
        select(User).options(selectinload(User.user_roles).selectinload(UserRole.role)).where(User.deleted_at.is_(None))
    ).scalars().all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "status": u.status,
            "preferred_language": u.preferred_language,
            "roles": [ur.role.name for ur in u.user_roles if ur.role],
            "created_at": u.created_at,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/role")
def assign_role(
    user_id: str,
    payload: RoleUpdateRequest,
    auth: AuthContext = Depends(require_roles(RoleName.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user or user.deleted_at is not None:
        raise HTTPException(status_code=404, detail="User not found")
    role = db.execute(select(Role).where(Role.name == payload.role)).scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    existing = db.execute(
        select(UserRole).where(
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
            UserRole.organization_id == payload.organization_id,
        )
    ).scalar_one_or_none()
    if not existing:
        db.add(
            UserRole(
                user_id=user.id,
                role_id=role.id,
                organization_id=payload.organization_id,
                department_id=payload.department_id,
            )
        )
        record_audit_event(
            db,
            action="USER_ROLE_ASSIGNED",
            entity_type="user",
            entity_id=user.id,
            actor_id=auth.user.id,
            actor_role=next(iter(auth.roles)),
            metadata={"role": role.name},
        )
        db.commit()
    return {"status": "role_assigned", "user_id": user.id, "role": role.name}


@router.get("/organizations")
def list_organizations(
    auth: AuthContext = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.MUNICIPAL_ADMIN, RoleName.NGO_OBSERVER, RoleName.RESEARCHER)),
    db: Session = Depends(get_db),
):
    orgs = db.execute(select(Organization)).scalars().all()
    return [
        {
            "id": o.id,
            "name": o.name,
            "organization_type": o.organization_type,
            "country_code": o.country_code,
            "region_code": o.region_code,
            "city": o.city,
            "status": o.status,
        }
        for o in orgs
    ]


@router.post("/organizations", status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    auth: AuthContext = Depends(require_roles(RoleName.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    org = Organization(
        name=payload.name,
        organization_type=payload.organization_type,
        country_code=payload.country_code.upper(),
        region_code=payload.region_code.upper(),
        city=payload.city,
    )
    db.add(org)
    db.flush()
    record_audit_event(
        db,
        action="ORGANIZATION_CREATED",
        entity_type="organization",
        entity_id=org.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles)),
        metadata={"name": org.name, "city": org.city},
    )
    db.commit()
    db.refresh(org)
    return {"id": org.id, "name": org.name, "city": org.city}


@router.get("/duplicates")
def list_duplicate_reviews(
    auth: AuthContext = Depends(require_roles(RoleName.MUNICIPAL_ADMIN, RoleName.DEPARTMENT_OFFICER, RoleName.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    dups = db.execute(select(IssueDuplicate).order_by(IssueDuplicate.created_at.desc())).scalars().all()
    results = []
    for d in dups:
        master = db.get(CivicIssue, d.master_issue_id)
        dup_iss = db.get(CivicIssue, d.duplicate_issue_id)
        results.append(
            {
                "id": d.id,
                "master_issue_id": d.master_issue_id,
                "master_issue_code": master.issue_code if master else None,
                "master_title": master.title if master else None,
                "duplicate_issue_id": d.duplicate_issue_id,
                "duplicate_issue_code": dup_iss.issue_code if dup_iss else None,
                "duplicate_title": dup_iss.title if dup_iss else None,
                "confidence_score": d.confidence_score,
                "similarity_breakdown": d.similarity_breakdown_json,
                "review_status": d.review_status,
            }
        )
    return results


@router.post("/duplicates/{duplicate_id}/review")
def review_duplicate(
    duplicate_id: str,
    payload: DuplicateReviewRequest,
    auth: AuthContext = Depends(require_roles(RoleName.MUNICIPAL_ADMIN, RoleName.DEPARTMENT_OFFICER, RoleName.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    dup = db.get(IssueDuplicate, duplicate_id)
    if not dup:
        raise HTTPException(status_code=404, detail="Duplicate record not found")

    dup.review_status = payload.decision
    dup.reviewed_by = auth.user.id
    if payload.decision == "confirmed":
        dup_issue = db.get(CivicIssue, dup.duplicate_issue_id)
        master_issue = db.get(CivicIssue, dup.master_issue_id)
        if dup_issue and master_issue:
            dup_issue.master_issue_id = master_issue.id
            dup_issue.status = IssueStatus.DUPLICATE.value
            master_issue.supporter_count += 1

    record_audit_event(
        db,
        action="DUPLICATE_REVIEWED",
        entity_type="issue_duplicate",
        entity_id=dup.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles)),
        metadata={"decision": payload.decision},
    )
    db.commit()
    return {"id": dup.id, "review_status": dup.review_status}


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 100,
    auth: AuthContext = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.MUNICIPAL_ADMIN, RoleName.NGO_OBSERVER, RoleName.RESEARCHER)),
    db: Session = Depends(get_db),
):
    rows = db.execute(select(AuditLog).order_by(desc(AuditLog.sequence_number)).limit(min(limit, 250))).scalars().all()
    chain_status = verify_audit_chain(db)
    return {
        "chain_integrity": chain_status,
        "logs": [
            {
                "id": r.id,
                "sequence_number": r.sequence_number,
                "actor_id": r.actor_id,
                "actor_role": r.actor_role,
                "action": r.action,
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "metadata": r.metadata_json,
                "previous_hash": r.previous_hash,
                "record_hash": r.record_hash,
                "created_at": r.created_at,
            }
            for r in rows
        ],
    }


@router.get("/settings")
def get_settings_endpoint(
    auth: AuthContext = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.MUNICIPAL_ADMIN)),
    db: Session = Depends(get_db),
):
    rows = db.execute(select(PlatformSetting)).scalars().all()
    return {r.key: r.value_json for r in rows}


@router.patch("/settings")
def update_settings(
    payload: SettingsUpdateRequest,
    auth: AuthContext = Depends(require_roles(RoleName.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    for key, val in payload.settings.items():
        existing = db.execute(select(PlatformSetting).where(PlatformSetting.key == key)).scalar_one_or_none()
        if existing:
            existing.value_json = val if isinstance(val, dict) else {"value": val}
            existing.updated_by = auth.user.id
        else:
            db.add(
                PlatformSetting(
                    key=key,
                    value_json=val if isinstance(val, dict) else {"value": val},
                    updated_by=auth.user.id,
                )
            )
    record_audit_event(
        db,
        action="PLATFORM_SETTINGS_UPDATED",
        entity_type="platform_setting",
        entity_id="global",
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles)),
        metadata={"keys": list(payload.settings.keys())},
    )
    db.commit()
    return {"status": "updated", "keys": list(payload.settings.keys())}

