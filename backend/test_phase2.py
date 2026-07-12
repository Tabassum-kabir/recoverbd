# backend/test_phase2.py
import sys
import os

# Add backend root to path explicitly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print(f"Python path: {sys.path[0]}")
print(f"Files in app/: {os.listdir('app')}")

try:
    from app.config import settings
    print(f"[OK] config - App: {settings.APP_NAME}")
except Exception as e:
    print(f"[FAIL] config: {e}")

try:
    from app.database import Base, get_db
    print("[OK] database")
except Exception as e:
    print(f"[FAIL] database: {e}")

try:
    from app.models.base import BaseModel
    print("[OK] models.base")
except Exception as e:
    print(f"[FAIL] models.base: {e}")

try:
    from app.core.security import hash_password, create_access_token
    pw = hash_password("testpassword")
    token = create_access_token("test-id", extra_claims={"role": "citizen"})
    print(f"[OK] security - hash: {pw[:15]}... token: {token[:20]}...")
except Exception as e:
    print(f"[FAIL] security: {e}")

try:
    from app.core.exceptions import NotFoundException
    print("[OK] exceptions")
except Exception as e:
    print(f"[FAIL] exceptions: {e}")

try:
    from app.core.dependencies import DBSession
    print("[OK] dependencies")
except Exception as e:
    print(f"[FAIL] dependencies: {e}")

print("\nDone.")
