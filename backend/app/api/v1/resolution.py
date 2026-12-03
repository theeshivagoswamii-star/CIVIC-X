"""Resolution Verification Engine, Work Orders, Evidence, Verification, and Escalation endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.constants import IssueStatus, RoleName, validate_transition
from ...core.database import get_db
from ...models import (
    CitizenVerification,
    CivicIssue,
    Department,
    IssueAssignment,
    IssueStatusHistory,
    ResolutionEvidence,
    User,
    UserRole,
    WorkOrder,
)
from ...schemas import (
    EvidenceCreate,
    IssueAssignRequest,
    IssueOut,
    ResolutionEvidenceOut,
    StatusActionRequest,
    VerificationRequest,
    WorkOrderCreate,
    WorkOrderOut,
)
from ...services.audit_service import record_audit_event
from ...services.notification_service import create_notification
from ..deps import AuthContext, get_current_auth, require_roles
from .issues import serialize_issue

router = APIRouter(tags=["Resolution & Work Orders"])


def _transition(
    db: Session,
    issue: CivicIssue,
    target: IssueStatus,
    actor_id: str,
    actor_role: str,
    remarks: str,
) -> None:
    if not validate_transition(issue.status, target.value):
        raise HTTPException(
            status_code=422,
            detail=f"Transition from {issue.status} to {target.value} is not permitted.",
        )
    prev = issue.status
    issue.status = target.value
    now = datetime.now(timezone.utc)
    if target == IssueStatus.ACKNOWLEDGED and not issue.acknowledged_at:
        issue.acknowledged_at = now
    if target == IssueStatus.RESOLVED and not issue.resolved_at:
        issue.resolved_at = now

    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=prev,
            new_status=target.value,
            changed_by=actor_id,
            remarks=remarks,
        )
    )
    record_audit_event(
        db,
        action=f"ISSUE_{target.value}",
        entity_type="civic_issue",
        entity_id=issue.id,
        actor_id=actor_id,
        actor_role=actor_role,
        organization_id=issue.organization_id,
        metadata={"previous_status": prev, "new_status": target.value, "remarks": remarks},
    )


@router.post("/issues/{issue_id}/assign", response_model=IssueOut)
def assign_issue(
    issue_id: str,
    payload: IssueAssignRequest,
    auth: AuthContext = Depends(require_roles(RoleName.MUNICIPAL_ADMIN, RoleName.DEPARTMENT_OFFICER)),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue or issue.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Issue not found")

    dept = db.get(Department, payload.department_id)
    if not dept or not dept.is_active:
        raise HTTPException(status_code=404, detail="Authorized active department not found")

    issue.department_id = dept.id
    issue.organization_id = dept.organization_id
    issue.human_review_required = False

    _transition(
        db,
        issue,
        IssueStatus.ASSIGNED,
        auth.user.id,
        next(iter(auth.roles)),
        payload.remarks or f"Assigned to {dept.name}",
    )
    db.add(
        IssueAssignment(
            issue_id=issue.id,
            department_id=dept.id,
            assigned_to=payload.assigned_to,
            assigned_by=auth.user.id,
        )
    )
    create_notification(
        db,
        user_id=issue.reported_by,
        issue_id=issue.id,
        title=f"Department Assigned: {issue.issue_code}",
        message=f"Your issue has been assigned to {dept.name}.",
        notif_type="department_assigned",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/issues/{issue_id}/acknowledge", response_model=IssueOut)
def acknowledge_issue(
    issue_id: str,
    payload: StatusActionRequest = StatusActionRequest(),
    auth: AuthContext = Depends(require_roles(RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue or issue.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Issue not found")
    _transition(
        db,
        issue,
        IssueStatus.ACKNOWLEDGED,
        auth.user.id,
        next(iter(auth.roles)),
        payload.remarks or "Department officer acknowledged issue.",
    )
    create_notification(
        db,
        user_id=issue.reported_by,
        issue_id=issue.id,
        title=f"Issue Acknowledged: {issue.issue_code}",
        message="The responsible department has acknowledged your report and is preparing a work order.",
        notif_type="issue_acknowledged",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/issues/{issue_id}/request-info", response_model=IssueOut)
def request_information(
    issue_id: str,
    payload: StatusActionRequest,
    auth: AuthContext = Depends(require_roles(RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    _transition(
        db,
        issue,
        IssueStatus.NEEDS_INFORMATION,
        auth.user.id,
        next(iter(auth.roles)),
        payload.remarks or "Additional location or photo details requested from reporter.",
    )
    create_notification(
        db,
        user_id=issue.reported_by,
        issue_id=issue.id,
        title=f"Information Requested: {issue.issue_code}",
        message=payload.remarks or "Please provide additional details for your civic report.",
        notif_type="needs_information",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/issues/{issue_id}/escalate", response_model=IssueOut)
def escalate_issue(
    issue_id: str,
    payload: StatusActionRequest = StatusActionRequest(),
    auth: AuthContext = Depends(require_roles(RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    _transition(
        db,
        issue,
        IssueStatus.ESCALATED,
        auth.user.id,
        next(iter(auth.roles)),
        payload.remarks or "Escalated for supervisory municipal intervention.",
    )
    create_notification(
        db,
        user_id=issue.reported_by,
        issue_id=issue.id,
        title=f"Issue Escalated: {issue.issue_code}",
        message="Your issue has been escalated to municipal oversight.",
        notif_type="issue_escalated",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/issues/{issue_id}/work-orders", response_model=WorkOrderOut, status_code=status.HTTP_201_CREATED)
def create_work_order(
    issue_id: str,
    payload: WorkOrderCreate,
    auth: AuthContext = Depends(require_roles(RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    if not issue.department_id:
        raise HTTPException(status_code=422, detail="Assign issue to a department before issuing a work order")

    worker = db.get(User, payload.assigned_worker_id)
    if not worker:
        raise HTTPException(status_code=404, detail="Field worker not found")

    wo = WorkOrder(
        issue_id=issue.id,
        department_id=issue.department_id,
        assigned_worker_id=worker.id,
        assigned_by=auth.user.id,
        description=payload.description,
        status="assigned",
    )
    db.add(wo)
    record_audit_event(
        db,
        action="WORK_ORDER_CREATED",
        entity_type="work_order",
        entity_id=issue.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles)),
        metadata={"worker_id": worker.id},
    )
    create_notification(
        db,
        user_id=worker.id,
        issue_id=issue.id,
        title=f"New Work Order: {issue.issue_code}",
        message=payload.description,
        notif_type="work_order_assigned",
    )
    db.commit()
    db.refresh(wo)
    return WorkOrderOut(
        id=wo.id,
        issue_id=wo.issue_id,
        department_id=wo.department_id,
        assigned_worker_id=wo.assigned_worker_id,
        description=wo.description,
        status=wo.status,
        started_at=wo.started_at,
        completed_at=wo.completed_at,
        created_at=wo.created_at,
    )


@router.get("/work-orders", response_model=list[WorkOrderOut])
def list_work_orders(
    auth: AuthContext = Depends(
        require_roles(RoleName.FIELD_WORKER, RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)
    ),
    db: Session = Depends(get_db),
):
    stmt = select(WorkOrder)
    if RoleName.FIELD_WORKER.value in auth.roles and not auth.has_any_role(
        RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN
    ):
        stmt = stmt.where(WorkOrder.assigned_worker_id == auth.user.id)
    rows = db.execute(stmt.order_by(WorkOrder.created_at.desc())).scalars().all()
    return [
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
        for w in rows
    ]


@router.post("/issues/{issue_id}/start-work", response_model=IssueOut)
def start_work(
    issue_id: str,
    payload: StatusActionRequest = StatusActionRequest(),
    auth: AuthContext = Depends(
        require_roles(RoleName.FIELD_WORKER, RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)
    ),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    _transition(
        db,
        issue,
        IssueStatus.IN_PROGRESS,
        auth.user.id,
        next(iter(auth.roles)),
        payload.remarks or "Field team started work on site.",
    )
    wos = db.execute(select(WorkOrder).where(WorkOrder.issue_id == issue.id)).scalars().all()
    now = datetime.now(timezone.utc)
    for w in wos:
        if w.status == "assigned":
            w.status = "in_progress"
            w.started_at = now

    create_notification(
        db,
        user_id=issue.reported_by,
        issue_id=issue.id,
        title=f"Field Work Started: {issue.issue_code}",
        message="Field personnel have commenced repair work at the site.",
        notif_type="work_started",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/issues/{issue_id}/evidence", response_model=ResolutionEvidenceOut, status_code=status.HTTP_201_CREATED)
def submit_evidence(
    issue_id: str,
    payload: EvidenceCreate,
    auth: AuthContext = Depends(
        require_roles(RoleName.FIELD_WORKER, RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)
    ),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    wo = db.execute(select(WorkOrder).where(WorkOrder.issue_id == issue.id).order_by(WorkOrder.created_at.desc()).limit(1)).scalar_one_or_none()
    ev = ResolutionEvidence(
        issue_id=issue.id,
        work_order_id=wo.id if wo else None,
        submitted_by=auth.user.id,
        media_id=payload.media_id,
        evidence_type=payload.evidence_type,
        notes=payload.notes,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )
    db.add(ev)
    record_audit_event(
        db,
        action="RESOLUTION_EVIDENCE_ADDED",
        entity_type="resolution_evidence",
        entity_id=issue.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles)),
        metadata={"evidence_type": payload.evidence_type},
    )
    db.commit()
    db.refresh(ev)
    return ResolutionEvidenceOut(
        id=ev.id,
        issue_id=ev.issue_id,
        work_order_id=ev.work_order_id,
        submitted_by=ev.submitted_by,
        media_id=ev.media_id,
        evidence_type=ev.evidence_type,
        notes=ev.notes,
        latitude=ev.latitude,
        longitude=ev.longitude,
        submitted_at=ev.submitted_at,
    )


@router.post("/issues/{issue_id}/submit-resolution", response_model=IssueOut)
def submit_resolution(
    issue_id: str,
    payload: StatusActionRequest = StatusActionRequest(),
    auth: AuthContext = Depends(
        require_roles(RoleName.FIELD_WORKER, RoleName.DEPARTMENT_OFFICER, RoleName.MUNICIPAL_ADMIN)
    ),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    ev_count = db.execute(select(ResolutionEvidence).where(ResolutionEvidence.issue_id == issue.id)).scalars().all()
    if not ev_count:
        raise HTTPException(
            status_code=422,
            detail="Resolution evidence (timestamped photo/notes) must be submitted before requesting citizen verification.",
        )

    if issue.status == IssueStatus.IN_PROGRESS.value:
        _transition(
            db,
            issue,
            IssueStatus.RESOLUTION_SUBMITTED,
            auth.user.id,
            next(iter(auth.roles)),
            payload.remarks or "Completion evidence submitted.",
        )
    _transition(
        db,
        issue,
        IssueStatus.AWAITING_CITIZEN_VERIFICATION,
        auth.user.id,
        next(iter(auth.roles)),
        "Awaiting citizen resolution confirmation.",
    )

    wos = db.execute(select(WorkOrder).where(WorkOrder.issue_id == issue.id)).scalars().all()
    now = datetime.now(timezone.utc)
    for w in wos:
        if w.status != "completed":
            w.status = "completed"
            w.completed_at = now

    create_notification(
        db,
        user_id=issue.reported_by,
        issue_id=issue.id,
        title=f"Verification Requested: {issue.issue_code}",
        message="Department submitted resolution evidence. Please confirm or dispute the fix.",
        notif_type="verification_requested",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/issues/{issue_id}/verify", response_model=IssueOut)
def verify_resolution(
    issue_id: str,
    payload: VerificationRequest = VerificationRequest(),
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    if issue.reported_by != auth.user.id and not auth.has_any_role(RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN):
        raise HTTPException(status_code=403, detail="Only the reporting citizen or municipal admin can verify resolution")

    db.add(
        CitizenVerification(
            issue_id=issue.id,
            citizen_id=auth.user.id,
            verification_status="confirmed",
            feedback=payload.feedback,
        )
    )
    _transition(
        db,
        issue,
        IssueStatus.RESOLVED,
        auth.user.id,
        next(iter(auth.roles), "citizen"),
        payload.feedback or "Citizen confirmed resolution.",
    )
    create_notification(
        db,
        user_id=issue.reported_by,
        issue_id=issue.id,
        title=f"Issue Resolved: {issue.issue_code}",
        message="Resolution verified and recorded on the Civic Transparency Ledger.",
        notif_type="issue_resolved",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)


@router.post("/issues/{issue_id}/dispute", response_model=IssueOut)
def dispute_resolution(
    issue_id: str,
    payload: VerificationRequest,
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    issue = db.get(CivicIssue, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    if issue.reported_by != auth.user.id and not auth.has_any_role(RoleName.MUNICIPAL_ADMIN, RoleName.SUPER_ADMIN):
        raise HTTPException(status_code=403, detail="Only the reporting citizen or municipal admin can dispute resolution")

    db.add(
        CitizenVerification(
            issue_id=issue.id,
            citizen_id=auth.user.id,
            verification_status="disputed",
            feedback=payload.feedback,
        )
    )
    _transition(
        db,
        issue,
        IssueStatus.DISPUTED,
        auth.user.id,
        next(iter(auth.roles), "citizen"),
        payload.feedback or "Citizen disputed reported resolution.",
    )
    db.commit()
    db.refresh(issue)
    return serialize_issue(db, issue, auth)

