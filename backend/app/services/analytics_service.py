"""Real database-backed analytics, Department Performance Index (DPI), SDG distribution, and Risk Intelligence."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.risk_analysis.predictor import CivicRiskAnalyzer, HistoricalIssuePoint

from ..models import (
    CitizenFeedback,
    CitizenVerification,
    CivicIssue,
    Department,
    Organization,
    SDGMapping,
)


DPI_FORMULA_DOC = {
    "version": "1.0",
    "description": (
        "Department Performance Index (0-100) weighted across verified resolution rate (35%), "
        "SLA adherence / overdue control (25%), low reopen/dispute rate (20%), "
        "citizen satisfaction (10%), and severity-adjusted response speed (10%). "
        "Low complaint volume alone never inflates a score."
    ),
    "weights": {
        "verified_resolution_rate": 0.35,
        "sla_adherence_rate": 0.25,
        "low_reopen_rate": 0.20,
        "citizen_satisfaction": 0.10,
        "response_speed_score": 0.10,
    },
}


def _ensure_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def get_platform_analytics(db: Session) -> dict[str, Any]:
    issues = db.execute(select(CivicIssue).where(CivicIssue.deleted_at.is_(None))).scalars().all()
    now = datetime.now(timezone.utc)

    total = len(issues)
    resolved_statuses = {"RESOLVED", "CLOSED"}
    resolved = [i for i in issues if i.status in resolved_statuses]
    pending = [i for i in issues if i.status not in resolved_statuses and i.status not in {"REJECTED", "DUPLICATE"}]
    overdue = [
        i
        for i in pending
        if i.sla_resolve_due_at is not None and _ensure_aware(i.sla_resolve_due_at) < now
    ]
    disputed_or_reopened = [i for i in issues if i.status in {"DISPUTED", "REOPENED"}]

    verifications = db.execute(select(CitizenVerification)).scalars().all()
    confirmed_verifications = sum(1 for v in verifications if v.verification_status == "confirmed")
    verified_resolution_pct = (
        round((confirmed_verifications / len(verifications)) * 100, 1)
        if verifications
        else (round((len(resolved) / total) * 100, 1) if total else 0.0)
    )

    ack_hours_list = []
    res_hours_list = []
    for i in issues:
        created = _ensure_aware(i.created_at)
        ack = _ensure_aware(i.acknowledged_at)
        res = _ensure_aware(i.resolved_at)
        if created and ack:
            ack_hours_list.append(max(0.0, (ack - created).total_seconds() / 3600.0))
        if created and res:
            res_hours_list.append(max(0.0, (res - created).total_seconds() / 3600.0))

    avg_ack_hours = round(sum(ack_hours_list) / len(ack_hours_list), 1) if ack_hours_list else 0.0
    avg_res_hours = round(sum(res_hours_list) / len(res_hours_list), 1) if res_hours_list else 0.0

    feedbacks = db.execute(select(CitizenFeedback)).scalars().all()
    avg_rating = round(sum(f.rating for f in feedbacks) / len(feedbacks), 2) if feedbacks else 0.0

    status_counts = dict(Counter(i.status for i in issues))
    priority_counts = dict(Counter(i.priority for i in issues))

    # Daily/monthly trend grouped by YYYY-MM-DD
    trend_map: dict[str, dict[str, int]] = defaultdict(lambda: {"reported": 0, "resolved": 0})
    for i in issues:
        day = _ensure_aware(i.created_at).strftime("%Y-%m-%d")
        trend_map[day]["reported"] += 1
        if i.resolved_at:
            rday = _ensure_aware(i.resolved_at).strftime("%Y-%m-%d")
            trend_map[rday]["resolved"] += 1
    trends = [{"date": d, **trend_map[d]} for d in sorted(trend_map.keys())]

    return {
        "total_issues": total,
        "resolved_issues": len(resolved),
        "pending_issues": len(pending),
        "overdue_issues": len(overdue),
        "disputed_or_reopened": len(disputed_or_reopened),
        "verified_resolution_pct": verified_resolution_pct,
        "avg_acknowledgement_hours": avg_ack_hours,
        "avg_resolution_hours": avg_res_hours,
        "citizen_satisfaction_avg": avg_rating,
        "status_distribution": status_counts,
        "priority_distribution": priority_counts,
        "trends": trends,
        "data_source": "live_database",
    }


def get_department_analytics(db: Session) -> dict[str, Any]:
    depts = db.execute(select(Department).where(Department.is_active.is_(True))).scalars().all()
    issues = db.execute(select(CivicIssue).where(CivicIssue.deleted_at.is_(None))).scalars().all()
    feedbacks = db.execute(select(CitizenFeedback)).scalars().all()
    verifications = db.execute(select(CitizenVerification)).scalars().all()
    now = datetime.now(timezone.utc)

    issue_feedback: dict[str, list[int]] = defaultdict(list)
    for f in feedbacks:
        issue_feedback[f.issue_id].append(f.rating)

    issue_verified: dict[str, str] = {}
    for v in verifications:
        issue_verified[v.issue_id] = v.verification_status

    sev_weight = {"low": 1.0, "medium": 1.3, "high": 1.7, "critical": 2.2}
    rows = []

    for dept in depts:
        d_issues = [i for i in issues if i.department_id == dept.id]
        total = len(d_issues)
        resolved = [i for i in d_issues if i.status in {"RESOLVED", "CLOSED"}]
        pending = [i for i in d_issues if i.status not in {"RESOLVED", "CLOSED", "REJECTED", "DUPLICATE"}]
        overdue = [
            i for i in pending if i.sla_resolve_due_at and _ensure_aware(i.sla_resolve_due_at) < now
        ]
        reopened = [i for i in d_issues if i.status in {"REOPENED", "DISPUTED"}]

        ack_hours = []
        res_hours = []
        ratings = []
        verified_count = 0
        for i in d_issues:
            c_dt = _ensure_aware(i.created_at)
            a_dt = _ensure_aware(i.acknowledged_at)
            r_dt = _ensure_aware(i.resolved_at)
            if c_dt and a_dt:
                ack_hours.append(max(0.0, (a_dt - c_dt).total_seconds() / 3600.0))
            if c_dt and r_dt:
                res_hours.append(max(0.0, (r_dt - c_dt).total_seconds() / 3600.0))
            if i.id in issue_feedback:
                ratings.extend(issue_feedback[i.id])
            if issue_verified.get(i.id) == "confirmed" or i.status in {"RESOLVED", "CLOSED"}:
                verified_count += 1

        avg_ack = round(sum(ack_hours) / len(ack_hours), 1) if ack_hours else 0.0
        avg_res = round(sum(res_hours) / len(res_hours), 1) if res_hours else 0.0
        avg_sat = round(sum(ratings) / len(ratings), 2) if ratings else 4.0

        if total == 0:
            dpi = None
            status_note = "Insufficient caseload for DPI scoring"
        else:
            ver_rate = verified_count / total
            sla_adherence = max(0.0, 1.0 - (len(overdue) / max(1, total)))
            reopen_rate = len(reopened) / total
            low_reopen = max(0.0, 1.0 - reopen_rate * 2.0)
            sat_norm = min(1.0, avg_sat / 5.0)
            speed_score = max(0.0, min(1.0, 1.0 - (avg_res / 120.0))) if res_hours else 0.5
            # Complexity adjustment prevents small trivial queues from ranking unfairly over high-severity workloads
            avg_sev = sum(sev_weight.get(i.priority, 1.3) for i in d_issues) / total
            volume_confidence = min(1.0, total / 3.0)
            raw_dpi = (
                0.35 * ver_rate
                + 0.25 * sla_adherence
                + 0.20 * low_reopen
                + 0.10 * sat_norm
                + 0.10 * speed_score
            ) * 100.0
            dpi = round(raw_dpi * (0.85 + 0.15 * volume_confidence) * min(1.05, 0.95 + 0.05 * avg_sev), 1)
            dpi = min(100.0, dpi)
            status_note = f"Severity-weighted across {total} cases"

        rows.append(
            {
                "department_id": dept.id,
                "department_name": dept.name,
                "department_code": dept.code,
                "category": dept.category,
                "total_assigned": total,
                "resolved_count": len(resolved),
                "pending_count": len(pending),
                "overdue_count": len(overdue),
                "reopened_pct": round((len(reopened) / total) * 100, 1) if total else 0.0,
                "verified_resolution_pct": round((verified_count / total) * 100, 1) if total else 0.0,
                "avg_ack_hours": avg_ack,
                "avg_resolution_hours": avg_res,
                "citizen_satisfaction": avg_sat if ratings else None,
                "dpi_score": dpi,
                "score_note": status_note,
            }
        )

    rows.sort(key=lambda r: (r["dpi_score"] is not None, r["dpi_score"] or 0.0), reverse=True)
    return {"formula": DPI_FORMULA_DOC, "departments": rows}


def get_city_analytics(db: Session) -> dict[str, Any]:
    issues = db.execute(select(CivicIssue).where(CivicIssue.deleted_at.is_(None))).scalars().all()
    orgs = db.execute(select(Organization)).scalars().all()
    city_map: dict[tuple[str, str, str], dict[str, Any]] = {}

    for i in issues:
        key = (i.country_code, i.state_code, i.city)
        if key not in city_map:
            city_map[key] = {
                "country_code": i.country_code,
                "state_code": i.state_code,
                "city": i.city,
                "total_issues": 0,
                "resolved_issues": 0,
                "pending_issues": 0,
                "critical_issues": 0,
                "lat_sum": 0.0,
                "lng_sum": 0.0,
                "geo_count": 0,
            }
        entry = city_map[key]
        entry["total_issues"] += 1
        if i.status in {"RESOLVED", "CLOSED"}:
            entry["resolved_issues"] += 1
        elif i.status not in {"REJECTED", "DUPLICATE"}:
            entry["pending_issues"] += 1
        if i.priority in {"high", "critical"}:
            entry["critical_issues"] += 1
        if i.latitude is not None and i.longitude is not None:
            entry["lat_sum"] += i.latitude
            entry["lng_sum"] += i.longitude
            entry["geo_count"] += 1

    cities = []
    for entry in city_map.values():
        gc = entry.pop("geo_count")
        lat_s = entry.pop("lat_sum")
        lng_s = entry.pop("lng_sum")
        entry["center_lat"] = round(lat_s / gc, 5) if gc else None
        entry["center_lng"] = round(lng_s / gc, 5) if gc else None
        entry["resolution_rate_pct"] = (
            round((entry["resolved_issues"] / entry["total_issues"]) * 100, 1) if entry["total_issues"] else 0.0
        )
        cities.append(entry)

    heatmap_points = [
        {
            "issue_code": i.issue_code,
            "title": i.title,
            "category": i.category_name,
            "priority": i.priority,
            "status": i.status,
            "city": i.city,
            "latitude": round(i.latitude, 4) if i.is_anonymous_public and i.latitude else i.latitude,
            "longitude": round(i.longitude, 4) if i.is_anonymous_public and i.longitude else i.longitude,
        }
        for i in issues
        if i.latitude is not None and i.longitude is not None
    ]

    return {
        "cities": sorted(cities, key=lambda c: c["total_issues"], reverse=True),
        "organizations_count": len(orgs),
        "heatmap_points": heatmap_points,
    }


def get_category_analytics(db: Session) -> list[dict[str, Any]]:
    issues = db.execute(select(CivicIssue).where(CivicIssue.deleted_at.is_(None))).scalars().all()
    buckets: dict[str, list[CivicIssue]] = defaultdict(list)
    for i in issues:
        buckets[i.category_name].append(i)

    results = []
    for cat, items in buckets.items():
        resolved = sum(1 for x in items if x.status in {"RESOLVED", "CLOSED"})
        open_cnt = sum(1 for x in items if x.status not in {"RESOLVED", "CLOSED", "REJECTED", "DUPLICATE"})
        results.append(
            {
                "category": cat,
                "total": len(items),
                "resolved": resolved,
                "open": open_cnt,
                "resolution_rate_pct": round((resolved / len(items)) * 100, 1) if items else 0.0,
            }
        )
    results.sort(key=lambda r: r["total"], reverse=True)
    return results


def get_sdg_analytics(db: Session) -> dict[str, Any]:
    mappings = db.execute(select(SDGMapping)).scalars().all()
    issues = db.execute(select(CivicIssue).where(CivicIssue.deleted_at.is_(None))).scalars().all()

    cat_to_sdgs: dict[str, list[SDGMapping]] = defaultdict(list)
    for m in mappings:
        cat_to_sdgs[m.category_name.lower()].append(m)

    goal_stats: dict[str, dict[str, Any]] = {}
    for issue in issues:
        matched = cat_to_sdgs.get(issue.category_name.lower(), [])
        for m in matched:
            if m.sdg_goal not in goal_stats:
                goal_stats[m.sdg_goal] = {
                    "sdg_goal": m.sdg_goal,
                    "sdg_title": m.sdg_title,
                    "targets": set(),
                    "issue_count": 0,
                    "resolved_count": 0,
                    "cities": set(),
                    "methodology": m.methodology,
                    "avg_confidence": m.confidence_score,
                }
            g = goal_stats[m.sdg_goal]
            g["targets"].add(m.sdg_target)
            g["issue_count"] += 1
            if issue.status in {"RESOLVED", "CLOSED"}:
                g["resolved_count"] += 1
            g["cities"].add(issue.city)

    goals_out = []
    for g in goal_stats.values():
        goals_out.append(
            {
                "sdg_goal": g["sdg_goal"],
                "sdg_title": g["sdg_title"],
                "targets": sorted(g["targets"]),
                "issue_count": g["issue_count"],
                "resolved_count": g["resolved_count"],
                "cities_covered": sorted(g["cities"]),
                "methodology": g["methodology"],
                "confidence_score": g["avg_confidence"],
            }
        )
    goals_out.sort(key=lambda x: x["issue_count"], reverse=True)

    return {
        "disclaimer": (
            "CIVIC-X is an independent civic intelligence platform and does not claim official "
            "United Nations affiliation, certification, or endorsement."
        ),
        "goals": goals_out,
        "mappings": [
            {
                "category_name": m.category_name,
                "sdg_goal": m.sdg_goal,
                "sdg_title": m.sdg_title,
                "sdg_target": m.sdg_target,
                "explanation": m.explanation,
                "confidence_score": m.confidence_score,
                "methodology": m.methodology,
            }
            for m in mappings
        ],
    }


def get_risk_analytics(db: Session) -> dict[str, Any]:
    issues = db.execute(select(CivicIssue).where(CivicIssue.deleted_at.is_(None))).scalars().all()
    points = [
        HistoricalIssuePoint(
            category=i.category_name,
            city=i.city,
            latitude=i.latitude,
            longitude=i.longitude,
            priority=i.priority,
            status=i.status,
        )
        for i in issues
    ]
    analyzer = CivicRiskAnalyzer()
    hotspots = [h.model_dump() for h in analyzer.analyze_hotspots(points)]
    return {
        "disclaimer": "All risk hotspots are statistical estimates derived from historical report density and are not confirmed incidents.",
        "hotspots": hotspots,
    }

