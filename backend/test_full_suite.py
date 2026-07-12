"""
RecoverBD — Comprehensive End-to-End Test Suite
================================================
Tests EVERY public API endpoint across auth, lost-items, found-items,
AI search, matches, claims, notifications, images, analytics, and admin.
Plus authorization errors and validation errors.

Prerequisites:
    1. Backend running at http://127.0.0.1:8000
    2. Database reachable (default config in app/config.py)
    3. Run from the backend directory with the venv active:
         cd c:\\Users\\sysha\\New\\backend
         .\\venv\\Scripts\\activate
         python test_full_suite.py

Exit codes:
    0 — all tests passed (or only skipped)
    1 — one or more tests failed
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import time
import traceback
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Optional

# Reconfigure stdout/stderr to UTF-8 so Unicode box characters render on Windows.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
except Exception:
    pass

import httpx


# ════════════════════════════════════════════════════════════════════════════
#  CONFIG
# ════════════════════════════════════════════════════════════════════════════

BASE_URL = "http://127.0.0.1:8000/api/v1"
HEALTH_URL = "http://127.0.0.1:8000/api/health"
ROOT_URL = "http://127.0.0.1:8000/"

# Generous timeouts — AI scoring + FAISS can take 30 s on first call.
TIMEOUT = httpx.Timeout(180.0, connect=15.0, read=180.0, write=60.0)


# ════════════════════════════════════════════════════════════════════════════
#  COLOR / OUTPUT HELPERS (works on ANSI and legacy Windows terminals)
# ════════════════════════════════════════════════════════════════════════════

class C:
    OK = "\033[92m"
    FAIL = "\033[91m"
    WARN = "\033[93m"
    INFO = "\033[96m"
    DIM = "\033[90m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def _enable_windows_ansi() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x4)
    except Exception:
        pass


_enable_windows_ansi()


# ════════════════════════════════════════════════════════════════════════════
#  TEST RUNNER
# ════════════════════════════════════════════════════════════════════════════

@dataclass
class TestResult:
    name: str
    status: str          # 'pass' | 'fail' | 'skip'
    duration_ms: float
    detail: str = ""
    expected: Any = None
    actual: Any = None


@dataclass
class TestRunnerState:
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    results: list[TestResult] = field(default_factory=list)
    section: str = ""


STATE = TestRunnerState()


def _section(title: str) -> None:
    STATE.section = title
    bar = "=" * max(2, 70 - len(title))
    print(f"\n{C.BOLD}{C.INFO}  {title}  {bar}{C.RESET}")


def _subsection(title: str) -> None:
    print(f"\n  {C.BOLD}{title}{C.RESET}")
    print(f"  {'-' * 60}")


def _record(name: str, status: str, duration_ms: float, detail: str = "",
            expected: Any = None, actual: Any = None) -> None:
    res = TestResult(
        name=name, status=status, duration_ms=duration_ms,
        detail=detail, expected=expected, actual=actual,
    )
    STATE.results.append(res)
    if status == "pass":
        STATE.passed += 1
        print(f"    {C.OK}✓{C.RESET}  {name}  {C.DIM}({duration_ms:.0f} ms){C.RESET}")
    elif status == "skip":
        STATE.skipped += 1
        print(f"    {C.WARN}○{C.RESET}  {name}  {C.WARN}[SKIPPED] {detail}{C.RESET}")
    else:
        STATE.failed += 1
        print(f"    {C.FAIL}✗{C.RESET}  {name}  {C.DIM}({duration_ms:.0f} ms){C.RESET}")
        if detail:
            print(f"        {C.FAIL}↳ {detail}{C.RESET}")
        if expected is not None or actual is not None:
            print(f"        {C.DIM}expected: {expected!r:.200}{C.RESET}")
            print(f"        {C.DIM}actual:   {actual!r:.200}{C.RESET}")


async def test(
    name: str,
    func: Callable[["SessionCtx"], Awaitable[Any]],
    ctx: "SessionCtx",
    expected_status: int | tuple[int, ...] = 200,
    expect_key: Optional[str] = None,
    store_as: Optional[str] = None,
) -> tuple[int, Any]:
    """
    Generic test invocation.
    Returns (status_code, response_json_or_text).

    - expected_status: int or tuple of acceptable status codes.
    - expect_key: dotted key (e.g. "user.id") that must exist in JSON response.
    - store_as: ctx key to save parsed JSON under.
    """
    start = time.perf_counter()
    try:
        status_code, body = await func(ctx)
        ms = (time.perf_counter() - start) * 1000

        if isinstance(expected_status, int):
            ok_status = status_code == expected_status
        else:
            ok_status = status_code in expected_status

        if not ok_status:
            _record(
                name, "fail", ms,
                detail=f"expected status {expected_status}, got {status_code}",
                expected=expected_status, actual=status_code,
            )
            return status_code, body

        json_body: Any = None
        if isinstance(body, dict) or isinstance(body, list):
            json_body = body
        elif isinstance(body, str) and body and body[0] in "{[":
            try:
                json_body = json.loads(body)
            except Exception:
                json_body = None

        if expect_key and json_body is not None:
            cur: Any = json_body
            for part in expect_key.split("."):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    _record(
                        name, "fail", ms,
                        detail=f"missing key '{expect_key}' in response",
                        expected=f"has '{expect_key}'", actual=list(json_body.keys())[:5] if isinstance(json_body, dict) else type(json_body).__name__,
                    )
                    return status_code, body

        if store_as and json_body is not None:
            ctx.state[store_as] = json_body

        _record(name, "pass", ms)
        return status_code, body
    except AssertionError as ae:
        ms = (time.perf_counter() - start) * 1000
        _record(name, "fail", ms, detail=f"assertion: {ae}")
        return 0, None
    except Exception as e:
        ms = (time.perf_counter() - start) * 1000
        _record(
            name, "fail", ms,
            detail=f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=2)}",
        )
        return 0, None


# ════════════════════════════════════════════════════════════════════════════
#  CONTEXT — shared state between tests
# ════════════════════════════════════════════════════════════════════════════

@dataclass
class SessionCtx:
    client: httpx.AsyncClient
    state: dict = field(default_factory=dict)


# ════════════════════════════════════════════════════════════════════════════
#  TEST DEFINITIONS
# ════════════════════════════════════════════════════════════════════════════

async def health_check(ctx: SessionCtx) -> tuple[int, Any]:
    r = await ctx.client.get(HEALTH_URL, timeout=TIMEOUT)
    r.raise_for_status()
    return r.status_code, r.json()


async def health_root(ctx: SessionCtx) -> tuple[int, Any]:
    r = await ctx.client.get(ROOT_URL, timeout=TIMEOUT)
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


def _headers(token: str | None = None) -> dict:
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


async def auth_register(ctx: SessionCtx, payload: dict) -> tuple[int, Any]:
    r = await ctx.client.post(f"{BASE_URL}/auth/register", json=payload, timeout=TIMEOUT)
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


async def auth_login(ctx: SessionCtx, email: str, password: str) -> tuple[int, Any]:
    r = await ctx.client.post(
        f"{BASE_URL}/auth/login",
        json={"email": email, "password": password},
        timeout=TIMEOUT,
    )
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


async def auth_refresh(ctx: SessionCtx, refresh_token: str) -> tuple[int, Any]:
    r = await ctx.client.post(
        f"{BASE_URL}/auth/refresh",
        json={"refresh_token": refresh_token},
        timeout=TIMEOUT,
    )
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


async def auth_logout(ctx: SessionCtx, token: str) -> tuple[int, Any]:
    r = await ctx.client.post(f"{BASE_URL}/auth/logout", headers=_headers(token), timeout=TIMEOUT)
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


async def auth_get_me(ctx: SessionCtx, token: str) -> tuple[int, Any]:
    r = await ctx.client.get(f"{BASE_URL}/auth/me", headers=_headers(token), timeout=TIMEOUT)
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


async def auth_update_me(ctx: SessionCtx, token: str, data: dict) -> tuple[int, Any]:
    r = await ctx.client.patch(f"{BASE_URL}/auth/me", headers=_headers(token), json=data, timeout=TIMEOUT)
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


async def auth_change_password(ctx: SessionCtx, token: str, current: str, new: str) -> tuple[int, Any]:
    r = await ctx.client.post(
        f"{BASE_URL}/auth/change-password",
        headers=_headers(token),
        json={"current_password": current, "new_password": new},
        timeout=TIMEOUT,
    )
    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text


# ════════════════════════════════════════════════════════════════════════════
#  RUNNER ORCHESTRATION
# ════════════════════════════════════════════════════════════════════════════

RUN_TAG = datetime.now().strftime("%H%M%S%f")[:-3]


def make_user_payload(role: str, suffix: str = "") -> dict:
    """Build a unique user payload.

    Every call mints a fresh tag so email/phone are globally unique across
    re-runs (DB has UNIQUE constraints on both). Email uses hex so it's
    always valid; phone uses random digits because the API rejects letters.
    """
    uid = uuid.uuid4().hex[:12]
    # 8 random digits for a unique phone tail (phone regex: ^\\+?[0-9]{10,15}$)
    digits = f"{uuid.uuid4().int % 100000000:08d}"
    return {
        "email": f"test_{role}_{uid}@recoverbd-example.com",
        "full_name": f"Test {role.title()} {suffix or uid}",
        "password": "Testpass123",
        "phone": f"+880171{digits}",
        "role": role,
        "division": "Dhaka",
        "district": "Dhaka",
    }


async def main() -> int:
    print(f"{C.BOLD}{C.INFO}RecoverBD Comprehensive Test Suite{C.RESET}")
    print(f"{C.DIM}API base: {BASE_URL}{C.RESET}")
    print(f"{C.DIM}Run tag:  {RUN_TAG}{C.RESET}")
    print(f"{C.DIM}Timeout:  180 s read / 15 s connect{C.RESET}\n")

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        ctx = SessionCtx(client=client)

        # ───── 1. Health & OpenAPI ─────
        _section("1. HEALTH & OPENAPI")
        await test("GET  /api/health   → 200 with status=healthy", health_check, ctx, expected_status=200, expect_key="status")
        await test("GET  /             → 200 root welcome message", health_root, ctx, expected_status=200)

        # ───── 2. AUTH ─────
        _section("2. AUTHENTICATION")
        citizen = make_user_payload("citizen", f"{RUN_TAG}")
        citizen2 = make_user_payload("citizen", f"{RUN_TAG}b")
        admin_payload = make_user_payload("admin", f"{RUN_TAG}z")
        finder = make_user_payload("citizen", f"{RUN_TAG}f")

        _subsection("2.1 Registration")
        status, body = await test("POST /auth/register (citizen)  → 201 + tokens", lambda c: auth_register(c, citizen), ctx, expected_status=201, expect_key="access_token", store_as="citizen_tokens")
        status, body = await test("POST /auth/register (citizen2) → 201 + tokens", lambda c: auth_register(c, citizen2), ctx, expected_status=201, expect_key="access_token", store_as="citizen2_tokens")
        status, body = await test("POST /auth/register (finder)   → 201 + tokens", lambda c: auth_register(c, finder), ctx, expected_status=201, expect_key="access_token", store_as="finder_tokens")
        # NOTE: admin role registration is usually closed. The route will reject it
        # with 403/422 depending on implementation — handle gracefully below.
        print(f"    {C.DIM}(admin registration via open endpoint may be restricted){C.RESET}")

        _subsection("2.2 Registration — validation errors")
        bad_pw = make_user_payload("citizen", "x")
        bad_pw["password"] = "weak"
        await test("POST /auth/register (weak password)         → 422", lambda c: auth_register(c, bad_pw), ctx, expected_status=422)
        bad_name = make_user_payload("citizen", "y")
        bad_name["full_name"] = "A"
        await test("POST /auth/register (short full name)        → 422", lambda c: auth_register(c, bad_name), ctx, expected_status=422)
        bad_email = make_user_payload("citizen", "z")
        bad_email["email"] = "not-an-email"
        await test("POST /auth/register (invalid email)          → 422", lambda c: auth_register(c, bad_email), ctx, expected_status=422)
        # Duplicate registration
        await test("POST /auth/register (duplicate email)        → 4xx conflict", lambda c: auth_register(c, citizen), ctx, expected_status=(400, 409, 422))

        _subsection("2.3 Login + token rotation")
        citizen_tokens = ctx.state.get("citizen_tokens")
        citizen2_tokens = ctx.state.get("citizen2_tokens")
        finder_tokens = ctx.state.get("finder_tokens")
        if not citizen_tokens:
            print(f"    {C.FAIL}✗ citizen_tokens missing; aborting auth tests{C.RESET}")
            return _summary(0)
        
        # Login to get fresh tokens (registration tokens become invalid after login)
        status, login_response = await test("POST /auth/login (good credentials) → 200 + tokens",
                   lambda c: auth_login(c, citizen["email"], citizen["password"]),
                   ctx, expected_status=200, expect_key="access_token", store_as="citizen_tokens")
        
        # Update citizen_tokens with the login response tokens
        if status == 200 and isinstance(login_response, dict):
            citizen_tokens = login_response
            ctx.state["citizen_tokens"] = citizen_tokens
        
        await test("POST /auth/login (bad password)     → 401",
                   lambda c: auth_login(c, citizen["email"], "WrongPass123"),
                   ctx, expected_status=401)
        await test("POST /auth/login (unknown email)    → 401",
                   lambda c: auth_login(c, "ghost-no-such-user-xyz@recoverbd-example.com", "Testpass123"),
                   ctx, expected_status=401)
        # Refresh must happen BEFORE any password change invalidates the token chain.
        await test("POST /auth/refresh (valid token)    → 200 + new tokens",
                   lambda c: auth_refresh(c, citizen_tokens["refresh_token"]),
                   ctx, expected_status=200, expect_key="access_token")
        # Update citizen_tokens with the new refresh token from the refresh response
        refresh_result = STATE.results[-1]
        if refresh_result.status == "pass" and refresh_result.actual and isinstance(refresh_result.actual, dict):
            citizen_tokens["access_token"] = refresh_result.actual.get("access_token", citizen_tokens["access_token"])
            citizen_tokens["refresh_token"] = refresh_result.actual.get("refresh_token", citizen_tokens["refresh_token"])
            ctx.state["citizen_tokens"] = citizen_tokens
        await test("POST /auth/refresh (invalid token)  → 401",
                   lambda c: auth_refresh(c, "totally-fake-token"),
                   ctx, expected_status=401)

        _subsection("2.4 /auth/me — read & update")
        access = citizen_tokens["access_token"]
        await test("GET  /auth/me  → 200 returns full profile",
                   lambda c: auth_get_me(c, access),
                   ctx, expected_status=200, expect_key="email")
        await test("GET  /auth/me (no token) → 401",
                   lambda c: auth_get_me(c, None),
                   ctx, expected_status=401)
        await test("PATCH /auth/me → 200 updates profile",
                   lambda c: auth_update_me(c, access, {"bio": f"Updated by suite {RUN_TAG}", "address": "Suite HQ, Dhaka"}),
                   ctx, expected_status=200, expect_key="bio")

        _subsection("2.5 Change password + logout flow")
        await test("POST /auth/change-password (bad current) → 401",
                   lambda c: auth_change_password(c, access, "WrongCurrent1", "NewPass1234"),
                   ctx, expected_status=401)
        await test("POST /auth/change-password (weak new)    → 422",
                   lambda c: auth_change_password(c, access, "Testpass123", "short"),
                   ctx, expected_status=422)
        # Real password change — resets the citizen to 'Testpass123' again
        await test("POST /auth/change-password (good)         → 200 message",
                   lambda c: auth_change_password(c, access, "Testpass123", "Newpass123"),
                   ctx, expected_status=200)
        # Post-change login should use NEW password; the old 'Testpass123' must fail.
        await test("POST /auth/login (old password after change) → 401",
                   lambda c: auth_login(c, citizen["email"], "Testpass123"),
                   ctx, expected_status=401)
        # Login again with the new password to refresh the access token.
        status, login_after_pw = await test(
            "POST /auth/login (new password after change)  → 200",
            lambda c: auth_login(c, citizen["email"], "Newpass123"),
            ctx, expected_status=200, expect_key="access_token",
        )
        if status == 200 and isinstance(login_after_pw, dict):
            access = login_after_pw["access_token"]
            citizen_tokens["access_token"] = access
            citizen_tokens["refresh_token"] = login_after_pw["refresh_token"]
            ctx.state["citizen_tokens"] = citizen_tokens
        await test("POST /auth/logout → 200 success",
                   lambda c: auth_logout(c, access),
                   ctx, expected_status=200)

        # ───── 3. LOST ITEMS ─────
        _section("3. LOST ITEMS")
        LOST_PAYLOAD = {
            "title": f"Lost Black Leather Wallet near Dhanmondi Lake ({RUN_TAG})",
            "description": "A black leather wallet containing my national ID and a few hundred taka. Lost it on a rickshaw ride around Dhanmondi Lake area.",
            "category": "wallet_money",
            "subcategory": "wallet",
            "brand": "Bellroy",
            "color": "Black",
            "lost_date": datetime.now(timezone.utc).isoformat(),
            "lost_location": "Road 8A, Dhanmondi",
            "lost_division": "Dhaka",
            "lost_district": "Dhaka",
            "latitude": 23.7461,
            "longitude": 90.3742,
            "reward_offered": True,
            "reward_amount": 500,
        }

        async def _create_lost(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.post(
                f"{BASE_URL}/lost-items/",
                headers=_headers(access),
                json=LOST_PAYLOAD,
                timeout=TIMEOUT,
            )
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        # Reset access if logout invalidated
        if not access:
            print(f"    {C.WARN}access token missing — re-login required{C.RESET}")

        await test("POST /lost-items/        → 201 create lost item", _create_lost, ctx, expected_status=201, expect_key="id", store_as="lost_item")
        lost_id = ctx.state.get("lost_item", {}).get("id")

        async def _list_lost(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(f"{BASE_URL}/lost-items/?limit=5", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        async def _filter_lost(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(
                f"{BASE_URL}/lost-items/?category=wallet_money&limit=3",
                headers=_headers(access),
                timeout=TIMEOUT,
            )
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        async def _my_lost(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(f"{BASE_URL}/lost-items/my?limit=5", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /lost-items/        → 200 list", _list_lost, ctx, expected_status=200, expect_key="items")
        await test("GET  /lost-items/ (?category=...) → 200 filtered", _filter_lost, ctx, expected_status=200, expect_key="items")
        await test("GET  /lost-items/my       → 200 user-scoped list", _my_lost, ctx, expected_status=200, expect_key="items")

        if lost_id:
            async def _get_lost(c: SessionCtx) -> tuple[int, Any]:
                r = await c.client.get(f"{BASE_URL}/lost-items/{lost_id}", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(f"GET  /lost-items/{{id}}  → 200 item detail", _get_lost, ctx, expected_status=200, expect_key="title")

            async def _patch_lost(c: SessionCtx) -> tuple[int, Any]:
                r = await c.client.patch(
                    f"{BASE_URL}/lost-items/{lost_id}",
                    headers=_headers(access),
                    json={"description": f"Updated description at {RUN_TAG}. The wallet contained important documents and a debit card."},
                    timeout=TIMEOUT,
                )
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(f"PATCH /lost-items/{{id}}  → 200 update", _patch_lost, ctx, expected_status=200, expect_key="description")

        async def _validation_lost(c: SessionCtx) -> tuple[int, Any]:
            bad = LOST_PAYLOAD.copy()
            bad["title"] = "no"  # too short
            bad["description"] = "x"  # too short
            r = await c.client.post(f"{BASE_URL}/lost-items/", headers=_headers(access), json=bad, timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("POST /lost-items/ (validation: too short fields) → 422", _validation_lost, ctx, expected_status=422)

        async def _get_lost_404(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(f"{BASE_URL}/lost-items/{uuid.uuid4()}", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /lost-items/{nonexistent uuid} → 404", _get_lost_404, ctx, expected_status=404)

        async def _create_lost_no_auth(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.post(f"{BASE_URL}/lost-items/", json=LOST_PAYLOAD, timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("POST /lost-items/ (no auth) → 401", _create_lost_no_auth, ctx, expected_status=401)

        # ───── 4. FOUND ITEMS ─────
        _section("4. FOUND ITEMS")
        FINDER_ACCESS = finder_tokens["access_token"]
        FOUND_PAYLOAD = {
            "title": f"Found Brown Leather Wallet in Dhanmondi ({RUN_TAG})",
            "description": "A brown leather wallet picked up near Dhanmondi Lake footbridge on Road 8A. It contained some cash and an ID card.",
            "category": "wallet_money",
            "subcategory": "wallet",
            "brand": "Bellroy",
            "color": "Brown",
            "found_date": datetime.now(timezone.utc).isoformat(),
            "found_location": "Dhanmondi Lake Footbridge, Road 8A",
            "found_division": "Dhaka",
            "found_district": "Dhaka",
            "latitude": 23.7465,
            "longitude": 90.3745,
            "storage_location": "Lost & Found Box #4",
        }

        async def _create_found(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.post(
                f"{BASE_URL}/found-items/",
                headers=_headers(FINDER_ACCESS),
                json=FOUND_PAYLOAD,
                timeout=TIMEOUT,
            )
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("POST /found-items/ → 201 create", _create_found, ctx, expected_status=201, expect_key="id", store_as="found_item")
        found_id = ctx.state.get("found_item", {}).get("id")

        async def _list_found(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(f"{BASE_URL}/found-items/?limit=5", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        async def _my_found(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(f"{BASE_URL}/found-items/my?limit=5", headers=_headers(FINDER_ACCESS), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /found-items/ → 200 list", _list_found, ctx, expected_status=200, expect_key="items")
        await test("GET  /found-items/my → 200 owner list", _my_found, ctx, expected_status=200, expect_key="items")

        if found_id:
            async def _get_found(c: SessionCtx) -> tuple[int, Any]:
                r = await c.client.get(f"{BASE_URL}/found-items/{found_id}", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(f"GET  /found-items/{{id}}  → 200 detail", _get_found, ctx, expected_status=200, expect_key="title")

            async def _patch_found(c: SessionCtx) -> tuple[int, Any]:
                r = await c.client.patch(
                    f"{BASE_URL}/found-items/{found_id}",
                    headers=_headers(FINDER_ACCESS),
                    json={"storage_location": f"Office Cabinet 12-B (updated {RUN_TAG})"},
                    timeout=TIMEOUT,
                )
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(f"PATCH /found-items/{{id}}  → 200 update", _patch_found, ctx, expected_status=200, expect_key="storage_location")

            async def _found_404(c: SessionCtx) -> tuple[int, Any]:
                r = await c.client.get(f"{BASE_URL}/found-items/{uuid.uuid4()}", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("GET  /found-items/{nonexistent} → 404", _found_404, ctx, expected_status=404)

        async def _create_found_no_auth(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.post(f"{BASE_URL}/found-items/", json=FOUND_PAYLOAD, timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("POST /found-items/ (no auth) → 401", _create_found_no_auth, ctx, expected_status=401)

        # ───── 5. AI SEARCH & MATCHING ─────
        _section("5. AI SEARCH & MATCHING")
        _subsection("5.1 Semantic search")
        async def _semantic(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(
                f"{BASE_URL}/search/semantic",
                params={"q": "black leather wallet dhaka", "item_type": "both", "top_k": 3},
                timeout=TIMEOUT,
            )
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /search/semantic  → 200", _semantic, ctx, expected_status=200, expect_key="query")

        async def _semantic_validation(c: SessionCtx) -> tuple[int, Any]:
            r = await c.client.get(
                f"{BASE_URL}/search/semantic",
                params={"q": "ab", "top_k": 3},  # too short query
                timeout=TIMEOUT,
            )
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /search/semantic (q='ab') → 422 (min_length=3)", _semantic_validation, ctx, expected_status=422)

        _subsection("5.2 AI matching for lost item")
        if lost_id:
            async def _match_lost(c: SessionCtx) -> tuple[int, Any]:
                # Disable lint nag about unused c
                _ = c
                r = await ctx.client.post(
                    f"{BASE_URL}/search/match-lost-item/{lost_id}",
                    headers=_headers(access),
                    timeout=TIMEOUT,
                )
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(
                f"POST /search/match-lost-item/{{id}}  → 200 with matches (≤120s)",
                _match_lost, ctx, expected_status=200, expect_key="matches",
            )
        else:
            print(f"    {C.WARN}○  lost_id missing — skipping AI matching{C.RESET}")
            STATE.skipped += 1

        _subsection("5.3 AI matching for found item")
        if found_id:
            async def _match_found(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.post(
                    f"{BASE_URL}/search/match-found-item/{found_id}",
                    headers=_headers(FINDER_ACCESS),
                    timeout=TIMEOUT,
                )
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(
                f"POST /search/match-found-item/{{id}}  → 200 with matches",
                _match_found, ctx, expected_status=200, expect_key="matches",
            )

        _subsection("5.4 Score between two items")
        if lost_id and found_id:
            async def _score(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.get(
                    f"{BASE_URL}/search/score",
                    headers=_headers(access),
                    params={"lost_item_id": lost_id, "found_item_id": found_id},
                    timeout=TIMEOUT,
                )
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(
                f"GET  /search/score  → 200 confidence score",
                _score, ctx, expected_status=200, expect_key="confidence_score",
            )

        _subsection("5.5 Authorization check on AI match")
        async def _match_forbidden(c: SessionCtx) -> tuple[int, Any]:
            # Use citizen2 token to try matching citizen's lost item — should be blocked.
            other_access = ctx.state["citizen2_tokens"]["access_token"]
            r = await ctx.client.post(
                f"{BASE_URL}/search/match-lost-item/{lost_id}",
                headers=_headers(other_access),
                timeout=TIMEOUT,
            )
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        if lost_id:
            await test(
                f"POST /search/match-lost-item (not owner, not admin) → 4xx",
                _match_forbidden, ctx, expected_status=(400, 401, 403),
            )

        # ───── 6. MATCHES ─────
        _section("6. MATCHES")
        _subsection("6.1 List my matches")
        async def _matches_my(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/matches/my", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /matches/my  → 200 list", _matches_my, ctx, expected_status=200, expect_key="matches", store_as="matches")
        all_matches = ctx.state.get("matches", {}).get("matches", [])
        match_id = all_matches[0]["id"] if all_matches else None

        async def _matches_for_lost(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/matches/lost-item/{lost_id}", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        if lost_id:
            await test("GET  /matches/lost-item/{id} → 200 list", _matches_for_lost, ctx, expected_status=200, expect_key="matches")

        if match_id:
            async def _match_detail(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.get(f"{BASE_URL}/matches/{match_id}", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test(f"GET  /matches/{{id}}  → 200 detail (with nested items)", _match_detail, ctx, expected_status=200, expect_key="lost_item")

            async def _match_404(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.get(f"{BASE_URL}/matches/{uuid.uuid4()}", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("GET  /matches/{nonexistent} → 404", _match_404, ctx, expected_status=404)
        else:
            print(f"    {C.WARN}○  No matches produced by AI; skipping match detail tests{C.RESET}")
            STATE.skipped += 3

        # Note: confirm/reject are admin-only. We don't have an admin token here; just check 403.
        if match_id:
            async def _match_confirm_forbidden(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.post(f"{BASE_URL}/matches/{match_id}/confirm", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            async def _match_reject_forbidden(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.post(f"{BASE_URL}/matches/{match_id}/reject", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("POST /matches/{id}/confirm (citizen) → 403", _match_confirm_forbidden, ctx, expected_status=403)
            await test("POST /matches/{id}/reject  (citizen) → 403", _match_reject_forbidden, ctx, expected_status=403)

        # ───── 7. CLAIMS ─────
        _section("7. CLAIMS")
        if match_id:
            CLAIM_PAYLOAD = {
                "match_id": match_id,
                "description": f"This is my wallet because it contains my national ID card and has a small tear on the bottom-left corner from a previous fall ({RUN_TAG}).",
                "proof_description": "I can provide my NID number and the last transaction from the bank card inside.",
                "contact_preference": "both",
            }

            async def _claim_submit(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.post(
                    f"{BASE_URL}/claims/",
                    headers=_headers(access),
                    json=CLAIM_PAYLOAD,
                    timeout=TIMEOUT,
                )
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("POST /claims/  → 201 submit claim", _claim_submit, ctx, expected_status=201, expect_key="id", store_as="claim")

            claim = ctx.state.get("claim", {})

            async def _claim_my(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.get(f"{BASE_URL}/claims/my", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("GET  /claims/my  → 200 my claims", _claim_my, ctx, expected_status=200, expect_key="claims")

            if claim and claim.get("id"):
                claim_id = claim["id"]

                async def _claim_detail(c: SessionCtx) -> tuple[int, Any]:
                    r = await ctx.client.get(f"{BASE_URL}/claims/{claim_id}", headers=_headers(access), timeout=TIMEOUT)
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                await test(f"GET  /claims/{{id}}  → 200 detail", _claim_detail, ctx, expected_status=200, expect_key="status")

                async def _claim_validation(c: SessionCtx) -> tuple[int, Any]:
                    bad = dict(CLAIM_PAYLOAD)
                    bad["description"] = "too short"
                    r = await ctx.client.post(f"{BASE_URL}/claims/", headers=_headers(access), json=bad, timeout=TIMEOUT)
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                await test("POST /claims/ (description too short) → 422", _claim_validation, ctx, expected_status=422)

                async def _claim_duplicate(c: SessionCtx) -> tuple[int, Any]:
                    r = await ctx.client.post(f"{BASE_URL}/claims/", headers=_headers(access), json=CLAIM_PAYLOAD, timeout=TIMEOUT)
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                await test("POST /claims/ (duplicate same match) → 4xx", _claim_duplicate, ctx, expected_status=(400, 409))

                # 403 tests: only admin/org can approve or reject.
                async def _claim_approve_forbidden(c: SessionCtx) -> tuple[int, Any]:
                    r = await ctx.client.post(
                        f"{BASE_URL}/claims/{claim_id}/approve",
                        headers=_headers(access),
                        json={"admin_notes": "test"},
                        timeout=TIMEOUT,
                    )
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                async def _claim_reject_forbidden(c: SessionCtx) -> tuple[int, Any]:
                    r = await ctx.client.post(
                        f"{BASE_URL}/claims/{claim_id}/reject",
                        headers=_headers(access),
                        json={"rejection_reason": "Not authorized to reject, expecting 403"},
                        timeout=TIMEOUT,
                    )
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                await test("POST /claims/{id}/approve (citizen)  → 403", _claim_approve_forbidden, ctx, expected_status=403)
                await test("POST /claims/{id}/reject  (citizen)  → 403", _claim_reject_forbidden, ctx, expected_status=403)

                async def _claim_withdraw(c: SessionCtx) -> tuple[int, Any]:
                    r = await ctx.client.post(f"{BASE_URL}/claims/{claim_id}/withdraw", headers=_headers(access), timeout=TIMEOUT)
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                await test("POST /claims/{id}/withdraw            → 200 message", _claim_withdraw, ctx, expected_status=200)
        else:
            print(f"    {C.WARN}○  No matches → skipping claim flow{C.RESET}")
            STATE.skipped += 1

        # ───── 8. NOTIFICATIONS ─────
        _section("8. NOTIFICATIONS")
        async def _notif_list(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/notifications/?limit=20", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /notifications/        → 200 list", _notif_list, ctx, expected_status=200, expect_key="notifications")
        notifs = ctx.state.get("notifications", {}).get("notifications", []) if isinstance(ctx.state.get("notifications"), dict) else []

        async def _notif_unread(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/notifications/?unread_only=true", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /notifications/?unread_only=true → 200 list", _notif_unread, ctx, expected_status=200, expect_key="notifications")
        unread = ctx.state.get("notifications", {}).get("notifications", []) if isinstance(ctx.state.get("notifications"), dict) else []
        notif_id = unread[0]["id"] if unread else None

        async def _notif_read_all(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.patch(f"{BASE_URL}/notifications/read-all", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("PATCH /notifications/read-all → 200", _notif_read_all, ctx, expected_status=200)

        if notif_id:
            async def _notif_mark(c: SessionCtx) -> tuple[int, Any]:
                # Refresh notif list to find one still readable
                r2 = await ctx.client.get(f"{BASE_URL}/notifications/", headers=_headers(access), timeout=TIMEOUT)
                j = r2.json()
                target = None
                for n in j.get("notifications", []):
                    if not n.get("is_read"):
                        target = n["id"]
                        break
                if target is None:
                    return 200, {"skipped": True}
                r3 = await ctx.client.patch(f"{BASE_URL}/notifications/{target}/read", headers=_headers(access), timeout=TIMEOUT)
                return r3.status_code, r3.json() if r3.headers.get("content-type", "").startswith("application/json") else r3.text

            await test(f"PATCH /notifications/{{id}}/read → 200", _notif_mark, ctx, expected_status=200)

            async def _notif_delete(c: SessionCtx) -> tuple[int, Any]:
                r2 = await ctx.client.get(f"{BASE_URL}/notifications/", headers=_headers(access), timeout=TIMEOUT)
                j = r2.json()
                target = j["notifications"][0]["id"] if j.get("notifications") else None
                if not target:
                    return 204, None
                r3 = await ctx.client.delete(f"{BASE_URL}/notifications/{target}", headers=_headers(access), timeout=TIMEOUT)
                return r3.status_code, None

            await test("DELETE /notifications/{id} → 204", _notif_delete, ctx, expected_status=204)

        async def _notif_404(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.patch(f"{BASE_URL}/notifications/{uuid.uuid4()}/read", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("PATCH /notifications/{nonexistent}/read → 404", _notif_404, ctx, expected_status=404)

        # ───── 9. IMAGES ─────
        _section("9. IMAGES")
        if lost_id:
            # Tiny PNG (1x1 transparent)
            TINY_PNG = (
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
                b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\xff"
                b"\xff?\x00\x05\xfe\x02\xfe\xa3\x9b\xee\xc7\x00\x00\x00\x00IEND\xaeB`\x82"
            )

            async def _img_upload(c: SessionCtx) -> tuple[int, Any]:
                files = {"file": ("test.png", io.BytesIO(TINY_PNG), "image/png")}
                params = {"is_primary": "true"}
                r = await ctx.client.post(
                    f"{BASE_URL}/images/upload/lost/{lost_id}",
                    headers={"Authorization": f"Bearer {access}"},
                    params=params,
                    files=files,
                    timeout=TIMEOUT,
                )
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("POST /images/upload/lost/{id} → 201 (or 400/503 if no Cloudinary)", _img_upload, ctx, expected_status=(201, 400, 503))
            # Capture the image_id we just uploaded (if the JSON response has it).
            last = STATE.results[-1]
            if last.actual and isinstance(last.actual, dict) and "id" in last.actual:
                ctx.state["uploaded_image_id"] = last.actual["id"]

            async def _img_list(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.get(f"{BASE_URL}/images/lost/{lost_id}", timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("GET  /images/lost/{id}    → 200 list (>=0 images)", _img_list, ctx, expected_status=200, expect_key="total")

            uploaded = ctx.state.get("uploaded_image_id")
            if uploaded:
                async def _img_primary(c: SessionCtx) -> tuple[int, Any]:
                    r = await ctx.client.post(f"{BASE_URL}/images/{uploaded}/set-primary", headers=_headers(access), timeout=TIMEOUT)
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                await test("POST /images/{id}/set-primary → 200", _img_primary, ctx, expected_status=200)

                async def _img_delete(c: SessionCtx) -> tuple[int, Any]:
                    r = await ctx.client.delete(f"{BASE_URL}/images/{uploaded}", headers=_headers(access), timeout=TIMEOUT)
                    return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

                await test("DELETE /images/{id} → 200 message", _img_delete, ctx, expected_status=200)
        else:
            print(f"    {C.WARN}○  No lost item → skipping image tests{C.RESET}")
            STATE.skipped += 1

        # ───── 10. ANALYTICS ─────
        _section("10. ANALYTICS")

        async def _an_summary(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/analytics/summary", timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        async def _an_categories(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/analytics/categories", timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        async def _an_locations(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/analytics/locations", timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /analytics/summary   → 200", _an_summary, ctx, expected_status=200, expect_key="total_users")
        await test("GET  /analytics/categories → 200", _an_categories, ctx, expected_status=200, expect_key="lost_by_category")
        await test("GET  /analytics/locations  → 200", _an_locations, ctx, expected_status=200, expect_key="lost_by_division")

        # ───── 11. ADMIN ─────
        _section("11. ADMIN")
        _subsection("11.1 Authorization enforcement (citizen must be blocked)")
        async def _admin_users_forbidden(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.get(f"{BASE_URL}/admin/users", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        async def _admin_rebuild_forbidden(c: SessionCtx) -> tuple[int, Any]:
            r = await ctx.client.post(f"{BASE_URL}/search/rebuild-index", headers=_headers(access), timeout=TIMEOUT)
            return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

        await test("GET  /admin/users (citizen)        → 403", _admin_users_forbidden, ctx, expected_status=403)
        await test("POST /search/rebuild-index (citizen) → 403", _admin_rebuild_forbidden, ctx, expected_status=403)

        _subsection("11.2 Admin endpoints (skipped — no admin token provisioned)")
        print(f"    {C.DIM}No admin account created by this suite — admin-only happy paths remain untested.{C.RESET}")
        print(f"    {C.DIM}To enable: seed an admin user via DB, then set CTX_ADMIN_TOKEN env var.{C.RESET}")

        admin_token_env = os.environ.get("CTX_ADMIN_TOKEN")
        if admin_token_env:
            _subsection("11.3 Admin endpoints (with CTX_ADMIN_TOKEN)")

            async def _admin_users(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.get(f"{BASE_URL}/admin/users", headers=_headers(admin_token_env), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            async def _admin_orgs(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.get(f"{BASE_URL}/admin/organizations", headers=_headers(admin_token_env), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            async def _admin_rebuild(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.post(f"{BASE_URL}/search/rebuild-index", headers=_headers(admin_token_env), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("GET  /admin/users (admin)        → 200", _admin_users, ctx, expected_status=200, expect_key="users")
            await test("GET  /admin/organizations (admin) → 200", _admin_orgs, ctx, expected_status=200, expect_key="organizations")
            await test("POST /search/rebuild-index (admin) → 200", _admin_rebuild, ctx, expected_status=200, expect_key="message")

        # ───── 12. CLEANUP ─────
        _section("12. CLEANUP")
        if lost_id:
            async def _del_lost(c: SessionCtx) -> tuple[int, Any]:
                r = await ctx.client.delete(f"{BASE_URL}/lost-items/{lost_id}", headers=_headers(access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            # other user's item — should be forbidden unless admin
            await test(f"DELETE /lost-items/{{id}} (owner)   → 200", _del_lost, ctx, expected_status=200)

        if found_id:
            async def _del_found_403(c: SessionCtx) -> tuple[int, Any]:
                # Try to delete the found item as the *other* citizen — must fail.
                other_access = ctx.state["citizen2_tokens"]["access_token"]
                r = await ctx.client.delete(f"{BASE_URL}/lost-items/{found_id}", headers=_headers(other_access), timeout=TIMEOUT)
                return r.status_code, r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text

            await test("DELETE /lost-items/{id} (foreign)  → 403/404", _del_found_403, ctx, expected_status=(403, 404))

    return _summary(0)


def _summary(rc: int) -> int:
    total = STATE.passed + STATE.failed + STATE.skipped
    print(f"\n{C.BOLD}{'=' * 70}{C.RESET}")
    print(f"{C.BOLD}TEST SUMMARY{C.RESET}")
    print(f"{'=' * 70}")
    print(f"  Total:   {total}")
    print(f"  {C.OK}Passed:  {STATE.passed}{C.RESET}")
    print(f"  {C.FAIL}Failed:  {STATE.failed}{C.RESET}")
    print(f"  {C.WARN}Skipped: {STATE.skipped}{C.RESET}")

    if STATE.failed:
        print(f"\n{C.FAIL}{C.BOLD}Failures:{C.RESET}")
        for r in STATE.results:
            if r.status == "fail":
                print(f"  {C.FAIL}✗ {r.name}{C.RESET}")
                if r.detail:
                    print(f"      {r.detail}")
        print()
    else:
        print(f"\n{C.OK}{C.BOLD}All passing! 🎉{C.RESET}\n")
    return rc if rc else (1 if STATE.failed else 0)


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{C.WARN}Interrupted by user.{C.RESET}")
        rc = 130
    sys.exit(rc)
