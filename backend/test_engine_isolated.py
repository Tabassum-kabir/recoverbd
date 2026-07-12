"""
Isolated AI Matching Engine Logic Test for RecoverBD.
This script checks the core AI reasoning and score dynamics without DB or HTTP overhead.

Run with the backend venv active:
    cd c:\\Users\\sysha\\New\\backend
    .\\venv\\Scripts\\activate
    python test_engine_isolated.py
"""
import asyncio
from app.ai.match_engine import match_engine

def print_separator(title):
    print(f"\n{'='*70}")
    print(f" TEST CASE: {title}")
    print(f"{'='*70}")

async def run_isolated_tests():
    # -------------------------------------------------------------------------
    # TEST CASE 1: Near Perfect Match (The Dhaka iPhone Scenario)
    # -------------------------------------------------------------------------
    print_separator("1. High-Confidence Target Match (iPhone 15 Pro Max)")
    
    lost_1 = {
        "title": "Lost iPhone 15 Pro Max",
        "description": "Lost my iPhone 15 Pro Max while traveling in a rickshaw. It has a minor scratch on the top-right corner of the screen protector and a clear MagSafe case.",
        "category": "electronics", "subcategory": "smartphone", "brand": "Apple", "model": "iPhone 15 Pro Max",
        "color": "Natural Titanium", "size": "256GB", "distinctive_features": "Clear Spigen case, lock screen photo of a black cat.",
        "lost_location": "Near Dhanmondi Lake, Road 8A", "lost_division": "Dhaka", "lost_district": "Dhaka"
    }

    found_1 = {
        "title": "Found Apple iPhone 15 Pro Max",
        "description": "Recovered a titanium-colored iPhone from a rickshaw puller who found it left behind on the back seat near Dhanmondi Lake.",
        "category": "electronics", "subcategory": "smartphone", "brand": "Apple", "model": "iPhone 15 Pro Max",
        "color": "Natural Titanium", "size": "256GB", "distinctive_features": "Housed in a clear MagSafe case. Screen protector shows a faint scratch near the top-right corner.",
        "found_location": "Dhanmondi Lake Footbridge Area, Road 8A", "found_division": "Dhaka", "found_district": "Dhaka"
    }

    try:
        res1 = await match_engine.compute_match_score(lost_1, found_1, None, None)
        print(f"🔹 Confidence Score: {res1.confidence:.2%}")
        print(f"🔹 Reason: {res1.reasoning}")
    except Exception as e:
        print(f"❌ Calculation crashed: {e}")


    # -------------------------------------------------------------------------
    # TEST CASE 2: Partial/Ambiguous Match (Sony Headphones vs Generic Headphones)
    # -------------------------------------------------------------------------
    print_separator("2. Partial Match (Sony WH-1000XM4 Headphones)")
    
    lost_2 = {
        "title": "Black Sony WH-1000XM4 Headphones",
        "description": "Left my black Sony over-ear noise canceling headphones sitting on a bench.",
        "category": "electronics", "subcategory": "headphones", "brand": "Sony", "model": "WH-1000XM4",
        "color": "Black", "lost_location": "Gulshan-2 Circle", "lost_division": "Dhaka", "lost_district": "Dhaka"
    }

    found_2 = {
        "title": "Sony Black Headphones Found",
        "description": "Found a pair of black wireless audio headphones left behind near the park grass.",
        "category": "electronics", "subcategory": "headphones", "brand": "Sony", "model": "Unknown",
        "color": "Black", "found_location": "Gulshan-2 Lake Park", "found_division": "Dhaka", "found_district": "Dhaka"
    }

    try:
        res2 = await match_engine.compute_match_score(lost_2, found_2, None, None)
        print(f"🔹 Confidence Score: {res2.confidence:.2%}")
        print(f"🔹 Reason: {res2.reasoning}")
    except Exception as e:
        print(f"❌ Calculation crashed: {e}")


    # -------------------------------------------------------------------------
    # TEST CASE 3: Complete Mismatch (Different Categories & Locations)
    # -------------------------------------------------------------------------
    print_separator("3. Absolute Negative Match Cross-Check (Keys vs Electronics)")
    
    lost_3 = {
        "title": "black keys",
        "category": "KEYS", "lost_location": "narayanganj", "lost_division": "narayanganj", "lost_district": "narayanganj"
    }

    found_3 = found_2 # Reusing the Sony Headphones payload from Case 2

    try:
        res3 = await match_engine.compute_match_score(lost_3, found_3, None, None)
        print(f"🔹 Confidence Score: {res3.confidence:.2%}")
        print(f"🔹 Reason: {res3.reasoning}")
    except Exception as e:
        print(f"❌ Calculation crashed: {e}")

if __name__ == "__main__":
    asyncio.run(run_isolated_tests())