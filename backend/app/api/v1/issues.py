"""Civic Issues CRUD, unique ID generation, AI triage, duplicate check, routing, media upload, support, and reopen."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ai_engine.classification.classifier import CivicClassifier
from ai_engine.duplicate_detection.detector import CandidateIssue, DuplicateDetector
from ai_engine.vision.analyzer import MediaAnalyzer

from ...core.config import get_settings
from ...core.constants import IssueStatus, RoleName, validate_transition
from ...core.database import get_db
from ...models import (
    CitizenFeedback,
    CivicIssue,
    Department,
    IssueCategory,
    IssueDuplicate,
    IssueMedia,
    IssueStatusHistory,
    IssueSupporter,
    ResolutionEvidence,
    SDGMapping,
    User,
    WorkOrder,
)
from ...schemas import (
    FeedbackCreate,
    IssueCreate,
    IssueDetailOut,
    IssueHistoryOut,
    IssueMediaOut,
    IssueOut,
    IssueUpdate,
    PaginatedIssuesOut,
    ReopenRequest,
    ResolutionEvidenceOut,
    SupportRequest,
    WorkOrderOut,
)
from ...services.audit_service import record_audit_event
from ...services.notification_service import create_notification
from ...services.routing_service import compute_sla_deadlines, route_issue_to_department
from ..deps import AuthContext, get_current_auth, get_optional_auth

router = APIRouter(prefix="/issues", tags=["Civic Issues"])

ALLOWED_MIME_PREFIXES = ("image/", "video/", "audio/", "application/pdf")


def _generate_issue_code(db: Session, country_code: str, state_code: str) -> str:
    cc = (country_code or "IND").upper()[:3]
    sc = (state_code or "XX").upper()[:3]
    count = db.execute(select(func.count(CivicIssue.id))).scalar_one() or 0
    seq = 100 + count + 1
    code = f"CIV-{cc}-{sc}-{seq:06d}"
    while db.execute(select(CivicIssue.id).where(CivicIssue.issue_code == code)).scalar_one_or_none():
        seq += 1
        code = f"CIV-{cc}-{sc}-{seq:06d}"
    return code


def serialize_issue(db: Session, issue: CivicIssue, auth: AuthContext | None = None) -> IssueOut:
    dept_name = None
    if issue.department_id:
        dept = db.get(Department, issue.department_id)
        dept_name = dept.name if dept else None

    reporter = db.get(User, issue.reported_by)
    is_privileged = bool(
        auth
        and auth.has_any_role(
            RoleName.DEPARTMENT_OFFICER,
            RoleName.MUNICIPAL_ADMIN,
            RoleName.SUPER_ADMIN,
        )
    )
    if issue.is_anonymous_public and not is_privileged and (not auth or auth.user.id != issue.reported_by):
        reporter_name = "Anonymous Citizen"
        lat = round(issue.latitude, 3) if issue.latitude is not None else None
        lng = round(issue.longitude, 3) if issue.longitude is not None else None
        address = issue.city
    else:
        reporter_name = reporter.full_name if reporter else "Citizen"
        lat = issue.latitude
        lng = issue.longitude
        address = issue.address

    return IssueOut(
        id=issue.id,
        issue_code=issue.issue_code,
        title=issue.title,
        description=issue.description,
        category_name=issue.category_name,
        subcategory_name=issue.subcategory_name,
        priority=issue.priority,
        status=issue.status,
        latitude=lat,
        longitude=lng,
        address=address,
        city=issue.city,
        state_code=issue.state_code,
        country_code=issue.country_code,
        is_anonymous_public=issue.is_anonymous_public,
        department_id=issue.department_id,
        department_name=dept_name,
        master_issue_id=issue.master_issue_id,
        reported_by_name=reporter_name,
        ai_confidence=issue.ai_confidence,
        ai_summary=issue.ai_summary,
        ai_provider_mode=issue.ai_provider_mode,
        human_review_required=issue.human_review_required,
        supporter_count=issue.supporter_count,
        sla_ack_due_at=issue.sla_ack_due_at,
        sla_resolve_due_at=issue.sla_resolve_due_at,
        acknowledged_at=issue.acknowledged_at,
        resolved_at=issue.resolved_at,
        created_at=issue.created_at,
        updated_at=issue.updated_at,
    )


@router.post("", response_model=IssueDetailOut, status_code=status.HTTP_201_CREATED)
async def create_issue(
    payload: IssueCreate,
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    # 1. Run AI Classification safely (failure never blocks civic reporting)
    ai_category = payload.category_name
    ai_subcat = payload.subcategory_name
    ai_priority = payload.priority
    ai_confidence = None
    ai_summary = None
    ai_mode = "manual"
    human_review = False
    suggested_dept_cat = None

    try:
        classifier = CivicClassifier()
        ai_res = await classifier.classify(payload.title, payload.description)
        ai_category = payload.category_name or ai_res.category
        ai_subcat = payload.subcategory_name or ai_res.subcategory
        ai_priority = payload.priority or ai_res.priority
        ai_confidence = ai_res.confidence
        ai_summary = ai_res.summary
        ai_mode = ai_res.provider_mode
        human_review = ai_res.human_review_required
        suggested_dept_cat = ai_res.suggested_department_category
    except Exception:
        ai_category = payload.category_name or "General Civic Infrastructure"
        ai_priority = payload.priority or "medium"
        ai_mode = "unavailable"
        human_review = True

    # 2. Match category record & smart department routing
    cat_obj = db.execute(select(IssueCategory).where(IssueCategory.name.ilike(ai_category))).scalar_one_or_none()
    dept, jurisdiction = route_issue_to_department(
        db,
        city=payload.city,
        category_name=ai_category,
        suggested_dept_cat=suggested_dept_cat,
    )

    # If responsible authority isn't configured or confidence is low, route to PENDING_REVIEW
    if dept is None or human_review:
        initial_status = IssueStatus.PENDING_REVIEW.value
        human_review = True
    else:
        initial_status = IssueStatus.ASSIGNED.value

    ack_due, resolve_due = compute_sla_deadlines(
        db,
        department_id=dept.id if dept else None,
        category_name=ai_category,
        priority=ai_priority,
    )

    issue_code = _generate_issue_code(db, payload.country_code, payload.state_code)
    issue = CivicIssue(
        issue_code=issue_code,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category_id=cat_obj.id if cat_obj else None,
        category_name=ai_category,
        subcategory_name=ai_subcat,
        priority=ai_priority,
        status=initial_status,
        latitude=payload.latitude,
        longitude=payload.longitude,
        address=payload.address,
        city=payload.city.strip(),
        state_code=payload.state_code.upper().strip(),
        country_code=payload.country_code.upper().strip(),
        is_anonymous_public=payload.is_anonymous_public,
        organization_id=dept.organization_id if dept else (jurisdiction.organization_id if jurisdiction else None),
        jurisdiction_id=jurisdiction.id if jurisdiction else None,
        department_id=dept.id if dept else None,
        reported_by=auth.user.id,
        ai_confidence=ai_confidence,
        ai_summary=ai_summary,
        ai_provider_mode=ai_mode,
        human_review_required=human_review,
        sla_ack_due_at=ack_due,
        sla_resolve_due_at=resolve_due,
    )
    db.add(issue)
    db.flush()

    # 3. Duplicate Detection (flags for admin review; never auto-merges silently)
    try:
        recent_candidates = db.execute(
            select(CivicIssue)
            .where(
                CivicIssue.id != issue.id,
                CivicIssue.deleted_at.is_(None),
                CivicIssue.city.ilike(issue.city),
            )
            .order_by(CivicIssue.created_at.desc())
            .limit(40)
        ).scalars().all()
        detector = DuplicateDetector()
        matches = await detector.find_duplicates(
            title=issue.title,
            description=issue.description,
            category=issue.category_name,
            latitude=issue.latitude,
            longitude=issue.longitude,
            candidates=[
                CandidateIssue(
                    id=c.id,
                    issue_code=c.issue_code,
                    title=c.title,
                    description=c.description,
                    category=c.category_name,
                    latitude=c.latitude,
                    longitude=c.longitude,
                    created_at=c.created_at,
                )
                for c in recent_candidates
            ],
        )
        for m in matches[:2]:
            db.add(
                IssueDuplicate(
                    master_issue_id=m.master_issue_id,
                    duplicate_issue_id=issue.id,
                    confidence_score=m.confidence_score,
                    similarity_breakdown_json={
                        "distance_meters": m.distance_meters,
                        "text_similarity": m.text_similarity,
                        "category_match": m.category_match,
                        "recommended_action": m.recommended_action,
                    },
                    review_status="pending_review",
                )
            )
    except Exception:
        pass

    # 4. Status history, audit ledger, and notifications
    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=None,
            new_status=IssueStatus.SUBMITTED.value,
            changed_by=auth.user.id,
            remarks="Citizen issue submitted.",
        )
    )
    if initial_status != IssueStatus.SUBMITTED.value:
        db.add(
            IssueStatusHistory(
                issue_id=issue.id,
                previous_status=IssueStatus.SUBMITTED.value,
                new_status=initial_status,
                changed_by=None,
                remarks=(
                    f"Smart routed to {dept.name}." if initial_status == IssueStatus.ASSIGNED.value
                    else "Placed in administrative review queue."
                ),
            )
        )

    record_audit_event(
        db,
        action="ISSUE_CREATED",
        entity_type="civic_issue",
        entity_id=issue.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles), "citizen"),
        organization_id=issue.organization_id,
        metadata={
            "issue_code": issue.issue_code,
            "category": issue.category_name,
            "initial_status": initial_status,
            "ai_provider_mode": ai_mode,
        },
    )
    create_notification(
        db,
        user_id=auth.user.id,
        issue_id=issue.id,
        title=f"Issue Registered: {issue.issue_code}",
        message=f"Your report '{issue.title}' is now tracked under status {initial_status}.",
        notif_type="issue_submitted",
    )
    db.commit()
    return get_issue_detail(issue.id, auth=auth, db=db)


@router.get("", response_model=PaginatedIssuesOut)
def list_issues(
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = None,
    priority: str | None = None,
    city: str | None = None,
    department_id: str | None = None,
    mine: bool = False,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    auth: AuthContext | None = Depends(get_optional_auth),
    db: Session = Depends(get_db),
):
    stmt = select(CivicIssue).where(CivicIssue.deleted_at.is_(None))
    if status_filter:
        stmt = stmt.where(CivicIssue.status == status_filter)
    if category:
        stmt = stmt.where(CivicIssue.category_name.ilike(f"%{category}%"))
    if priority:
        stmt = stmt.where(CivicIssue.priority == priority)
    if city:
        stmt = stmt.where(CivicIssue.city.ilike(f"%{city}%"))
    if department_id:
        stmt = stmt.where(CivicIssue.department_id == department_id)
    if mine:
        if not auth:
            raise HTTPException(status_code=401, detail="Authentication required for mine=true")
        stmt = stmt.where(CivicIssue.reported_by == auth.user.id)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                CivicIssue.title.ilike(pattern),
                CivicIssue.description.ilike(pattern),
                CivicIssue.issue_code.ilike(pattern),
                CivicIssue.address.ilike(pattern),
            )
        )

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = (
        db.execute(stmt.order_by(CivicIssue.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    return PaginatedIssuesOut(
        items=[serialize_issue(db, row, auth) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{issue_id}", response_model=IssueDetailOut)
def get_issue_detail(
    issue_id: str,
    auth: AuthContext | None = Depends(get_optional_auth),
    db: Session = Depends(get_db),
):
    issue = db.execute(
        select(CivicIssue).where(
            or_(CivicIssue.id == issue_id, CivicIssue.issue_code == issue_id),
            CivicIssue.deleted_at.is_(None),
        )
    ).scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail="Civic issue not found")

    base = serialize_issue(db, issue, auth)

    media_rows = db.execute(select(IssueMedia).where(IssueMedia.issue_id == issue.id)).scalars().all()
    is_privileged = bool(
        auth and auth.has_any_role(RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN)
    )
    history_stmt = select(IssueStatusHistory).where(IssueStatusHistory.issue_id == issue.id)
    if not is_privileged:
        history_stmt = history_stmt.where(IssueStatusHistory.is_internal.is_(False))
    history_rows = db.execute(history_stmt.order_by(IssueStatusHistory.created_at.asc())).scalars().all()

    wo_rows = db.execute(select(WorkOrder).where(WorkOrder.issue_id == issue.id)).scalars().all()
    ev_rows = db.execute(select(ResolutionEvidence).where(ResolutionEvidence.issue_id == issue.id)).scalars().all()
    sdgs = db.execute(select(SDGMapping).where(SDGMapping.category_name.ilike(issue.category_name))).scalars().all()
    dups = db.execute(
        select(IssueDuplicate).where(
            or_(IssueDuplicate.master_issue_id == issue.id, IssueDuplicate.duplicate_issue_id == issue.id)
        )
    ).scalars().all()

    return IssueDetailOut(
        **base.model_dump(),
        media=[
            IssueMediaOut(
                id=m.id,
                media_type=m.media_type,
                storage_key=m.storage_key,
                original_filename=m.original_filename,
                mime_type=m.mime_type,
                size_bytes=m.size_bytes,
                url=f"/api/v1/media/{m.id}",
                ai_analysis_json=m.ai_analysis_json,
                created_at=m.created_at,
            )
            for m in media_rows
        ],
        history=[
            IssueHistoryOut(
                id=h.id,
                previous_status=h.previous_status,
                new_status=h.new_status,
                changed_by=h.changed_by,
                remarks=h.remarks,
                created_at=h.created_at,
            )
            for h in history_rows
        ],
        work_orders=[
            WorkOrderOut(
                id=w.id,
                issue_id=w.issue_id,
                department_id=w.department_id,
                assigned_worker_id=w.assigned_worker_id,
                description=w.description,
                status=w.status,
                started_at=w.started_at,
                completed_at=w.completed_at,
                created_at=w.created_at,
            )
            for w in wo_rows
        ],
        evidence=[
            ResolutionEvidenceOut(
                id=e.id,
                issue_id=e.issue_id,
                work_order_id=e.work_order_id,
                submitted_by=e.submitted_by,
                media_id=e.media_id,
                evidence_type=e.evidence_type,
                notes=e.notes,
                latitude=e.latitude,
                longitude=e.longitude,
                submitted_at=e.submitted_at,
            )
            for e in ev_rows
        ],
        sdg_mappings=[
            {
                "sdg_goal": s.sdg_goal,
                "sdg_title": s.sdg_title,
                "sdg_target": s.sdg_target,
                "explanation": s.explanation,
                "confidence_score": s.confidence_score,
                "methodology": s.methodology,
            }
            for s in sdgs
        ],
        duplicate_candidates=[
            {
                "id": d.id,
                "master_issue_id": d.master_issue_id,
                "duplicate_issue_id": d.duplicate_issue_id,
                "confidence_score": d.confidence_score,
                "review_status": d.review_status,
                "similarity_breakdown": d.similarity_breakdown_json,
            }
            for d in dups
        ],
    )


@router.patch("/{issue_id}", response_model=IssueOut)
def update_issue(
    issue_id: str,
    payload: IssueUpdate,
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue or issue.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Issue not found")

    if not auth.has_any_role(RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN):
        raise HTTPException(status_code=403, detail="Only authorized department officers or administrators can modify issue status")

    if (
        RoleName.DEPARTMENT_OFFICER.value in auth.roles
        and not auth.has_any_role(RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN)
        and auth.department_ids
        and issue.department_id not in auth.department_ids
    ):
        raise HTTPException(status_code=403, detail="Issue is outside your department jurisdiction")

    if payload.status and payload.status != issue.status:
        if not validate_transition(issue.status, payload.status):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid lifecycle transition from {issue.status} to {payload.status}",
            )
        prev = issue.status
        issue.status = payload.status
        if payload.status == IssueStatus.ACKNOWLEDGED.value and not issue.acknowledged_at:
            issue.acknowledged_at = datetime.now(timezone.utc)
        if payload.status == IssueStatus.RESOLVED.value and not issue.resolved_at:
            issue.resolved_at = datetime.now(timezone.utc)
        db.add(
            IssueStatusHistory(
                issue_id=issue.id,
                previous_status=prev,
                new_status=payload.status,
                changed_by=auth.user.id,
                remarks=payload.remarks or f"Status updated to {payload.status}",
            )
        )
        record_audit_event(
            db,
            action="ISSUE_STATUS_CHANGED",
            entity_type="civic_issue",
            entity_id=issue.id,
            actor_id=auth.user.id,
            actor_role=next(iter(auth.roles)),
            metadata={"from": prev, "to": payload.status},
        )

    if payload.priority:
        issue.priority = payload.priority
    if payload.category_name:
        issue.category_name = payload.category_name
    if payload.department_id:
        dept = db.get(Department, payload.department_id)
        if not dept:
            raise HTTPException(status_code=404, detail="Target department not found")
        issue.department_id = dept.id

    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/{issue_id}/media", response_model=IssueMediaOut, status_code=status.HTTP_201_CREATED)
async def upload_issue_media(
    issue_id: str,
    file: UploadFile = File(...),
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue or issue.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Issue not found")

    mime = (file.content_type or "application/octet-stream").lower()
    if not mime.startswith(ALLOWED_MIME_PREFIXES):
        raise HTTPException(status_code=415, detail=f"Unsupported media type: {mime}")

    content = await file.read()
    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit")

    safe_ext = Path(file.filename or "upload.bin").suffix[:10]
    storage_key = f"{issue.id}/{uuid.uuid4()}{safe_ext}"
    dest = settings.upload_path / storage_key
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)

    media_type = "image" if mime.startswith("image/") else "video" if mime.startswith("video/") else "audio" if mime.startswith("audio/") else "document"
    ai_analysis = None
    analyzer = MediaAnalyzer()
    if media_type == "image":
        ai_analysis = (await analyzer.analyze_image(content, mime, file.filename or "image", issue.title)).model_dump()
    elif media_type == "audio":
        ai_analysis = (await analyzer.transcribe_audio(content, file.filename or "audio")).model_dump()

    media = IssueMedia(
        issue_id=issue.id,
        media_type=media_type,
        storage_key=storage_key,
        original_filename=file.filename or "attachment",
        mime_type=mime,
        size_bytes=len(content),
        ai_analysis_json=ai_analysis,
        uploaded_by=auth.user.id,
    )
    db.add(media)
    record_audit_event(
        db,
        action="MEDIA_UPLOADED",
        entity_type="issue_media",
        entity_id=issue.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles), "citizen"),
        metadata={"media_type": media_type, "size_bytes": len(content)},
    )
    db.commit()
    db.refresh(media)
    return IssueMediaOut(
        id=media.id,
        media_type=media.media_type,
        storage_key=media.storage_key,
        original_filename=media.original_filename,
        mime_type=media.mime_type,
        size_bytes=media.size_bytes,
        url=f"/api/v1/media/{media.id}",
        ai_analysis_json=media.ai_analysis_json,
        created_at=media.created_at,
    )


@router.get("/{issue_id}/history", response_model=list[IssueHistoryOut])
def get_issue_history(issue_id: str, db: Session = Depends(get_db)):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    rows = db.execute(
        select(IssueStatusHistory)
        .where(IssueStatusHistory.issue_id == issue.id, IssueStatusHistory.is_internal.is_(False))
        .order_by(IssueStatusHistory.created_at.asc())
    ).scalars().all()
    return [
        IssueHistoryOut(
            id=h.id,
            previous_status=h.previous_status,
            new_status=h.new_status,
            changed_by=h.changed_by,
            remarks=h.remarks,
            created_at=h.created_at,
        )
        for h in rows
    ]


@router.post("/{issue_id}/support")
def support_issue(
    issue_id: str,
    payload: SupportRequest,
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue or issue.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Issue not found")

    existing = db.execute(
        select(IssueSupporter).where(IssueSupporter.issue_id == issue.id, IssueSupporter.user_id == auth.user.id)
    ).scalar_one_or_none()
    if existing:
        existing.is_following = payload.follow
        existing.is_supporting = payload.support
    else:
        db.add(
            IssueSupporter(
                issue_id=issue.id,
                user_id=auth.user.id,
                is_following=payload.follow,
                is_supporting=payload.support,
            )
        )
        if payload.support:
            issue.supporter_count += 1

    db.commit()
    return {"issue_id": issue.id, "supporter_count": issue.supporter_count, "supporting": payload.support, "following": payload.follow}


@router.post("/{issue_id}/reopen", response_model=IssueOut)
def reopen_issue(
    issue_id: str,
    payload: ReopenRequest,
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue or issue.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Issue not found")

    if issue.reported_by != auth.user.id and not auth.has_any_role(RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN):
        raise HTTPException(status_code=403, detail="Only the reporting citizen or an administrator can reopen this issue")

    if not validate_transition(issue.status, IssueStatus.REOPENED.value):
        raise HTTPException(status_code=422, detail=f"Cannot reopen issue from status {issue.status}")

    prev = issue.status
    issue.status = IssueStatus.REOPENED.value
    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=prev,
            new_status=IssueStatus.REOPENED.value,
            changed_by=auth.user.id,
            remarks=f"Reopened: {payload.reason}",
        )
    )
    record_audit_event(
        db,
        action="ISSUE_REOPENED",
        entity_type="civic_issue",
        entity_id=issue.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles), "citizen"),
        metadata={"previous_status": prev, "reason": payload.reason},
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/{issue_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    issue_id: str,
    payload: FeedbackCreate,
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    fb = CitizenFeedback(
        issue_id=issue.id,
        user_id=auth.user.id,
        rating=payload.rating,
        comments=payload.comments,
    )
    db.add(fb)
    db.commit()
    return {"status": "feedback_recorded", "rating": payload.rating}

