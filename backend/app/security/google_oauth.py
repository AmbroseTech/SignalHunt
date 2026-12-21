"""Google OAuth 2.0 authorization URL, CSRF state signing, and token/userinfo exchange."""
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlencode

import httpx
import jwt

from app.core.config import get_settings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


class GoogleOAuthError(RuntimeError):
    """Raised when Google OAuth configuration, state, or token exchange fails."""


@dataclass
class GoogleUserInfo:
    sub: str
    email: str
    email_verified: bool
    full_name: str


def is_google_oauth_configured() -> bool:
    settings = get_settings()
    return bool(settings.google_client_id.strip() and settings.google_client_secret.strip())


def resolve_redirect_uri(override: Optional[str] = None) -> str:
    settings = get_settings()
    if settings.google_redirect_uri.strip():
        return settings.google_redirect_uri.strip()
    if override and override.strip():
        return override.strip()
    return f"{settings.app_public_url.rstrip('/')}/auth/google/callback"


def create_oauth_state() -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "purpose": "google_oauth_state",
        "nonce": secrets.token_urlsafe(16),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=10)).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def verify_oauth_state(state: str) -> None:
    settings = get_settings()
    try:
        payload = jwt.decode(state, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise GoogleOAuthError("Invalid or expired OAuth state parameter") from exc
    if payload.get("purpose") != "google_oauth_state":
        raise GoogleOAuthError("Invalid OAuth state purpose")


def build_google_auth_url(redirect_uri_override: Optional[str] = None) -> str:
    settings = get_settings()
    if not is_google_oauth_configured():
        raise GoogleOAuthError("Google OAuth is not configured on this server")
    state = create_oauth_state()
    params = {
        "client_id": settings.google_client_id.strip(),
        "redirect_uri": resolve_redirect_uri(redirect_uri_override),
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online",
        "prompt": "select_account",
        "state": state,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code_for_userinfo(code: str, redirect_uri_override: Optional[str] = None) -> GoogleUserInfo:
    settings = get_settings()
    if not is_google_oauth_configured():
        raise GoogleOAuthError("Google OAuth is not configured on this server")

    redirect_uri = resolve_redirect_uri(redirect_uri_override)
    try:
        with httpx.Client(timeout=15.0) as client:
            token_resp = client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.google_client_id.strip(),
                    "client_secret": settings.google_client_secret.strip(),
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                },
                headers={"Accept": "application/json"},
            )
            token_resp.raise_for_status()
            token_data = token_resp.json()
            access_token = token_data.get("access_token")
            if not access_token:
                raise GoogleOAuthError("Google token exchange returned no access token")

            info_resp = client.get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
            )
            info_resp.raise_for_status()
            info = info_resp.json()
    except httpx.HTTPError as exc:
        raise GoogleOAuthError("Failed to communicate with Google OAuth servers") from exc

    email = str(info.get("email") or "").strip().lower()
    sub = str(info.get("sub") or "").strip()
    if not email or not sub:
        raise GoogleOAuthError("Google account did not provide a valid email address")

    return GoogleUserInfo(
        sub=sub,
        email=email,
        email_verified=bool(info.get("email_verified", False)),
        full_name=str(info.get("name") or email.split("@")[0]).strip()[:120],
    )
