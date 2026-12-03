"""FastAPI dependencies for authentication, RBAC, and scoping."""

from __future__ import annotations

from dataclasses import dataclass
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..core.constants import RoleName
from ..core.database import get_db
from ..core.security import decode_token
from ..models import RevokedToken, User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User
    roles: set[str]
    organization_ids: set[str]
    department_ids: set[str]

    def has_any_role(self, *allowed: RoleName | str) -> bool:
        allowed_strs = {r.value if isinstance(r, RoleName) else r for r in allowed}
        return bool(self.roles & allowed_strs)


def _build_auth_context(db: Session, token: str) -> AuthContext:
    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    jti = payload.get("jti")
    if jti:
        revoked = db.execute(select(RevokedToken).where(RevokedToken.jti == jti)).scalar_one_or_none()
        if revoked:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been logged out")

    user_id = payload.get("sub")
    user = db.execute(
        select(User)
        .options(selectinload(User.user_roles).selectinload(UserRole.role))
        .where(User.id == user_id, User.deleted_at.is_(None))
    ).scalar_one_or_none()

    if not user or user.status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive or not found")

    roles = {ur.role.name for ur in user.user_roles if ur.role}
    org_ids = {ur.organization_id for ur in user.user_roles if ur.organization_id}
    dept_ids = {ur.department_id for ur in user.user_roles if ur.department_id}

    return AuthContext(user=user, roles=roles, organization_ids=org_ids, department_ids=dept_ids)


def get_current_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthContext:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return _build_auth_context(db, credentials.credentials)


def get_optional_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthContext | None:
    if not credentials:
        return None
    try:
        return _build_auth_context(db, credentials.credentials)
    except HTTPException:
        return None


def require_roles(*allowed_roles: RoleName | str):
    def _checker(auth: AuthContext = Depends(get_current_auth)) -> AuthContext:
        if RoleName.SUPER_ADMIN.value in auth.roles:
            return auth
        if not auth.has_any_role(*allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation",
            )
        return auth

    return _checker

