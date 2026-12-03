"""Tamper-evident Civic Transparency Ledger using append-only SHA-256 hash chaining."""

from __future__ import annotations

import hashlib
import json
from typing import Any
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import AuditLog


GENESIS_HASH = "0" * 64


def _compute_record_hash(
    sequence_number: int,
    actor_id: str | None,
    action: str,
    entity_type: str,
    entity_id: str,
    metadata: dict[str, Any] | None,
    previous_hash: str,
) -> str:
    payload = json.dumps(
        {
            "seq": sequence_number,
            "actor_id": actor_id or "system",
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "metadata": metadata or {},
            "previous_hash": previous_hash,
        },
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    actor_id: str | None = None,
    actor_role: str = "system",
    organization_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    last_entry = db.execute(select(AuditLog).order_by(desc(AuditLog.sequence_number)).limit(1)).scalar_one_or_none()
    next_seq = (last_entry.sequence_number + 1) if last_entry else 1
    prev_hash = last_entry.record_hash if last_entry else GENESIS_HASH
    rec_hash = _compute_record_hash(next_seq, actor_id, action, entity_type, entity_id, metadata, prev_hash)

    entry = AuditLog(
        sequence_number=next_seq,
        actor_id=actor_id,
        actor_role=actor_role,
        organization_id=organization_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_json=metadata or {},
        previous_hash=prev_hash,
        record_hash=rec_hash,
    )
    db.add(entry)
    db.flush()
    return entry


def verify_audit_chain(db: Session) -> dict[str, Any]:
    rows = db.execute(select(AuditLog).order_by(AuditLog.sequence_number.asc())).scalars().all()
    prev_hash = GENESIS_HASH
    for row in rows:
        expected = _compute_record_hash(
            row.sequence_number,
            row.actor_id,
            row.action,
            row.entity_type,
            row.entity_id,
            row.metadata_json,
            prev_hash,
        )
        if row.previous_hash != prev_hash or row.record_hash != expected:
            return {
                "valid": False,
                "checked_records": row.sequence_number,
                "broken_at_sequence": row.sequence_number,
            }
        prev_hash = row.record_hash
    return {
        "valid": True,
        "checked_records": len(rows),
        "latest_hash": prev_hash,
    }

