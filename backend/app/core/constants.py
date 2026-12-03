"""Domain constants, RBAC roles, and controlled Issue Lifecycle State Machine."""

from enum import Enum


class RoleName(str, Enum):
    CITIZEN = "citizen"
    DEPARTMENT_OFFICER = "department_officer"
    FIELD_WORKER = "field_worker"
    MUNICIPAL_ADMIN = "municipal_admin"
    NGO_OBSERVER = "ngo_observer"
    RESEARCHER = "researcher"
    SUPER_ADMIN = "super_admin"


class IssueStatus(str, Enum):
    SUBMITTED = "SUBMITTED"
    AI_PROCESSING = "AI_PROCESSING"
    PENDING_REVIEW = "PENDING_REVIEW"
    VERIFIED = "VERIFIED"
    ASSIGNED = "ASSIGNED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLUTION_SUBMITTED = "RESOLUTION_SUBMITTED"
    AWAITING_CITIZEN_VERIFICATION = "AWAITING_CITIZEN_VERIFICATION"
    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"
    DUPLICATE = "DUPLICATE"
    NEEDS_INFORMATION = "NEEDS_INFORMATION"
    ESCALATED = "ESCALATED"
    DISPUTED = "DISPUTED"
    REOPENED = "REOPENED"
    CLOSED = "CLOSED"


class IssuePriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# Strict controlled transitions: an issue cannot jump from SUBMITTED directly to RESOLVED.
ALLOWED_TRANSITIONS: dict[IssueStatus, set[IssueStatus]] = {
    IssueStatus.SUBMITTED: {
        IssueStatus.AI_PROCESSING,
        IssueStatus.PENDING_REVIEW,
        IssueStatus.VERIFIED,
        IssueStatus.ASSIGNED,
        IssueStatus.DUPLICATE,
        IssueStatus.REJECTED,
        IssueStatus.NEEDS_INFORMATION,
    },
    IssueStatus.AI_PROCESSING: {
        IssueStatus.PENDING_REVIEW,
        IssueStatus.VERIFIED,
        IssueStatus.ASSIGNED,
        IssueStatus.DUPLICATE,
    },
    IssueStatus.PENDING_REVIEW: {
        IssueStatus.VERIFIED,
        IssueStatus.ASSIGNED,
        IssueStatus.DUPLICATE,
        IssueStatus.REJECTED,
        IssueStatus.NEEDS_INFORMATION,
        IssueStatus.ESCALATED,
    },
    IssueStatus.VERIFIED: {
        IssueStatus.ASSIGNED,
        IssueStatus.DUPLICATE,
        IssueStatus.REJECTED,
        IssueStatus.ESCALATED,
    },
    IssueStatus.NEEDS_INFORMATION: {
        IssueStatus.PENDING_REVIEW,
        IssueStatus.ASSIGNED,
        IssueStatus.REJECTED,
        IssueStatus.CLOSED,
    },
    IssueStatus.ASSIGNED: {
        IssueStatus.ACKNOWLEDGED,
        IssueStatus.IN_PROGRESS,
        IssueStatus.ESCALATED,
        IssueStatus.NEEDS_INFORMATION,
        IssueStatus.DUPLICATE,
        IssueStatus.REJECTED,
    },
    IssueStatus.ACKNOWLEDGED: {
        IssueStatus.IN_PROGRESS,
        IssueStatus.ESCALATED,
        IssueStatus.NEEDS_INFORMATION,
    },
    IssueStatus.IN_PROGRESS: {
        IssueStatus.RESOLUTION_SUBMITTED,
        IssueStatus.AWAITING_CITIZEN_VERIFICATION,
        IssueStatus.ESCALATED,
        IssueStatus.NEEDS_INFORMATION,
    },
    IssueStatus.RESOLUTION_SUBMITTED: {
        IssueStatus.AWAITING_CITIZEN_VERIFICATION,
        IssueStatus.DISPUTED,
        IssueStatus.ESCALATED,
    },
    IssueStatus.AWAITING_CITIZEN_VERIFICATION: {
        IssueStatus.RESOLVED,
        IssueStatus.DISPUTED,
        IssueStatus.REOPENED,
        IssueStatus.ESCALATED,
        IssueStatus.CLOSED,
    },
    IssueStatus.DISPUTED: {
        IssueStatus.REOPENED,
        IssueStatus.IN_PROGRESS,
        IssueStatus.ESCALATED,
        IssueStatus.AWAITING_CITIZEN_VERIFICATION,
    },
    IssueStatus.REOPENED: {
        IssueStatus.ASSIGNED,
        IssueStatus.ACKNOWLEDGED,
        IssueStatus.IN_PROGRESS,
        IssueStatus.ESCALATED,
    },
    IssueStatus.ESCALATED: {
        IssueStatus.ASSIGNED,
        IssueStatus.ACKNOWLEDGED,
        IssueStatus.IN_PROGRESS,
        IssueStatus.AWAITING_CITIZEN_VERIFICATION,
        IssueStatus.RESOLVED,
        IssueStatus.CLOSED,
    },
    IssueStatus.RESOLVED: {
        IssueStatus.REOPENED,
        IssueStatus.CLOSED,
    },
    IssueStatus.DUPLICATE: {
        IssueStatus.CLOSED,
        IssueStatus.PENDING_REVIEW,
    },
    IssueStatus.REJECTED: {
        IssueStatus.CLOSED,
        IssueStatus.REOPENED,
    },
    IssueStatus.CLOSED: {
        IssueStatus.REOPENED,
    },
}


def validate_transition(current: str, target: str) -> bool:
    try:
        curr_enum = IssueStatus(current)
        targ_enum = IssueStatus(target)
    except ValueError:
        return False
    if curr_enum == targ_enum:
        return True
    return targ_enum in ALLOWED_TRANSITIONS.get(curr_enum, set())

