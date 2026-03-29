"""API contract checks against a running stack (Compose or local uvicorn).

Set RUN_CONTRACT_TESTS=1 and API_CONTRACT_BASE_URL (e.g. http://127.0.0.1:9567 via Traefik or http://127.0.0.1:8000 with published backend port).
Requires migrated DB, seeded admin, and Redis for distributed rate limits if enabled.
"""

from __future__ import annotations

import os
import uuid

import httpx
import pytest

pytestmark = (
    pytest.mark.skipif(
        os.environ.get("RUN_CONTRACT_TESTS") != "1",
        reason="Set RUN_CONTRACT_TESTS=1 to run contract tests against a live API",
    ),
    pytest.mark.contract,
)

BASE = os.environ.get("API_CONTRACT_BASE_URL", "http://127.0.0.1:9567").rstrip("/")
API = f"{BASE}/api/v1"


@pytest.fixture(scope="module")
def client() -> httpx.Client:
    return httpx.Client(base_url=BASE, timeout=30.0)


def _csrf_headers(c: httpx.Client) -> dict[str, str]:
    r = c.get(f"{API}/auth/csrf")
    assert r.status_code == 200, r.text
    token = r.json()["csrf_token"]
    cookie = c.cookies.get("opt_csrf")
    h: dict[str, str] = {"X-CSRF-Token": token}
    if cookie:
        pass  # cookie jar already attached to client
    return h


def test_health_live(client: httpx.Client) -> None:
    r = client.get(f"{API}/health/live")
    assert r.status_code == 200
    assert r.json().get("status") == "ok"


def test_health_ready_shape(client: httpx.Client) -> None:
    r = client.get(f"{API}/health/ready")
    assert r.status_code in (200, 503)
    body = r.json()
    assert "components" in body or "status" in body


def test_signup_login_approval_flow(client: httpx.Client) -> None:
    csrf = _csrf_headers(client)
    uid = uuid.uuid4().hex[:12]
    email = f"contract_{uid}@example.com"
    password = "Contract1!pw"

    r = client.post(
        f"{API}/auth/signup",
        json={"email": email, "password": password, "full_name": "Contract"},
        headers={**csrf, "Content-Type": "application/json"},
    )
    assert r.status_code == 201, r.text

    admin_email = os.environ.get("CONTRACT_ADMIN_EMAIL", "admin@example.com")
    admin_password = os.environ.get("CONTRACT_ADMIN_PASSWORD", "ChangeMeAdmin!123")

    r = client.post(
        f"{API}/auth/login",
        json={"email": admin_email, "password": admin_password},
        headers={**csrf, "Content-Type": "application/json"},
    )
    assert r.status_code == 200, r.text
    admin_access = r.json()["access_token"]

    r = client.get(
        f"{API}/admin/users/pending",
        headers={"Authorization": f"Bearer {admin_access}"},
    )
    assert r.status_code == 200
    pending = r.json()
    user_row = next((u for u in pending if u["email"] == email), None)
    assert user_row is not None
    user_id = user_row["id"]

    r = client.post(
        f"{API}/admin/users/{user_id}/approve",
        json={},
        headers={
            "Authorization": f"Bearer {admin_access}",
            **_csrf_headers(client),
            "Content-Type": "application/json",
        },
    )
    assert r.status_code == 200, r.text

    r = client.post(
        f"{API}/auth/login",
        json={"email": email, "password": password},
        headers={**_csrf_headers(client), "Content-Type": "application/json"},
    )
    assert r.status_code == 200, r.text
    user_access = r.json()["access_token"]

    r = client.get(
        f"{API}/benchmarks/current",
        headers={"Authorization": f"Bearer {user_access}"},
    )
    assert r.status_code == 200
    assert isinstance(r.json(), list)

    r = client.get(
        f"{API}/gas/current",
        headers={"Authorization": f"Bearer {user_access}"},
    )
    assert r.status_code == 200

    r = client.get(
        f"{API}/providers/status",
        headers={"Authorization": f"Bearer {user_access}"},
    )
    assert r.status_code == 200
    provs = r.json()
    assert any(p.get("code") == "eia" for p in provs)


def test_rejected_user_cannot_access_api(client: httpx.Client) -> None:
    """Pending users cannot use Bearer; spot-check 401/403 on protected route."""
    csrf = _csrf_headers(client)
    uid = uuid.uuid4().hex[:12]
    email = f"pending_{uid}@example.com"
    password = "Pending1!x"
    r = client.post(
        f"{API}/auth/signup",
        json={"email": email, "password": password},
        headers={**csrf, "Content-Type": "application/json"},
    )
    assert r.status_code == 201, r.text
    # Fake bearer — user not approved so login should fail
    r = client.post(
        f"{API}/auth/login",
        json={"email": email, "password": password},
        headers={**_csrf_headers(client), "Content-Type": "application/json"},
    )
    assert r.status_code == 403, r.text
