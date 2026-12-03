"""Idempotent pilot database seed service for CIVIC-X."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.constants import IssueStatus, RoleName
from ..core.security import hash_password
from ..models import (
    CitizenFeedback,
    CitizenVerification,
    CivicIssue,
    Department,
    GeographicJurisdiction,
    IssueAssignment,
    IssueCategory,
    IssueDuplicate,
    IssueStatusHistory,
    Organization,
    PlatformSetting,
    ResolutionEvidence,
    Role,
    SDGMapping,
    ServiceLevelAgreement,
    User,
    UserRole,
    WorkOrder,
)
from .audit_service import record_audit_event
from .notification_service import create_notification


DEFAULT_CATEGORIES = [
    ("road-infrastructure", "Road Infrastructure", "Roads, potholes, bridges, and pavements", "roads_engineering", ["Pothole", "Asphalt Damage", "Footpath Broken"]),
    ("sanitation-waste", "Sanitation & Solid Waste", "Garbage collection, street cleaning, waste bins", "sanitation", ["Garbage Accumulation", "Overflowing Bin", "Dead Animal"]),
    ("water-supply", "Water Supply & Leakage", "Pipe leaks, water contamination, supply shortage", "water", ["Pipe Leakage / Shortage", "Contaminated Water"]),
    ("drainage-flooding", "Drainage & Flooding", "Stormwater drains, open manholes, waterlogging", "drainage", ["Blocked Drain / Waterlogging", "Open Manhole"]),
    ("street-lighting", "Street Lighting & Power", "Streetlights, poles, exposed electrical wires", "electrical", ["Streetlight Outage", "Exposed Wire"]),
    ("public-parks", "Public Parks & Spaces", "Parks, fallen trees, community amenities", "parks", ["Park / Amenity Damage", "Fallen Tree"]),
    ("traffic-safety", "Traffic & Road Safety", "Traffic signals, road signage, hazardous junctions", "traffic", ["Signal / Signage Failure", "Accident Blackspot"]),
    ("public-health", "Public Health & Hazards", "Vector breeding, stagnant water, biohazards", "health", ["Biohazard / Dengue / Stray Hazard"]),
    ("governance-services", "Governance & Civic Services", "Encroachment, public office service delays", "municipal_admin", ["Service Disruption / Accountability"]),
]

DEFAULT_SDG_MAPPINGS = [
    ("Road Infrastructure", "SDG 11", "Sustainable Cities and Communities", "11.2", "Safe, resilient urban road transport and pedestrian infrastructure.", 0.91),
    ("Road Infrastructure", "SDG 9", "Industry, Innovation and Infrastructure", "9.1", "Reliable public infrastructure maintenance.", 0.84),
    ("Sanitation & Solid Waste", "SDG 11", "Sustainable Cities and Communities", "11.6", "Municipal solid waste management reducing urban environmental impact.", 0.90),
    ("Sanitation & Solid Waste", "SDG 3", "Good Health and Well-being", "3.9", "Reducing disease vectors from uncollected municipal waste.", 0.82),
    ("Water Supply & Leakage", "SDG 6", "Clean Water and Sanitation", "6.1", "Safe, equitable drinking water access and leak reduction.", 0.93),
    ("Drainage & Flooding", "SDG 6", "Clean Water and Sanitation", "6.2", "Safe urban drainage and sanitation.", 0.88),
    ("Drainage & Flooding", "SDG 13", "Climate Action", "13.1", "Urban flood resilience and climate adaptation.", 0.81),
    ("Street Lighting & Power", "SDG 7", "Affordable and Clean Energy", "7.1", "Reliable public lighting infrastructure.", 0.86),
    ("Public Parks & Spaces", "SDG 11", "Sustainable Cities and Communities", "11.7", "Safe, inclusive, green public spaces.", 0.87),
    ("Traffic & Road Safety", "SDG 3", "Good Health and Well-being", "3.6", "Reducing road traffic injuries and fatalities.", 0.85),
    ("Public Health & Hazards", "SDG 3", "Good Health and Well-being", "3.3", "Preventing communicable vector-borne diseases.", 0.87),
    ("Governance & Civic Services", "SDG 16", "Peace, Justice and Strong Institutions", "16.6", "Effective, accountable, and transparent institutions.", 0.84),
]


def seed_database(db: Session) -> None:
    existing_role = db.execute(select(Role).limit(1)).scalar_one_or_none()
    if existing_role is not None:
        return

    # 1. Roles
    role_objs: dict[str, Role] = {}
    role_descriptions = {
        RoleName.CITIZEN.value: "Citizen reporter and community verifier",
        RoleName.DEPARTMENT_OFFICER.value: "Government department officer managing assigned complaints",
        RoleName.FIELD_WORKER.value: "Field engineer / technician executing work orders",
        RoleName.MUNICIPAL_ADMIN.value: "Municipal corporation administrator managing SLAs and routing",
        RoleName.NGO_OBSERVER.value: "Independent NGO / civic observer",
        RoleName.RESEARCHER.value: "Institutional analyst and SDG researcher",
        RoleName.SUPER_ADMIN.value: "Platform super administrator",
    }
    for rname, rdesc in role_descriptions.items():
        role = Role(name=rname, description=rdesc)
        db.add(role)
        role_objs[rname] = role
    db.flush()

    # 2. Organizations & Jurisdictions (India-first + International readiness)
    org_lko = Organization(
        name="Lucknow Municipal Corporation",
        organization_type="municipal_corporation",
        country_code="IND",
        region_code="UP",
        city="Lucknow",
    )
    org_blr = Organization(
        name="Bruhat Bengaluru Mahanagara Palike",
        organization_type="municipal_corporation",
        country_code="IND",
        region_code="KA",
        city="Bengaluru",
    )
    org_ngo = Organization(
        name="Civic Watch India Foundation",
        organization_type="ngo",
        country_code="IND",
        region_code="DL",
        city="New Delhi",
    )
    db.add_all([org_lko, org_blr, org_ngo])
    db.flush()

    jur_lko = GeographicJurisdiction(
        organization_id=org_lko.id,
        name="Lucknow Urban Zone",
        country_code="IND",
        state_code="UP",
        city_name="Lucknow",
        center_lat=26.8467,
        center_lng=80.9462,
        radius_km=28.0,
    )
    jur_blr = GeographicJurisdiction(
        organization_id=org_blr.id,
        name="Bengaluru Central & East",
        country_code="IND",
        state_code="KA",
        city_name="Bengaluru",
        center_lat=12.9716,
        center_lng=77.5946,
        radius_km=32.0,
    )
    db.add_all([jur_lko, jur_blr])
    db.flush()

    # 3. Departments & SLAs
    dept_pwd_lko = Department(
        organization_id=org_lko.id,
        name="PWD / Municipal Engineering (Lucknow)",
        code="LKO-PWD",
        category="roads_engineering",
        jurisdiction_id=jur_lko.id,
        contact_details={"desk": "pwd-desk@civicx.local"},
    )
    dept_san_lko = Department(
        organization_id=org_lko.id,
        name="Municipal Sanitation (Lucknow)",
        code="LKO-SAN",
        category="sanitation",
        jurisdiction_id=jur_lko.id,
        contact_details={"desk": "sanitation-desk@civicx.local"},
    )
    dept_water_lko = Department(
        organization_id=org_lko.id,
        name="Jal Kal Water Department (Lucknow)",
        code="LKO-WAT",
        category="water",
        jurisdiction_id=jur_lko.id,
        contact_details={"desk": "water-desk@civicx.local"},
    )
    dept_elec_lko = Department(
        organization_id=org_lko.id,
        name="Electrical & Streetlights (Lucknow)",
        code="LKO-ELC",
        category="electrical",
        jurisdiction_id=jur_lko.id,
        contact_details={"desk": "electrical-desk@civicx.local"},
    )
    dept_drain_blr = Department(
        organization_id=org_blr.id,
        name="Stormwater & Drainage Engineering (Bengaluru)",
        code="BLR-DRN",
        category="drainage",
        jurisdiction_id=jur_blr.id,
        contact_details={"desk": "drainage-blr@civicx.local"},
    )
    db.add_all([dept_pwd_lko, dept_san_lko, dept_water_lko, dept_elec_lko, dept_drain_blr])
    db.flush()

    for d, cat, ack_h, res_h in [
        (dept_pwd_lko, "Road Infrastructure", 12, 48),
        (dept_san_lko, "Sanitation & Solid Waste", 8, 24),
        (dept_water_lko, "Water Supply & Leakage", 6, 36),
        (dept_elec_lko, "Street Lighting & Power", 12, 48),
        (dept_drain_blr, "Drainage & Flooding", 8, 48),
    ]:
        db.add(
            ServiceLevelAgreement(
                department_id=d.id,
                category_name=cat,
                acknowledgement_hours=ack_h,
                resolution_target_hours=res_h,
            )
        )

    # 4. Categories & SDG Mappings
    cat_map: dict[str, IssueCategory] = {}
    for slug, name, desc, dept_cat, subs in DEFAULT_CATEGORIES:
        ic = IssueCategory(
            slug=slug,
            name=name,
            description=desc,
            default_department_category=dept_cat,
            subcategories_json=subs,
        )
        db.add(ic)
        cat_map[name] = ic
    db.flush()

    for cat_name, goal, title, target, expl, conf in DEFAULT_SDG_MAPPINGS:
        db.add(
            SDGMapping(
                issue_category_id=cat_map[cat_name].id if cat_name in cat_map else None,
                category_name=cat_name,
                sdg_goal=goal,
                sdg_title=title,
                sdg_target=target,
                explanation=expl,
                confidence_score=conf,
            )
        )

    # 5. Demo Users across all 7 roles (for immediate end-to-end verification)
    pw_hash = hash_password("CivicX@2026")
    u_citizen = User(full_name="Aarav Sharma", email="citizen@civicx.org", password_hash=pw_hash, preferred_language="en", consent_accepted_at=datetime.now(timezone.utc))
    u_citizen2 = User(full_name="Priya Verma", email="priya@civicx.org", password_hash=pw_hash, preferred_language="hi", consent_accepted_at=datetime.now(timezone.utc))
    u_officer = User(full_name="Rajeshwar Mishra (PWD Officer)", email="officer@civicx.org", password_hash=pw_hash, preferred_language="en", consent_accepted_at=datetime.now(timezone.utc))
    u_worker = User(full_name="Vikram Yadav (Field Engineer)", email="worker@civicx.org", password_hash=pw_hash, preferred_language="hi", consent_accepted_at=datetime.now(timezone.utc))
    u_muni = User(full_name="Dr. Ananya Tiwari (Municipal Commissioner)", email="municipal@civicx.org", password_hash=pw_hash, preferred_language="en", consent_accepted_at=datetime.now(timezone.utc))
    u_ngo = User(full_name="Meera Nair (Civic Watch NGO)", email="ngo@civicx.org", password_hash=pw_hash, preferred_language="en", consent_accepted_at=datetime.now(timezone.utc))
    u_researcher = User(full_name="Prof. Siddharth Rao (SDG Analyst)", email="researcher@civicx.org", password_hash=pw_hash, preferred_language="en", consent_accepted_at=datetime.now(timezone.utc))
    u_admin = User(full_name="CIVIC-X Super Administrator", email="admin@civicx.org", password_hash=pw_hash, preferred_language="en", consent_accepted_at=datetime.now(timezone.utc))

    db.add_all([u_citizen, u_citizen2, u_officer, u_worker, u_muni, u_ngo, u_researcher, u_admin])
    db.flush()

    db.add_all(
        [
            UserRole(user_id=u_citizen.id, role_id=role_objs[RoleName.CITIZEN.value].id),
            UserRole(user_id=u_citizen2.id, role_id=role_objs[RoleName.CITIZEN.value].id),
            UserRole(user_id=u_officer.id, role_id=role_objs[RoleName.DEPARTMENT_OFFICER.value].id, organization_id=org_lko.id, department_id=dept_pwd_lko.id),
            UserRole(user_id=u_worker.id, role_id=role_objs[RoleName.FIELD_WORKER.value].id, organization_id=org_lko.id, department_id=dept_pwd_lko.id),
            UserRole(user_id=u_muni.id, role_id=role_objs[RoleName.MUNICIPAL_ADMIN.value].id, organization_id=org_lko.id),
            UserRole(user_id=u_ngo.id, role_id=role_objs[RoleName.NGO_OBSERVER.value].id, organization_id=org_ngo.id),
            UserRole(user_id=u_researcher.id, role_id=role_objs[RoleName.RESEARCHER.value].id),
            UserRole(user_id=u_admin.id, role_id=role_objs[RoleName.SUPER_ADMIN.value].id),
        ]
    )

    # 6. Platform settings
    db.add(
        PlatformSetting(
            key="ai_configuration",
            value_json={"confidence_threshold": 0.72, "auto_route_enabled": True, "duplicate_review_threshold": 0.55},
            updated_by=u_admin.id,
        )
    )

    # 7. Pilot Issues across lifecycle stages
    now = datetime.now(timezone.utc)
    issues_seed = [
        CivicIssue(
            issue_code="CIV-IND-UP-000101",
            title="Deep pothole near Hazratganj Metro Gate 2 causing commuter accidents",
            description="Road par bahut bada pothole hai aur accidents ho rahe hain. Two-wheelers slip daily near the main crossing.",
            category_id=cat_map["Road Infrastructure"].id,
            category_name="Road Infrastructure",
            subcategory_name="Pothole",
            priority="high",
            status=IssueStatus.IN_PROGRESS.value,
            latitude=26.8498,
            longitude=80.9467,
            address="Hazratganj Main Crossing, Lucknow",
            city="Lucknow",
            state_code="UP",
            country_code="IND",
            organization_id=org_lko.id,
            jurisdiction_id=jur_lko.id,
            department_id=dept_pwd_lko.id,
            reported_by=u_citizen.id,
            ai_confidence=0.89,
            ai_summary="[Road Infrastructure / Pothole] Deep crater pothole at Hazratganj crossing causing daily accidents.",
            ai_provider_mode="heuristic_fallback",
            supporter_count=18,
            sla_ack_due_at=now - timedelta(hours=36),
            sla_resolve_due_at=now + timedelta(hours=18),
            acknowledged_at=now - timedelta(hours=30),
            created_at=now - timedelta(hours=40),
        ),
        CivicIssue(
            issue_code="CIV-IND-UP-000102",
            title="Resurfaced Gomti Nagar Sector 4 road patch verification pending",
            description="Severe asphalt damage along Gomti Nagar Sector 4 school lane has been repaired with hot-mix asphalt.",
            category_id=cat_map["Road Infrastructure"].id,
            category_name="Road Infrastructure",
            subcategory_name="Asphalt Damage",
            priority="medium",
            status=IssueStatus.AWAITING_CITIZEN_VERIFICATION.value,
            latitude=26.8542,
            longitude=81.0012,
            address="Sector 4, Gomti Nagar, Lucknow",
            city="Lucknow",
            state_code="UP",
            country_code="IND",
            organization_id=org_lko.id,
            jurisdiction_id=jur_lko.id,
            department_id=dept_pwd_lko.id,
            reported_by=u_citizen.id,
            ai_confidence=0.86,
            ai_summary="[Road Infrastructure / Asphalt Damage] School lane asphalt repair awaiting citizen confirmation.",
            ai_provider_mode="heuristic_fallback",
            supporter_count=9,
            sla_ack_due_at=now - timedelta(hours=60),
            sla_resolve_due_at=now - timedelta(hours=12),
            acknowledged_at=now - timedelta(hours=66),
            created_at=now - timedelta(hours=72),
        ),
        CivicIssue(
            issue_code="CIV-IND-UP-000103",
            title="Main water pipeline leakage flooding Alambagh junction",
            description="Continuous pressurized drinking water leakage from underground supply line wasting thousands of liters.",
            category_id=cat_map["Water Supply & Leakage"].id,
            category_name="Water Supply & Leakage",
            subcategory_name="Pipe Leakage / Shortage",
            priority="critical",
            status=IssueStatus.RESOLVED.value,
            latitude=26.8135,
            longitude=80.9012,
            address="Alambagh Bus Terminal Road, Lucknow",
            city="Lucknow",
            state_code="UP",
            country_code="IND",
            organization_id=org_lko.id,
            jurisdiction_id=jur_lko.id,
            department_id=dept_water_lko.id,
            reported_by=u_citizen2.id,
            ai_confidence=0.92,
            ai_summary="[Water Supply & Leakage] Pressurized main water pipeline leak repaired and citizen-verified.",
            ai_provider_mode="heuristic_fallback",
            supporter_count=24,
            sla_ack_due_at=now - timedelta(hours=90),
            sla_resolve_due_at=now - timedelta(hours=50),
            acknowledged_at=now - timedelta(hours=93),
            resolved_at=now - timedelta(hours=56),
            created_at=now - timedelta(hours=96),
        ),
        CivicIssue(
            issue_code="CIV-IND-UP-000104",
            title="Uncollected garbage dump near Indira Nagar Sector 11 market",
            description="Municipal solid waste overflowing from roadside bin for 4 days creating sanitation hazard.",
            category_id=cat_map["Sanitation & Solid Waste"].id,
            category_name="Sanitation & Solid Waste",
            subcategory_name="Garbage Accumulation",
            priority="high",
            status=IssueStatus.ASSIGNED.value,
            latitude=26.8765,
            longitude=80.9921,
            address="Sector 11 Market, Indira Nagar, Lucknow",
            city="Lucknow",
            state_code="UP",
            country_code="IND",
            organization_id=org_lko.id,
            jurisdiction_id=jur_lko.id,
            department_id=dept_san_lko.id,
            reported_by=u_citizen2.id,
            ai_confidence=0.88,
            ai_summary="[Sanitation & Solid Waste] Market waste overflow assigned to Municipal Sanitation.",
            ai_provider_mode="heuristic_fallback",
            supporter_count=14,
            sla_ack_due_at=now - timedelta(hours=6),
            sla_resolve_due_at=now - timedelta(hours=2),
            created_at=now - timedelta(hours=30),
        ),
        CivicIssue(
            issue_code="CIV-IND-UP-000105",
            title="Streetlights out along Shaheed Path service lane (1.2 km stretch)",
            description="14 consecutive LED streetlight poles are non-functional creating unsafe night commute.",
            category_id=cat_map["Street Lighting & Power"].id,
            category_name="Street Lighting & Power",
            subcategory_name="Streetlight Outage",
            priority="high",
            status=IssueStatus.ACKNOWLEDGED.value,
            latitude=26.8012,
            longitude=80.9854,
            address="Shaheed Path Service Lane, Lucknow",
            city="Lucknow",
            state_code="UP",
            country_code="IND",
            organization_id=org_lko.id,
            jurisdiction_id=jur_lko.id,
            department_id=dept_elec_lko.id,
            reported_by=u_citizen.id,
            ai_confidence=0.85,
            ai_summary="[Street Lighting & Power] 14 streetlight poles dark on Shaheed Path service road.",
            ai_provider_mode="heuristic_fallback",
            supporter_count=11,
            sla_ack_due_at=now - timedelta(hours=10),
            sla_resolve_due_at=now + timedelta(hours=26),
            acknowledged_at=now - timedelta(hours=14),
            created_at=now - timedelta(hours=22),
        ),
        CivicIssue(
            issue_code="CIV-IND-KA-000106",
            title="Blocked stormwater drain causing repeated Bellandur road waterlogging",
            description="Silt and plastic debris blocking major stormwater culvert near Outer Ring Road junction.",
            category_id=cat_map["Drainage & Flooding"].id,
            category_name="Drainage & Flooding",
            subcategory_name="Blocked Drain / Waterlogging",
            priority="critical",
            status=IssueStatus.ESCALATED.value,
            latitude=12.9279,
            longitude=77.6762,
            address="Bellandur Outer Ring Road, Bengaluru",
            city="Bengaluru",
            state_code="KA",
            country_code="IND",
            organization_id=org_blr.id,
            jurisdiction_id=jur_blr.id,
            department_id=dept_drain_blr.id,
            reported_by=u_citizen.id,
            ai_confidence=0.90,
            ai_summary="[Drainage & Flooding] Stormwater culvert blockage escalated in Bellandur.",
            ai_provider_mode="heuristic_fallback",
            supporter_count=31,
            sla_ack_due_at=now - timedelta(hours=50),
            sla_resolve_due_at=now - timedelta(hours=16),
            acknowledged_at=now - timedelta(hours=44),
            created_at=now - timedelta(hours=64),
        ),
        CivicIssue(
            issue_code="CIV-IND-UP-000107",
            title="Hazratganj Metro Gate 2 road crater near metro pillar 14",
            description="Large pothole at Hazratganj Gate 2 crossing causing traffic slowdown and bike skids.",
            category_id=cat_map["Road Infrastructure"].id,
            category_name="Road Infrastructure",
            subcategory_name="Pothole",
            priority="high",
            status=IssueStatus.PENDING_REVIEW.value,
            latitude=26.8501,
            longitude=80.9469,
            address="Near Metro Pillar 14, Hazratganj, Lucknow",
            city="Lucknow",
            state_code="UP",
            country_code="IND",
            organization_id=org_lko.id,
            jurisdiction_id=jur_lko.id,
            department_id=dept_pwd_lko.id,
            reported_by=u_citizen2.id,
            ai_confidence=0.87,
            ai_summary="[Road Infrastructure / Pothole] Potential duplicate near Hazratganj Gate 2.",
            ai_provider_mode="heuristic_fallback",
            human_review_required=True,
            supporter_count=3,
            sla_ack_due_at=now + timedelta(hours=8),
            sla_resolve_due_at=now + timedelta(hours=44),
            created_at=now - timedelta(hours=4),
        ),
    ]
    db.add_all(issues_seed)
    db.flush()

    # Work orders, evidence, verifications, feedback, duplicates, history
    wo1 = WorkOrder(
        issue_id=issues_seed[0].id,
        department_id=dept_pwd_lko.id,
        assigned_worker_id=u_worker.id,
        assigned_by=u_officer.id,
        description="Inspect crater dimensions, barricade lane, and execute cold-mix emergency fill followed by hot-mix compaction.",
        status="in_progress",
        started_at=now - timedelta(hours=18),
    )
    wo2 = WorkOrder(
        issue_id=issues_seed[1].id,
        department_id=dept_pwd_lko.id,
        assigned_worker_id=u_worker.id,
        assigned_by=u_officer.id,
        description="Patch and compact 6m road depression in Gomti Nagar Sector 4.",
        status="completed",
        started_at=now - timedelta(hours=48),
        completed_at=now - timedelta(hours=10),
    )
    db.add_all([wo1, wo2])
    db.flush()

    db.add_all(
        [
            ResolutionEvidence(
                issue_id=issues_seed[0].id,
                work_order_id=wo1.id,
                submitted_by=u_worker.id,
                evidence_type="before",
                notes="Site barricaded; pothole measured at 1.4m x 0.9m x 14cm depth.",
                latitude=26.8498,
                longitude=80.9467,
            ),
            ResolutionEvidence(
                issue_id=issues_seed[1].id,
                work_order_id=wo2.id,
                submitted_by=u_worker.id,
                evidence_type="after",
                notes="Hot-mix asphalt laid, compacted with roller, and lane reopened.",
                latitude=26.8542,
                longitude=81.0012,
            ),
        ]
    )

    db.add(
        CitizenVerification(
            issue_id=issues_seed[2].id,
            citizen_id=u_citizen2.id,
            verification_status="confirmed",
            feedback="Pipeline leak completely stopped and road surface restored.",
        )
    )
    db.add(
        CitizenFeedback(
            issue_id=issues_seed[2].id,
            user_id=u_citizen2.id,
            rating=5,
            comments="Rapid response by Jal Kal team within 40 hours.",
        )
    )

    db.add(
        IssueDuplicate(
            master_issue_id=issues_seed[0].id,
            duplicate_issue_id=issues_seed[6].id,
            confidence_score=0.81,
            similarity_breakdown_json={"distance_meters": 39.2, "text_similarity": 0.72, "category_match": True},
            review_status="pending_review",
        )
    )

    db.add(
        IssueAssignment(
            issue_id=issues_seed[0].id,
            department_id=dept_pwd_lko.id,
            assigned_to=u_officer.id,
            assigned_by=u_muni.id,
        )
    )

    for iss in issues_seed:
        db.add(
            IssueStatusHistory(
                issue_id=iss.id,
                previous_status=None,
                new_status=IssueStatus.SUBMITTED.value,
                changed_by=iss.reported_by,
                remarks="Initial citizen report submitted.",
            )
        )
        if iss.status != IssueStatus.SUBMITTED.value:
            db.add(
                IssueStatusHistory(
                    issue_id=iss.id,
                    previous_status=IssueStatus.SUBMITTED.value,
                    new_status=iss.status,
                    changed_by=u_officer.id,
                    remarks=f"Workflow progressed to {iss.status}.",
                )
            )
        record_audit_event(
            db,
            action="ISSUE_CREATED",
            entity_type="civic_issue",
            entity_id=iss.id,
            actor_id=iss.reported_by,
            actor_role="citizen",
            organization_id=iss.organization_id,
            metadata={"issue_code": iss.issue_code, "category": iss.category_name},
        )

    create_notification(
        db,
        user_id=u_citizen.id,
        issue_id=issues_seed[1].id,
        title="Verification Requested: CIV-IND-UP-000102",
        message="PWD / Municipal Engineering has submitted resolution evidence for Gomti Nagar Sector 4. Please verify or dispute.",
        notif_type="verification_requested",
    )
    create_notification(
        db,
        user_id=u_officer.id,
        issue_id=issues_seed[0].id,
        title="High Priority Issue Assigned: CIV-IND-UP-000101",
        message="Hazratganj Metro Gate 2 pothole is IN_PROGRESS with 18 citizen supporters.",
        notif_type="department_assigned",
    )
    db.commit()

