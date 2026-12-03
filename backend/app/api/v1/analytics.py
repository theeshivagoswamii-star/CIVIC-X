"""Analytics, SDG Intelligence, Risk Prediction, and Global Observatory endpoints (/api/v1/analytics)."""

from __future__ import annotations

import csv
import io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...models import CivicIssue
from ...services.analytics_service import (
    get_category_analytics,
    get_city_analytics,
    get_department_analytics,
    get_platform_analytics,
    get_risk_analytics,
    get_sdg_analytics,
)

router = APIRouter(prefix="/analytics", tags=["Analytics & Observatory"])


@router.get("/platform")
def platform_analytics(db: Session = Depends(get_db)):
    return get_platform_analytics(db)


@router.get("/departments")
def department_analytics(db: Session = Depends(get_db)):
    return get_department_analytics(db)


@router.get("/cities")
def city_analytics(db: Session = Depends(get_db)):
    return get_city_analytics(db)


@router.get("/categories")
def category_analytics(db: Session = Depends(get_db)):
    return {"categories": get_category_analytics(db)}


@router.get("/sdg")
def sdg_analytics(db: Session = Depends(get_db)):
    return get_sdg_analytics(db)


@router.get("/risk")
def risk_analytics(db: Session = Depends(get_db)):
    return get_risk_analytics(db)


@router.get("/export")
def export_public_csv(db: Session = Depends(get_db)):
    """Privacy-protected CSV export of civic issues (strips personal emails, phones, and reporter names)."""
    issues = db.execute(select(CivicIssue).where(CivicIssue.deleted_at.is_(None)).order_by(CivicIssue.created_at.desc())).scalars().all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["issue_code", "title", "category", "subcategory", "priority", "status", "city", "state_code", "country_code", "supporter_count", "created_at", "resolved_at"])
    for i in issues:
        writer.writerow([
            i.issue_code,
            i.title,
            i.category_name,
            i.subcategory_name or "",
            i.priority,
            i.status,
            i.city,
            i.state_code,
            i.country_code,
            i.supporter_count,
            i.created_at.isoformat(),
            i.resolved_at.isoformat() if i.resolved_at else "",
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=civicx-observatory-report.csv"},
    )

