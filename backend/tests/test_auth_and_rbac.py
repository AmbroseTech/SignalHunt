"""Authentication, refresh token rotation, and RBAC tests."""
from fastapi.testclient import TestClient


def test_register_login_refresh_rotation_and_logout(client: TestClient):
    # Register
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "founder@example.com", "password": "StrongPassword123!", "full_name": "Jane Founder"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "founder@example.com"
    assert data["user"]["role"] == "free"
    access = data["access_token"]
    refresh = data["refresh_token"]

    # /auth/me
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Jane Founder"

    # Refresh token rotation
    ref1 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert ref1.status_code == 200
    new_refresh = ref1.json()["refresh_token"]
    assert new_refresh != refresh

    # Old refresh token must be rejected after rotation
    ref_replay = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert ref_replay.status_code == 401

    # Logout revokes new refresh token
    out = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_refresh},
        headers={"Authorization": f"Bearer {ref1.json()['access_token']}"},
    )
    assert out.status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code == 401


def test_rbac_blocks_normal_user_from_admin(client: TestClient, admin_headers: dict[str, str]):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "regular@example.com", "password": "StrongPassword123!", "full_name": "Regular User"},
    )
    user_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Normal user forbidden
    assert client.get("/api/v1/admin/overview", headers=user_headers).status_code == 403
    assert client.post("/api/v1/admin/seed-sample", headers=user_headers).status_code == 403

    # Unauthenticated rejected
    assert client.get("/api/v1/admin/overview").status_code == 401

    # Admin allowed
    admin_resp = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert admin_resp.status_code == 200
    assert "total_users" in admin_resp.json()


def test_profile_update_and_data_export(client: TestClient):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "privacy@example.com", "password": "StrongPassword123!", "full_name": "Privacy User"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    upd = client.put(
        "/api/v1/auth/profile",
        json={"company": "Acme Labs", "bio": "Market researcher", "is_public": True},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["profile"]["company"] == "Acme Labs"

    exp = client.get("/api/v1/auth/export-data", headers=headers)
    assert exp.status_code == 200
    assert exp.json()["user"]["email"] == "privacy@example.com"
