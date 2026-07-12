"""
End-to-end smoke test for RecoverBD.
Run with the backend venv active:
    cd c:\\Users\\sysha\\New\\backend
    .\\venv\\Scripts\\activate
    python test_e2e.py
"""
import asyncio
import uuid
import json
from datetime import datetime

import httpx

from app.database import AsyncSessionLocal
from app.services.match_service import MatchService
from app.services.ai_service import AIService


API = "http://localhost:8000/api/v1"
RUN_TAG = datetime.now().strftime("%H%M%S%f")[:-3]  # unique per run


def hr(t): print(f"\n{'='*60}\n{t}\n{'='*60}")


async def register_and_login(client: httpx.AsyncClient, email: str, name: str, pwd: str, phone: str):
    hr(f"Register {email}")
    r = await client.post(f"{API}/auth/register", json={
        "email": email, "full_name": name, "password": pwd,
        "phone": phone, "role": "citizen",
        "division": "Dhaka", "district": "Dhaka",
    })
    r.raise_for_status()
    data = r.json()
    print(f"  user_id={data['user']['id']}")
    return data["access_token"], data["user"]["id"]


async def main():
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        token_a, user_a = await register_and_login(
            client, f"alice+{RUN_TAG}@example.com", "Alice Rahman", "Alice12345",
            f"+880171{RUN_TAG[:6]}")
        token_b, user_b = await register_and_login(
            client, f"bob+{RUN_TAG}@example.com", "Bob Hossain", "Bob123456",
            f"+880172{RUN_TAG[:6]}")

        hr("User A posts a LOST item")
        r_lost = await client.post(f"{API}/lost-items",
            headers={"Authorization": f"Bearer {token_a}"},
            json={
                "title": "Black Sony WH-1000XM4 Headphones",
                "description": "Lost black Sony WH-1000XM4 wireless noise-cancelling headphones near Gulshan-2. Small scratch on right ear cup and red sticker on the case.",
                "category": "electronics",
                "subcategory": "headphones",
                "brand": "Sony", "model": "WH-1000XM4",
                "color": "black",
                "distinctive_features": "Scratch on right ear cup, red sticker on case",
                "lost_date": "2026-07-08T10:00:00",
                "lost_location": "Gulshan-2 Circle, Dhaka",
                "lost_division": "Dhaka", "lost_district": "Dhaka",
                "latitude": 23.7925, "longitude": 90.4078,
                "reward_offered": True, "reward_amount": 1500,
            })
        print(f"  HTTP {r_lost.status_code}")
        print(f"  body: {r_lost.text[:500]}")
        lost = r_lost.json()
        lost_id = lost["id"]
        print(f"  lost_id={lost_id}")

        hr("User B posts a FOUND item that should match")
        r_found = await client.post(f"{API}/found-items",
            headers={"Authorization": f"Bearer {token_b}"},
            json={
                "title": "Sony Black Headphones Found",
                "description": "Found black Sony wireless headphones near Gulshan-2. Right ear cup has a small scratch. Carrying case has a red sticker.",
                "category": "electronics",
                "subcategory": "headphones",
                "brand": "Sony", "model": "WH-1000XM4",
                "color": "black",
                "distinctive_features": "Scratch on right ear cup, red sticker on case",
                "found_date": "2026-07-08T18:30:00",
                "found_location": "Gulshan-2 Lake Park, Dhaka",
                "found_division": "Dhaka", "found_district": "Dhaka",
                "latitude": 23.7930, "longitude": 90.4080,
            })
        print(f"  HTTP {r_found.status_code}")
        print(f"  body: {r_found.text[:500]}")
        found = r_found.json()
        found_id = found["id"]
        print(f"  found_id={found_id}")

        hr("Running AI match engine in-process")
        async with AsyncSessionLocal() as db:
            from app.repositories.lost_item_repository import LostItemRepository
            from app.repositories.found_item_repository import FoundItemRepository
            lost_obj = await LostItemRepository(db).get_by_id(uuid.UUID(lost_id))
            found_obj = await FoundItemRepository(db).get_by_id(uuid.UUID(found_id))
            try:
                ai = AIService(db)
                # Ensure both items have text embeddings
                if not lost_obj.text_embedding:
                    await ai.generate_lost_item_embedding(lost_obj)
                if found_obj and not found_obj.text_embedding:
                    await ai.generate_found_item_embedding(found_obj)

                # Re-sync the FAISS index with the found-item embedding
                from app.services.ai_service import found_items_index
                if found_obj and found_obj.text_embedding:
                    found_items_index.add(str(found_obj.id), found_obj.text_embedding)

                matches = await ai.find_matches_for_lost_item(lost_obj)
                if matches:
                    for m in matches:
                        print(f"  match={m.id}  confidence={m.confidence_score:.2%}")
                        print(f"    text={m.text_similarity:.2%}  loc={m.location_similarity:.2%}  cat={m.category_similarity:.2%}")
                        print(f"    reasoning: {m.ai_reasoning}")
                else:
                    print("  find_matches_for_lost_item returned 0 -- trying direct engine score")
                    from app.ai.match_engine import match_engine
                    scores = await match_engine.compute_match_score(
                        ai._item_to_dict(lost_obj, "lost"),
                        ai._item_to_dict(found_obj, "found"),
                        None, None,
                    )
                    print(f"  scores.confidence={scores.confidence:.2%}")
                    print(f"  reasoning: {scores.reasoning}")
                    score_dict = scores.model_dump() if hasattr(scores, "model_dump") else scores.__dict__
                    match = await MatchService(db).create_match(
                        uuid.UUID(lost_id), uuid.UUID(found_id),
                        score_dict,
                        reasoning=str(scores.reasoning),
                    )
                    print(f"  match created id={match.id}  confidence={match.confidence_score:.2%}")
            except AttributeError as e:
                print(f"  AIService API mismatch: {e}")
                print(f"  See app/services/ai_service.py for the actual method names.")

        hr("List matches via API (as User A)")
        r = await client.get(f"{API}/matches/my",
            headers={"Authorization": f"Bearer {token_a}"})
        print(f"  HTTP {r.status_code}")
        print(json.dumps(r.json(), indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())