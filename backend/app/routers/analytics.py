# backend/app/routers/analytics.py
from fastapi import APIRouter
from sqlalchemy import select, func
from app.core.dependencies import DBSession
from app.models.lost_item import LostItem, ItemStatus, ItemCategory
from app.models.found_item import FoundItem, FoundItemStatus
from app.models.match import Match, MatchStatus
from app.models.claim import Claim, ClaimStatus
from app.models.user import User

router = APIRouter()


@router.get("/summary", summary="Platform summary statistics")
async def get_summary(db: DBSession):
    async def count(model, condition=None):
        q = select(func.count(model.id))
        if condition is not None:
            q = q.where(condition)
        result = await db.execute(q)
        return result.scalar_one()

    total_users = await count(User)
    total_lost = await count(LostItem)
    total_found = await count(FoundItem)
    total_matches = await count(Match)
    confirmed_matches = await count(Match, Match.status == MatchStatus.CONFIRMED)
    approved_claims = await count(Claim, Claim.status == ClaimStatus.APPROVED)
    recovered_items = await count(LostItem, LostItem.status == ItemStatus.RECOVERED)

    recovery_rate = (
        round(recovered_items / total_lost * 100, 2) if total_lost > 0 else 0.0
    )

    return {
        "total_users": total_users,
        "total_lost_items": total_lost,
        "total_found_items": total_found,
        "total_matches": total_matches,
        "confirmed_matches": confirmed_matches,
        "approved_claims": approved_claims,
        "recovered_items": recovered_items,
        "recovery_rate_percent": recovery_rate,
    }


@router.get("/categories", summary="Items by category")
async def get_by_category(db: DBSession):
    lost_result = await db.execute(
        select(LostItem.category, func.count(LostItem.id))
        .group_by(LostItem.category)
        .order_by(func.count(LostItem.id).desc())
    )
    found_result = await db.execute(
        select(FoundItem.category, func.count(FoundItem.id))
        .group_by(FoundItem.category)
        .order_by(func.count(FoundItem.id).desc())
    )
    return {
        "lost_by_category": [
            {"category": row[0], "count": row[1]} for row in lost_result.all()
        ],
        "found_by_category": [
            {"category": row[0], "count": row[1]} for row in found_result.all()
        ],
    }


@router.get("/locations", summary="Items by division/district")
async def get_by_location(db: DBSession):
    lost_result = await db.execute(
        select(LostItem.lost_division, func.count(LostItem.id))
        .where(LostItem.lost_division.isnot(None))
        .group_by(LostItem.lost_division)
        .order_by(func.count(LostItem.id).desc())
        .limit(10)
    )
    found_result = await db.execute(
        select(FoundItem.found_division, func.count(FoundItem.id))
        .where(FoundItem.found_division.isnot(None))
        .group_by(FoundItem.found_division)
        .order_by(func.count(FoundItem.id).desc())
        .limit(10)
    )
    return {
        "lost_by_division": [
            {"division": row[0], "count": row[1]} for row in lost_result.all()
        ],
        "found_by_division": [
            {"division": row[0], "count": row[1]} for row in found_result.all()
        ],
    }
