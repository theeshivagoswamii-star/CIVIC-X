"""Authentication and profile endpoints (/api/v1/auth)."""

from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ...core.constants import RoleName
from ...core.database import get_db
from ...core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from ...models import RevokedToken, Role, User, UserRole
from ...schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    RoleAssignmentOut,
    TokenResponse,
    UpdateProfileRequest,
    UserOut,
)
from ...services.audit_service import record_audit_event
from ..deps import AuthContext, bearer_scheme, get_current_auth

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserOut:
    roles = [ur.role.name for ur in user.user_roles if ur.role]
    assignments = [
        RoleAssignmentOut(
            role=ur.role.name,
            organization_id=ur.organization_id,
            department_id=ur.department_id,
        )
        for ur in user.user_roles
        if ur.role
    ]
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        status=user.status,
        preferred_language=user.preferred_language,
        roles=roles,
        role_assignments=assignments,
        created_at=user.created_at,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if not payload.consent_accepted:
        raise HTTPException(status_code=400, detail="Privacy & DPDPA data processing consent is required.")

    existing = db.execute(select(User).where(User.email == payload.email.lower())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    citizen_role = db.execute(select(Role).where(Role.name == RoleName.CITIZEN.value)).scalar_one_or_none()
    if not citizen_role:
        citizen_role = Role(name=RoleName.CITIZEN.value, description="Citizen reporter")
        db.add(citizen_role)
        db.flush()

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        preferred_language=payload.preferred_language,
        consent_accepted_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    db.add(UserRole(user_id=user.id, role_id=citizen_role.id))
    record_audit_event(
        db,
        action="USER_REGISTERED",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_role="citizen",
        metadata={"preferred_language": user.preferred_language},
    )
    db.commit()

    user = db.execute(
        select(User).options(selectinload(User.user_roles).selectinload(UserRole.role)).where(User.id == user.id)
    ).scalar_one()

    roles = [ur.role.name for ur in user.user_roles if ur.role]
    return TokenResponse(
        access_token=create_access_token(user.id, roles),
        refresh_token=create_refresh_token(user.id),
        user=_serialize_user(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.execute(
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(User.email == payload.email.lower().strip(), User.deleted_at.is_(None))
    ).scalar_one_or_none()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is suspended or deleted")

    roles = [ur.role.name for ur in user.user_roles if ur.role]
    record_audit_event(
        db,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_role=roles[0] if roles else "citizen",
    )
    db.commit()

    return TokenResponse(
        access_token=create_access_token(user.id, roles),
        refresh_token=create_refresh_token(user.id),
        user=_serialize_user(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    jti = decoded.get("jti")
    if jti and db.execute(select(RevokedToken).where(RevokedToken.jti == jti)).scalar_one_or_none():
        raise HTTPException(status_code=401, detail="Refresh token already revoked")

    user = db.execute(
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(User.id == decoded.get("sub"), User.deleted_at.is_(None))
    ).scalar_one_or_none()
    if not user or user.status != "active":
        raise HTTPException(status_code=401, detail="User not found or inactive")

    if jti:
        db.add(RevokedToken(jti=jti))
        db.commit()

    roles = [ur.role.name for ur in user.user_roles if ur.role]
    return TokenResponse(
        access_token=create_access_token(user.id, roles),
        refresh_token=create_refresh_token(user.id),
        user=_serialize_user(user),
    )


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    if credentials:
        decoded = decode_token(credentials.credentials)
        jti = decoded.get("jti")
        if jti:
            db.add(RevokedToken(jti=jti))
    record_audit_event(
        db,
        action="USER_LOGOUT",
        entity_type="user",
        entity_id=auth.user.id,
        actor_id=auth.user.id,
        actor_role=next(iter(auth.roles), "citizen"),
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def me(auth: AuthContext = Depends(get_current_auth)):
    return _serialize_user(auth.user)


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UpdateProfileRequest,
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        auth.user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        auth.user.preferred_language = payload.preferred_language
    if payload.phone is not None:
        auth.user.phone = payload.phone
    db.commit()
    db.refresh(auth.user)
    return _serialize_user(auth.user)


@router.delete("/me")
def delete_my_account(
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    """DPDPA 2023 right to erasure: anonymizes PII and marks account deleted while preserving anonymized civic audit integrity."""
    user = auth.user
    user.full_name = "Deleted Citizen"
    user.email = f"deleted-{user.id}@anonymized.civicx.local"
    user.phone = None
    user.status = "deleted"
    user.deleted_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        action="USER_ACCOUNT_ERASED",
        entity_type="user",
        entity_id=user.id,
        actor_id=user.id,
        actor_role=next(iter(auth.roles), "citizen"),
        metadata={"dpdpa_compliant": True},
    )
    db.commit()
    return {"status": "account_anonymized_and_deleted"}

