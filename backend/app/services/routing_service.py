"""Smart department routing and SLA calculation service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Department, GeographicJurisdiction, ServiceLevelAgreement


CATEGORY_TO_DEPT_KEY: dict[str, str] = {
    "road infrastructure": "roads_engineering",
    "pothole": "roads_engineering",
    "sanitation & solid waste": "sanitation",
    "garbage": "sanitation",
    "water supply & leakage": "water",
    "water leakage": "water",
    "drainage & flooding": "drainage",
    "drainage": "drainage",
    "street lighting & power": "electrical",
    "streetlights": "electrical",
    "public parks & spaces": "parks",
    "traffic & road safety": "traffic",
    "public health & hazards": "health",
    "governance & civic services": "municipal_admin",
}


def resolve_department_category(category_name: str, ai_dept_cat: str | None = None) -> str:
    if ai_dept_cat:
        return ai_dept_cat
    key = category_name.strip().lower()
    if key in CATEGORY_TO_DEPT_KEY:
        return CATEGORY_TO_DEPT_KEY[key]
    for pattern, dept_cat in CATEGORY_TO_DEPT_KEY.items():
        if pattern in key:
            return dept_cat
    return "municipal_admin"


def route_issue_to_department(
    db: Session,
    *,
    city: str,
    category_name: str,
    suggested_dept_cat: str | None = None,
) -> tuple[Department | None, GeographicJurisdiction | None]:
    jurisdiction = db.execute(
        select(GeographicJurisdiction).where(GeographicJurisdiction.city_name.ilike(city.strip()))
    ).scalar_one_or_none()

    dept_cat = resolve_department_category(category_name, suggested_dept_cat)

    if jurisdiction:
        dept = db.execute(
            select(Department).where(
                Department.jurisdiction_id == jurisdiction.id,
                Department.category == dept_cat,
                Department.is_active.is_(True),
            )
        ).scalar_one_or_none()
        if dept:
            return dept, jurisdiction

    # Fallback: match active department by category within city organization if configured
    depts = db.execute(select(Department).where(Department.category == dept_cat, Department.is_active.is_(True))).scalars().all()
    if jurisdiction:
        for d in depts:
            if d.organization_id == jurisdiction.organization_id:
                return d, jurisdiction
    return None, jurisdiction


def compute_sla_deadlines(
    db: Session,
    *,
    department_id: str | None,
    category_name: str,
    priority: str,
    base_time: datetime | None = None,
) -> tuple[datetime, datetime]:
    now = base_time or datetime.now(timezone.utc)
    ack_hours = 24
    resolve_hours = 72

    if department_id:
        sla = db.execute(
            select(ServiceLevelAgreement).where(
                ServiceLevelAgreement.department_id == department_id,
                ServiceLevelAgreement.category_name.ilike(category_name),
            )
        ).scalar_one_or_none()
        if sla:
            ack_hours = sla.acknowledgement_hours
            resolve_hours = sla.resolution_target_hours

    if priority == "critical":
        ack_hours = min(ack_hours, 4)
        resolve_hours = min(resolve_hours, 24)
    elif priority == "high":
        ack_hours = min(ack_hours, 12)
        resolve_hours = min(resolve_hours, 48)

    return now + timedelta(hours=ack_hours), now + timedelta(hours=resolve_hours)

