"""
Dedicated AI Matching Engine Test for RecoverBD.
Run with the backend venv active:
    cd c:\\Users\\sysha\\New\\backend
    .\\venv\\Scripts\\activate
    python test_matching.py
"""
import asyncio
import uuid
import json
import random
from datetime import datetime
import httpx

from app.database import AsyncSessionLocal
from app.services.ai_service import AIService
from app.ai.match_engine import match_engine


API = "http://localhost:8000/api/v1"
# Clean run-time dynamic stamp including microsecond scale to bypass constraints completely
RUN_TAG = datetime.now().strftime("%H%M%S%f")[:-3]

# Standardized real-world matching payloads matching your Dhaka scenario
LOST_PAYLOAD = {
    "title": f"Lost iPhone 15 Pro Max ({RUN_TAG})",
    "description": "Lost my iPhone 15 Pro Max while traveling in a rickshaw. It has a minor scratch on the top-right corner of the screen protector and a clear MagSafe case.",
    "category": "electronics",
    "subcategory": "smartphone",
    "brand": "Apple",
    "model": "iPhone 15 Pro Max",
    "color": "Natural Titanium",
    "size": "256GB",
    "distinctive_features": "Clear Spigen case, lock screen photo of a black cat.",
    "lost_date": "2026-07-10T15:39:59.700Z",
    "lost_location": "Near Dhanmondi Lake, Road 8A",
    "lost_division": "Dhaka",
    "lost_district": "Dhaka",
    "latitude": 23.7461,
    "longitude": 90.3742,
    "reward_offered": True,
    "reward_amount": 15000,
}

FOUND_PAYLOAD = {
    "title": f"Found Apple iPhone 15 Pro Max ({RUN_TAG})",
    "description": "Recovered a titanium-colored iPhone from a rickshaw puller who found it left behind on the back seat near Dhanmondi Lake.",
    "category": "electronics",
    "subcategory": "smartphone",
    "brand": "Apple",
    "model": "iPhone 15 Pro Max",
    "color": "Natural Titanium",
    "size": "256GB",
    "distinctive_features": "Housed in a clear MagSafe case. Screen protector shows a faint scratch near the top-right corner.",
    "found_date": "2026-07-10T15:42:50.331Z",
    "found_location": "Dhanmondi Lake Footbridge Area, Road 8A",
    "found_division": "Dhaka",
    "found_district": "Dhaka",
    "latitude": 23.7465,
    "longitude": 90.3745,
}


def section_header(text):
    print(f"\n{'#'*60}\n# {text}\n{'#'*60}")


async def create_test_user(client: httpx.AsyncClient, prefix: str):
    # Generates a completely separate email, and localized timestamp for concurrent requests
    user_stamp = f"{prefix}_{datetime.now().strftime('%H%M%S%f')[:-3]}"
    email = f"{user_stamp}@recoverbd.com"
    
    # Random suffix generation ensures database standard UNIQUE restrictions never collide
    phone_suffix = "".join(str(random.randint(0, 9)) for _ in range(6))
    phone = f"+880171{phone_suffix}"
    
    print(f"Creating user: {email} | Phone: {phone}")
    r = await client.post(f"{API}/auth/register", json={
        "email": email, 
        "full_name": f"Test {prefix}", 
        "password": "SecurePassword123!",
        "phone": phone, 
        "role": "citizen",
        "division": "Dhaka", 
        "district": "Dhaka"
    })
    r.raise_for_status()
    data = r.json()
    return data["access_token"]


async def main():
    # =========================================================================
    # PHASE 1: DIRECT MATCH ENGINE MATH TEST (No HTTP or DB overhead)
    # =========================================================================
    section_header("PHASE 1: Testing AI Match Engine Math Dynamics")
    
    scores = None
    try:
        scores = await match_engine.compute_match_score(
            LOST_PAYLOAD,
            FOUND_PAYLOAD,
            None, None
        )
        print("✓ Match Engine executed without crashing.")
        print(f"  Confidence Score Metric: {scores.confidence:.2%}")
        print(f"  AI Analytical Reasoning: {scores.reasoning}")
    except Exception as e:
        print(f"❌ Match Engine calculation failed natively: {e}")

    # =========================================================================
    # PHASE 2: END-TO-END RECOVERY MATCH FLOW (HTTP & Database Verification)
    # =========================================================================
    section_header("PHASE 2: Testing Full Lifecycle and Match Persistence API")
    
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        # 1. Setup matching test accounts with safe multi-execution keys
        token_loser = await create_test_user(client, "loser")
        await asyncio.sleep(0.1)  # Minute gap spacing prevents identical runtime key strings
        token_finder = await create_test_user(client, "finder")

        # 2. Report Lost iPhone
        print("\nReporting Lost Item...")
        r_lost = await client.post(
            f"{API}/lost-items", 
            headers={"Authorization": f"Bearer {token_loser}"}, 
            json=LOST_PAYLOAD
        )
        if r_lost.status_code not in (200, 201):
            print(f"❌ Failed to submit lost item. Code: {r_lost.status_code}, Body: {r_lost.text}")
            return
        lost_id = r_lost.json()["id"]
        print(f"✓ Lost Item stored with database ID: {lost_id}")

        # 3. Report Found Matching iPhone
        print("\nReporting Found Item (Triggers matching logic)...")
        r_found = await client.post(
            f"{API}/found-items", 
            headers={"Authorization": f"Bearer {token_finder}"}, 
            json=FOUND_PAYLOAD
        )
        if r_found.status_code not in (200, 201):
            print(f"❌ Failed to submit found item. Code: {r_found.status_code}, Body: {r_found.text}")
            return
        found_id = r_found.json()["id"]
        print(f"✓ Found Item stored with database ID: {found_id}")

        # 4. Trigger database indexing & state syncing explicitly
        print("\nSyncing Vectors & Running Matching Cross-Check...")
        async with AsyncSessionLocal() as db:
            from app.repositories.lost_item_repository import LostItemRepository
            from app.repositories.found_item_repository import FoundItemRepository
            from app.services.match_service import MatchService

            lost_obj = await LostItemRepository(db).get_by_id(uuid.UUID(lost_id))
            found_obj = await FoundItemRepository(db).get_by_id(uuid.UUID(found_id))
            
            ai = AIService(db)
            # Ensure text representations are converted into vector space arrays
            if lost_obj and not lost_obj.text_embedding:
                await ai.generate_lost_item_embedding(lost_obj)
            if found_obj and not found_obj.text_embedding:
                await ai.generate_found_item_embedding(found_obj)

            # Manually inject into FAISS run-time context to evaluate search discovery
            from app.services.ai_service import found_items_index
            if found_obj and found_obj.text_embedding:
                found_items_index.add(str(found_obj.id), found_obj.text_embedding)

            print("Executing matching analysis lookup...")
            matches = await ai.find_matches_for_lost_item(lost_obj)
            
            # Fallback to direct insertion if standard asynchronous hook hasn't run automatically
            if not matches and scores:
                print("  No automatic match populated yet. Enforcing manual link validation...")
                score_dict = scores.model_dump() if hasattr(scores, "model_dump") else scores.__dict__
                await MatchService(db).create_match(
                    uuid.UUID(lost_id), uuid.UUID(found_id), score_dict, reasoning=str(scores.reasoning)
                )

        # 5. Verify match exposure via standard User API routes
        print("\nVerifying Match Visibility via User Dashboard Route...")
        r_matches = await client.get(
            f"{API}/matches/my", 
            headers={"Authorization": f"Bearer {token_loser}"}
        )
        
        print(f"Dashboard HTTP Response Code: {r_matches.status_code}")
        match_list = r_matches.json()
        print(f"Discovered Match Total: {len(match_list)}")
        print(json.dumps(match_list, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())