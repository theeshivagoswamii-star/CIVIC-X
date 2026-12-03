"""Departments, Jurisdictions, and Field Worker endpoints (/api/v1/departments)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.constants import RoleName
from ...core.database import get_db
from ...models import CivicIssue, Department, IssueCategory, Organization, Role, User, UserRole
from ...schemas import DepartmentCreate, IssueOut
from ...services.audit_service import record_audit_event
from ..deps import AuthContext, get_optional_auth, require_roles
from .issues import serialize_issue

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("")
def list_departments(db: Session = Depends(get_db)):
    depts = db.execute(select(Department).where(Department.is_active.is_(True))).scalars().all()
    orgs = {o.id: o for o in db.execute(select(Organization)).scalars().all()}
    return [
        {
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "category": d.category,
            "organization_id": d.organization_id,
            "organization_name": orgs[d.organization_id].name if d.organization_id in orgs else None,
            "city": orgs[d.organization_id].city if d.organization_id in orgs else None,
            "jurisdiction_id": d.jurisdiction_id,
        }
        for d in depts
    ]


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = db.execute(select(IssueCategory)).scalars().all()
    return [
        {
            "id": c.id,
            "slug": c.slug,
            "name": c.name,
            "description": c.description,
            "default_department_category": c.default_department_category,
            "subcategories": c.subcategories_json,
        }
        for c in cats
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    auth: AuthContext = Depends(require_roles(RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN)),
    db: Session = Depends(get_db),
):
    org = db.get(Organization, payload.organization_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    dept = Department(
        organization_id=org.id,
        name=payload.name,
        code=payload.code.upper(),
        category=payload.category,
        jurisdiction_id=payload.jurisdiction_id,
        contact_details=payload.contact_details,
    )
    db.add(dept)
    db.flush()
    record_audit_event(
        db,
        action="DEPARTMENT_CREATED",
        entity_type="department",
        entity_id=dept.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles)),
        organization_id=org.id,
        metadata={"code": dept.code, "name": dept.name},
    )
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "name": dept.name, "code": dept.code, "category": dept.category}


@router.get("/{department_id}/issues", response_model=list[IssueOut])
def get_department_issues(
    department_id: str,
    auth: AuthContext | None = Depends(get_optional_auth),
    db: Session = Depends(get_db),
):
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    rows = db.execute(
        select(CivicIssue)
        .where(CivicIssue.department_id == department_id, CivicIssue.deleted_at.is_(None))
        .order_by(CivicIssue.created_at.desc())
    ).scalars().all()
    return [serialize_issue(db, r, auth) for r in rows]


@router.get("/{department_id}/workers")
def get_department_workers(
    department_id: str,
    auth: AuthContext = Depends(
        require_roles(RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN)
    ),
    db: Session = Depends(get_db),
):
    worker_role = db.execute(select(Role).where(Role.name == RoleName.FIELD_WORKER.value)).scalar_one_or_none()
    if not worker_role:
        return []
    user_roles = db.execute(
        select(UserRole).where(UserRole.role_id == worker_role.id)
    ).scalars().all()
    workers = []
    for ur in user_roles:
        if ur.department_id is None or ur.department_id == department_id:
            u = db.get(User, ur.user_id)
            if u and u.deleted_at is None:
                workers.append({"id": u.id, "full_name": u.full_name, "department_id": ur.department_id})
    return workers

