# backend/app/routers/claims.py
import uuid
from typing import Optional
from fastapi import APIRouter, Query, status
from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import (
    http_not_found, http_forbidden, http_conflict, http_bad_request
)
from app.services.claim_service import ClaimService
from app.services.notification_service import NotificationService
from app.schemas.claim import (
    ClaimCreateRequest, ClaimReviewRequest, ClaimRejectRequest,
    ClaimResponse, ClaimListResponse,
)
from app.models.claim import ClaimStatus
from app.schemas.user import MessageResponse
from app.config import settings

router = APIRouter()


@router.post(
    "/",
    response_model=ClaimResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a claim",
)
async def submit_claim(
    data: ClaimCreateRequest, payload: TokenPayload, db: DBSession
):
    from app.core.exceptions import NotFoundException, ConflictException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = ClaimService(db)
        claim = await service.submit_claim(
            match_id=data.match_id,
            claimant_id=user_id,
            description=data.description,
            proof_description=data.proof_description,
            contact_preference=data.contact_preference,
        )
        # Send notification
        notif_service = NotificationService(db)
        # Get match item name for notification
        from app.repositories.match_repository import MatchRepository
        match_repo = MatchRepository(db)
        match = await match_repo.get_by_id(data.match_id)
        item_name = "your item"  # Default fallback
        if match:
            from app.repositories.lost_item_repository import LostItemRepository
            lost_repo = LostItemRepository(db)
            lost_item = await lost_repo.get_by_id(match.lost_item_id)
            if lost_item:
                item_name = lost_item.title
        
        await notif_service.notify_claim_submitted(user_id, item_name, claim.id)

        # Alert the founder that a new claim was submitted
        from app.repositories.user_repository import UserRepository
        from app.services.email_service import email_service
        claimant = await UserRepository(db).get_by_id(user_id)
        confidence = float(match.confidence_score) * 100 if match else None
        email_service.send_founder_claim_alert(
            event="submitted",
            claimant_name=claimant.full_name if claimant else "A user",
            item_name=item_name,
            confidence=confidence,
            review_url=f"{settings.FRONTEND_BASE_URL}/admin/claims/{claim.id}",
        )
        return ClaimResponse.model_validate(claim)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ConflictException as e:
        raise http_conflict(e.message)


@router.get(
    "/my",
    response_model=ClaimListResponse,
    summary="Get my claims",
)
async def get_my_claims(
    payload: TokenPayload,
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[ClaimStatus] = None,
):
    user_id = uuid.UUID(payload["sub"])
    service = ClaimService(db)
    claims = await service.get_user_claims(user_id, skip, limit, status)
    return ClaimListResponse(
        claims=[ClaimResponse.model_validate(c) for c in claims],
        total=len(claims), skip=skip, limit=limit,
    )


@router.get(
    "/{claim_id}",
    response_model=ClaimResponse,
    summary="Get claim detail",
)
async def get_claim(claim_id: uuid.UUID, payload: TokenPayload, db: DBSession):
    from app.core.exceptions import NotFoundException, ForbiddenException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = ClaimService(db)
        claim = await service.get_by_id(claim_id, user_id)
        return ClaimResponse.model_validate(claim)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)


@router.post(
    "/{claim_id}/approve",
    response_model=ClaimResponse,
    summary="Approve a claim (admin/org)",
)
async def approve_claim(
    claim_id: uuid.UUID,
    data: ClaimReviewRequest,
    payload: TokenPayload,
    db: DBSession,
):
    from app.core.exceptions import NotFoundException, ValidationException
    if payload.get("role") not in ["admin", "organization"]:
        raise http_forbidden("Admin or organization access required")
    try:
        reviewer_id = uuid.UUID(payload["sub"])
        service = ClaimService(db)
        claim = await service.approve_claim(claim_id, reviewer_id, data.admin_notes)
        notif_service = NotificationService(db)
        # Get match item name for notification
        from app.repositories.match_repository import MatchRepository
        match_repo = MatchRepository(db)
        match = await match_repo.get_by_id(claim.match_id)
        item_name = "your item"  # Default fallback
        if match:
            from app.repositories.lost_item_repository import LostItemRepository
            lost_repo = LostItemRepository(db)
            lost_item = await lost_repo.get_by_id(match.lost_item_id)
            if lost_item:
                item_name = lost_item.title
        
        await notif_service.notify_claim_approved(claim.claimant_id, item_name, claim_id)

        # Alert the founder that a claim was approved
        from app.repositories.user_repository import UserRepository
        from app.services.email_service import email_service
        user_repo = UserRepository(db)
        claimant = await user_repo.get_by_id(claim.claimant_id)
        reviewer = await user_repo.get_by_id(reviewer_id)
        email_service.send_founder_claim_alert(
            event="approved",
            claimant_name=claimant.full_name if claimant else "A user",
            item_name=item_name,
            reviewer_name=reviewer.full_name if reviewer else None,
            review_url=f"{settings.FRONTEND_BASE_URL}/admin/claims/{claim_id}",
        )
        return ClaimResponse.model_validate(claim)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ValidationException as e:
        raise http_bad_request(e.message)


@router.post(
    "/{claim_id}/reject",
    response_model=ClaimResponse,
    summary="Reject a claim (admin/org)",
)
async def reject_claim(
    claim_id: uuid.UUID,
    data: ClaimRejectRequest,
    payload: TokenPayload,
    db: DBSession,
):
    from app.core.exceptions import NotFoundException, ValidationException
    if payload.get("role") not in ["admin", "organization"]:
        raise http_forbidden("Admin or organization access required")
    try:
        reviewer_id = uuid.UUID(payload["sub"])
        service = ClaimService(db)
        claim = await service.reject_claim(
            claim_id, reviewer_id, data.rejection_reason, data.admin_notes
        )
        notif_service = NotificationService(db)
        # Get match item name for notification
        from app.repositories.match_repository import MatchRepository
        match_repo = MatchRepository(db)
        match = await match_repo.get_by_id(claim.match_id)
        item_name = "your item"  # Default fallback
        if match:
            from app.repositories.lost_item_repository import LostItemRepository
            lost_repo = LostItemRepository(db)
            lost_item = await lost_repo.get_by_id(match.lost_item_id)
            if lost_item:
                item_name = lost_item.title
        
        await notif_service.notify_claim_rejected(
            claim.claimant_id, item_name, claim_id, data.rejection_reason
        )

        # Alert the founder that a claim was rejected
        from app.repositories.user_repository import UserRepository
        from app.services.email_service import email_service
        user_repo = UserRepository(db)
        claimant = await user_repo.get_by_id(claim.claimant_id)
        reviewer = await user_repo.get_by_id(reviewer_id)
        email_service.send_founder_claim_alert(
            event="rejected",
            claimant_name=claimant.full_name if claimant else "A user",
            item_name=item_name,
            reviewer_name=reviewer.full_name if reviewer else None,
            reason=data.rejection_reason,
            review_url=f"{settings.FRONTEND_BASE_URL}/admin/claims/{claim_id}",
        )
        return ClaimResponse.model_validate(claim)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ValidationException as e:
        raise http_bad_request(e.message)


@router.post(
    "/{claim_id}/withdraw",
    response_model=MessageResponse,
    summary="Withdraw a claim",
)
async def withdraw_claim(
    claim_id: uuid.UUID, payload: TokenPayload, db: DBSession
):
    from app.core.exceptions import NotFoundException, ForbiddenException, ValidationException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = ClaimService(db)
        await service.withdraw_claim(claim_id, user_id)
        return MessageResponse(message="Claim withdrawn successfully")
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)
    except ValidationException as e:
        raise http_bad_request(e.message)
