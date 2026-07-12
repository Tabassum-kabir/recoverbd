# backend/app/routers/admin.py
import uuid
from typing import Optional
from fastapi import APIRouter, Query
from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import http_forbidden, http_not_found
from app.models.user import UserRole, UserStatus
from app.models.organization import OrganizationStatus
from app.schemas.user import UserPrivateResponse, MessageResponse

router = APIRouter()


def require_admin_role(payload: dict) -> None:
    if payload.get("role") != "admin":
        raise http_forbidden("Admin access required")


@router.get("/users", summary="List all users (admin)")
async def list_users(
    payload: TokenPayload,
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    role: Optional[UserRole] = None,
    status: Optional[UserStatus] = None,
):
    require_admin_role(payload)
    from app.repositories.user_repository import UserRepository
    repo = UserRepository(db)
    users = await repo.list_all(skip=skip, limit=limit, role=role, status=status)
    total = await repo.count_all()
    return {
        "users": [UserPrivateResponse.model_validate(u) for u in users],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.patch("/users/{user_id}/status", summary="Update user status (admin)")
async def update_user_status(
    user_id: uuid.UUID,
    new_status: UserStatus,
    payload: TokenPayload,
    db: DBSession,
):
    require_admin_role(payload)
    from app.repositories.user_repository import UserRepository
    repo = UserRepository(db)
    user = await repo.update_profile(user_id, status=new_status)
    if not user:
        raise http_not_found("User not found")
    return UserPrivateResponse.model_validate(user)


@router.get("/organizations", summary="List all organizations (admin)")
async def list_organizations(
    payload: TokenPayload,
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[OrganizationStatus] = None,
):
    require_admin_role(payload)
    from app.repositories.organization_repository import OrganizationRepository
    repo = OrganizationRepository(db)
    orgs = await repo.list_all(skip=skip, limit=limit, status=status)
    total = await repo.count(status=status)
    return {"organizations": orgs, "total": total, "skip": skip, "limit": limit}


@router.post(
    "/organizations/{org_id}/verify",
    summary="Verify an organization (admin)",
)
async def verify_organization(
    org_id: uuid.UUID, payload: TokenPayload, db: DBSession
):
    require_admin_role(payload)
    admin_id = uuid.UUID(payload["sub"])
    from app.repositories.organization_repository import OrganizationRepository
    repo = OrganizationRepository(db)
    org = await repo.update(
        org_id,
        status=OrganizationStatus.VERIFIED,
        verified_by=admin_id,
    )
    if not org:
        raise http_not_found("Organization not found")
    return MessageResponse(message="Organization verified successfully")


@router.post(
    "/organizations/{org_id}/reject",
    summary="Reject an organization (admin)",
)
async def reject_organization(
    org_id: uuid.UUID,
    reason: str,
    payload: TokenPayload,
    db: DBSession,
):
    require_admin_role(payload)
    from app.repositories.organization_repository import OrganizationRepository
    repo = OrganizationRepository(db)
    org = await repo.update(
        org_id,
        status=OrganizationStatus.REJECTED,
        rejection_reason=reason,
    )
    if not org:
        raise http_not_found("Organization not found")
    return MessageResponse(message="Organization rejected")
