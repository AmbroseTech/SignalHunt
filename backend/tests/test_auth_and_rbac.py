"""Authentication, refresh token rotation, Google OAuth, and RBAC tests."""
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from app.core.config import get_settings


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


def test_google_oauth_unconfigured_returns_honest_state(client: TestClient, monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET", raising=False)
    get_settings.cache_clear()
    try:
        res = client.get("/api/v1/auth/google/url")
        assert res.status_code == 200
        assert res.json() == {"configured": False, "auth_url": None}
    finally:
        get_settings.cache_clear()


def test_google_oauth_url_and_callback_creates_and_logs_in_user(client: TestClient, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-client-secret")
    get_settings.cache_clear()
    try:
        url_resp = client.get(
            "/api/v1/auth/google/url",
            params={"redirect_uri": "http://localhost:3000/auth/google/callback"},
        )
        assert url_resp.status_code == 200
        payload = url_resp.json()
        assert payload["configured"] is True
        auth_url = payload["auth_url"]
        assert auth_url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")

        state = parse_qs(urlparse(auth_url).query)["state"][0]

        # Invalid CSRF state rejected
        bad = client.post(
            "/api/v1/auth/google/callback",
            json={"code": "mock-auth-code", "state": "invalid-state-token-12345"},
        )
        assert bad.status_code == 400

        token_resp = MagicMock()
        token_resp.raise_for_status.return_value = None
        token_resp.json.return_value = {"access_token": "google-access-token"}

        info_resp = MagicMock()
        info_resp.raise_for_status.return_value = None
        info_resp.json.return_value = {
            "sub": "google-sub-12345",
            "email": "google.founder@example.com",
            "email_verified": True,
            "name": "Google Founder",
        }

        with patch("app.security.google_oauth.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value.__enter__.return_value
            mock_client.post.return_value = token_resp
            mock_client.get.return_value = info_resp

            # First login creates verified user and issues tokens
            cb1 = client.post(
                "/api/v1/auth/google/callback",
                json={
                    "code": "mock-auth-code-1",
                    "state": state,
                    "redirect_uri": "http://localhost:3000/auth/google/callback",
                },
            )
            assert cb1.status_code == 200
            data1 = cb1.json()
            assert data1["user"]["email"] == "google.founder@example.com"
            assert data1["user"]["is_verified"] is True
            assert data1["access_token"]

            # Second login reuses existing user
            cb2 = client.post(
                "/api/v1/auth/google/callback",
                json={
                    "code": "mock-auth-code-2",
                    "state": state,
                    "redirect_uri": "http://localhost:3000/auth/google/callback",
                },
            )
            assert cb2.status_code == 200
            assert cb2.json()["user"]["id"] == data1["user"]["id"]
    finally:
        get_settings.cache_clear()
