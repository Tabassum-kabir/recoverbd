# backend/create_tables.py
import sys
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import engine, Base

# Import ALL models so Base registers them
from app.models.user import User
from app.models.organization import Organization
from app.models.lost_item import LostItem
from app.models.found_item import FoundItem
from app.models.image import Image
from app.models.match import Match
from app.models.claim import Claim
from app.models.notification import Notification
from app.models.audit_log import AuditLog


async def create_all_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("All tables created successfully!")
    tables = list(Base.metadata.tables.keys())
    print(f"Tables: {', '.join(tables)}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_all_tables())
