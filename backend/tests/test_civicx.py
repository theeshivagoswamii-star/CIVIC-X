"""Comprehensive acceptance, RBAC, lifecycle, AI, and analytics tests for CIVIC-X backend."""

from __future__ import annotations

import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_civicx.db"
os.environ["LOCAL_UPLOAD_DIR"] = "./test_uploads"
os.environ["AI_PROVIDER"] = "fallback"

from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.services.seed_service import seed_database


@pytest.fixture(scope="module")
def client():
    db_file = Path("./test_civicx.db")
    if db_file.exists():
        db_file.unlink()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str = "CivicX@2026") -> dict:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_health_and_ai_classification(client: TestClient):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"

    ai = client.post(
        "/api/v1/ai/classify",
        json={
            "title": "Hazardous pothole near school",
            "description": "Road par bahut bada pothole hai aur accidents ho rahe hain.",
        },
    )
    assert ai.status_code == 200
    data = ai.json()
    assert data["category"] == "Road Infrastructure"
    assert data["subcategory"] == "Pothole"
    assert data["priority"] == "high"
    assert data["language_detected"] == "hi-Latn"
    assert any(s["sdg_goal"] == "SDG 11" for s in data["sdg_mappings"])


def test_citizen_register_submit_media_and_rbac(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Rohan Kapoor",
            "email": "rohan.test@civicx.org",
            "password": "StrongPassword123!",
            "preferred_language": "en",
            "consent_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Citizen cannot access admin endpoints
    admin_check = client.get("/api/v1/admin/users", headers=headers)
    assert admin_check.status_code == 403

    # Submit issue -> unique code & smart routed to Lucknow PWD
    issue_resp = client.post(
        "/api/v1/issues",
        headers=headers,
        json={
            "title": "Severe pothole outside Metro Station",
            "description": "Large pothole on main road causing traffic accidents daily.",
            "latitude": 26.8495,
            "longitude": 80.9465,
            "address": "Hazratganj, Lucknow",
            "city": "Lucknow",
            "state_code": "UP",
            "country_code": "IND",
        },
    )
    assert issue_resp.status_code == 201, issue_resp.text
    issue = issue_resp.json()
    assert issue["issue_code"].startswith("CIV-IND-UP-")
    assert issue["status"] == "ASSIGNED"
    assert issue["department_name"] == "PWD / Municipal Engineering (Lucknow)"

    # Upload valid image media
    up = client.post(
        f"/api/v1/issues/{issue['id']}/media",
        headers=headers,
        files={"file": ("pothole.jpg", b"\xff\xd8\xff\xe0testjpegbytes", "image/jpeg")},
    )
    assert up.status_code == 201, up.text
    assert up.json()["media_type"] == "image"

    # Reject disallowed executable upload
    bad_up = client.post(
        f"/api/v1/issues/{issue['id']}/media",
        headers=headers,
        files={"file": ("malware.exe", b"MZ...", "application/x-msdownload")},
    )
    assert bad_up.status_code == 415

    # Controlled state machine prevents direct jump from ASSIGNED -> RESOLVED
    officer_tok = _login(client, "officer@civicx.org")["access_token"]
    bad_jump = client.patch(
        f"/api/v1/issues/{issue['id']}",
        headers={"Authorization": f"Bearer {officer_tok}"},
        json={"status": "RESOLVED"},
    )
    assert bad_jump.status_code == 422


def test_full_resolution_lifecycle_and_reopen_audit(client: TestClient):
    citizen_auth = _login(client, "citizen@civicx.org")
    officer_auth = _login(client, "officer@civicx.org")
    worker_auth = _login(client, "worker@civicx.org")
    admin_auth = _login(client, "admin@civicx.org")

    c_hdr = {"Authorization": f"Bearer {citizen_auth['access_token']}"}
    o_hdr = {"Authorization": f"Bearer {officer_auth['access_token']}"}
    w_hdr = {"Authorization": f"Bearer {worker_auth['access_token']}"}
    a_hdr = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    # 1. Citizen creates issue
    created = client.post(
        "/api/v1/issues",
        headers=c_hdr,
        json={
            "title": "Broken streetlight pole in Gomti Nagar",
            "description": "Streetlight is completely dark near park gate creating safety risk.",
            "latitude": 26.855,
            "longitude": 81.002,
            "city": "Lucknow",
            "state_code": "UP",
            "country_code": "IND",
        },
    ).json()
    iid = created["id"]

    # 2. Officer acknowledges
    ack = client.post(f"/api/v1/issues/{iid}/acknowledge", headers=o_hdr, json={"remarks": "Acknowledged"})
    assert ack.status_code == 200
    assert ack.json()["status"] == "ACKNOWLEDGED"

    # 3. Officer creates work order for field worker
    wo = client.post(
        f"/api/v1/issues/{iid}/work-orders",
        headers=o_hdr,
        json={"assigned_worker_id": worker_auth["user"]["id"], "description": "Replace LED luminaire and ballast"},
    )
    assert wo.status_code == 201

    # 4. Worker starts work
    sw = client.post(f"/api/v1/issues/{iid}/start-work", headers=w_hdr, json={"remarks": "On site"})
    assert sw.status_code == 200
    assert sw.json()["status"] == "IN_PROGRESS"

    # 5. Submitting resolution without evidence fails
    no_ev = client.post(f"/api/v1/issues/{iid}/submit-resolution", headers=w_hdr, json={})
    assert no_ev.status_code == 422

    # 6. Worker uploads resolution evidence and submits resolution
    ev = client.post(
        f"/api/v1/issues/{iid}/evidence",
        headers=w_hdr,
        json={"evidence_type": "after", "notes": "New 90W LED installed and tested", "latitude": 26.855, "longitude": 81.002},
    )
    assert ev.status_code == 201

    sub = client.post(f"/api/v1/issues/{iid}/submit-resolution", headers=w_hdr, json={"remarks": "Completed"})
    assert sub.status_code == 200
    assert sub.json()["status"] == "AWAITING_CITIZEN_VERIFICATION"

    # 7. Citizen verifies resolution -> RESOLVED
    ver = client.post(f"/api/v1/issues/{iid}/verify", headers=c_hdr, json={"feedback": "Light works brightly now"})
    assert ver.status_code == 200
    assert ver.json()["status"] == "RESOLVED"

    # 8. Citizen reopens -> creates audit event
    reopen = client.post(f"/api/v1/issues/{iid}/reopen", headers=c_hdr, json={"reason": "Flickering started after rain"})
    assert reopen.status_code == 200
    assert reopen.json()["status"] == "REOPENED"

    # 9. Admin inspects tamper-evident audit ledger
    audit = client.get("/api/v1/admin/audit-logs", headers=a_hdr)
    assert audit.status_code == 200
    assert audit.json()["chain_integrity"]["valid"] is True
    assert any(log["action"] == "ISSUE_REOPENED" for log in audit.json()["logs"])


def test_analytics_and_observatory(client: TestClient):
    plat = client.get("/api/v1/analytics/platform")
    assert plat.status_code == 200
    assert plat.json()["total_issues"] >= 7

    depts = client.get("/api/v1/analytics/departments")
    assert depts.status_code == 200
    assert len(depts.json()["departments"]) >= 5

    sdg = client.get("/api/v1/analytics/sdg")
    assert sdg.status_code == 200
    assert "does not claim official" in sdg.json()["disclaimer"]

    risk = client.get("/api/v1/analytics/risk")
    assert risk.status_code == 200
    assert "statistical estimates" in risk.json()["disclaimer"]

    csv_resp = client.get("/api/v1/analytics/export")
    assert csv_resp.status_code == 200
    assert "issue_code" in csv_resp.text

