"""Authentication, session management, refresh token rotation, and user data export/deletion."""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.billing import Subscription, SubscriptionPlan
from app.models.growth import AuditLog, ReferralCode, ReferralEvent
from app.models.user import RefreshToken, Role, User, UserProfile
from app.models.workspace import SavedOpportunity, ValidationProject, Watchlist
from app.schemas.common import LoginRequest, ProfileUpdateRequest, RefreshRequest, RegisterRequest
from app.security.deps import get_current_user
from app.security.google_oauth import (
    GoogleOAuthError,
    build_google_auth_url,
    exchange_code_for_userinfo,
    is_google_oauth_configured,
    verify_oauth_state,
)
from app.security.passwords import generate_secure_token, hash_password, hash_token, verify_password
from app.security.rate_limit import client_ip, rate_limiter
from app.security.tokens import create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


class GoogleCallbackRequest(BaseModel):
    code: str = Field(min_length=4, max_length=2048)
    state: str = Field(min_length=10, max_length=2048)
    redirect_uri: Optional[str] = Field(default=None, max_length=512)


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.name if user.role else "free",
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "created_at": user.created_at.isoformat(),
        "profile": {
            "username": user.profile.username if user.profile else None,
            "bio": user.profile.bio if user.profile else "",
            "company": user.profile.company if user.profile else "",
            "website": user.profile.website if user.profile else "",
            "is_public": user.profile.is_public if user.profile else False,
        },
    }


def _issue_session_tokens(db: Session, user: User) -> dict:
    settings = get_settings()
    access = create_access_token(user.id, user.role.name if user.role else "free")
    raw_refresh = generate_secure_token(36)
    rt = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(rt)
    db.commit()
    return {
        "access_token": access,
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": _serialize_user(user),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    rate_limiter.check(f"auth:reg:{client_ip(request)}", settings.rate_limit_auth_per_minute)

    email = payload.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    free_role = db.scalar(select(Role).where(Role.name == "free"))
    if free_role is None:
        free_role = Role(name="free", description="Free tier registered user")
        db.add(free_role)
        db.flush()

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role_id=free_role.id,
        is_active=True,
        is_verified=False,
        verification_token_hash=hash_token(generate_secure_token(24)),
    )
    db.add(user)
    db.flush()

    db.add(UserProfile(user_id=user.id))

    # Attach default free subscription if plan exists
    free_plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == "free"))
    if free_plan:
        db.add(
            Subscription(
                user_id=user.id,
                plan_id=free_plan.id,
                status="active",
                provider="local_dev",
                is_development_mode=(settings.billing_mode == "development"),
            )
        )

    # Track referral with self-referral abuse prevention
    if payload.referral_code:
        ref = db.scalar(
            select(ReferralCode).where(ReferralCode.code == payload.referral_code.strip(), ReferralCode.is_active.is_(True))
        )
        if ref and ref.user_id != user.id:
            ref.uses_count += 1
            db.add(ReferralEvent(referral_code_id=ref.id, referred_user_id=user.id, status="signed_up"))

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="auth.register",
            target_type="user",
            target_id=user.id,
            ip_address=client_ip(request),
        )
    )
    db.commit()
    db.refresh(user)
    return _issue_session_tokens(db, user)


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    rate_limiter.check(f"auth:login:{client_ip(request)}", settings.rate_limit_auth_per_minute)

    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email, User.deleted_at.is_(None)))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is suspended")

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="auth.login",
            target_type="user",
            target_id=user.id,
            ip_address=client_ip(request),
        )
    )
    db.commit()
    return _issue_session_tokens(db, user)


@router.post("/refresh")
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)) -> dict:
    token_digest = hash_token(payload.refresh_token)
    rt = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    now = datetime.now(timezone.utc)
    if rt is None or rt.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked refresh token")
    exp = rt.expires_at.replace(tzinfo=timezone.utc) if rt.expires_at.tzinfo is None else rt.expires_at
    if exp < now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    user = db.get(User, rt.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable")

    # Rotate refresh token
    settings = get_settings()
    new_raw = generate_secure_token(36)
    new_rt = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(new_raw),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(new_rt)
    db.flush()
    rt.revoked_at = now
    rt.replaced_by_token_id = new_rt.id
    db.commit()

    return {
        "access_token": create_access_token(user.id, user.role.name if user.role else "free"),
        "refresh_token": new_raw,
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": _serialize_user(user),
    }


@router.post("/logout")
def logout(
    payload: RefreshRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rt = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_token(payload.refresh_token),
            RefreshToken.user_id == user.id,
        )
    )
    if rt and rt.revoked_at is None:
        rt.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "logged_out"}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)) -> dict:
    return _serialize_user(user)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if user.profile is None:
        user.profile = UserProfile(user_id=user.id)
        db.add(user.profile)
    if payload.username is not None:
        user.profile.username = payload.username.strip() or None
    if payload.bio is not None:
        user.profile.bio = payload.bio.strip()
    if payload.company is not None:
        user.profile.company = payload.company.strip()
    if payload.website is not None:
        user.profile.website = payload.website.strip()
    if payload.is_public is not None:
        user.profile.is_public = payload.is_public
    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.get("/export-data")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    """User data export workflow (Section 13 privacy compliance)."""
    watchlists = db.scalars(select(Watchlist).where(Watchlist.user_id == user.id)).all()
    saved = db.scalars(select(SavedOpportunity).where(SavedOpportunity.user_id == user.id)).all()
    projects = db.scalars(select(ValidationProject).where(ValidationProject.user_id == user.id)).all()
    return {
        "user": _serialize_user(user),
        "watchlists": [{"id": w.id, "name": w.name, "description": w.description} for w in watchlists],
        "saved_opportunities": [{"problem_id": s.problem_id, "notes": s.notes} for s in saved],
        "validation_projects": [{"id": p.id, "title": p.title, "status": p.status} for p in projects],
    }


@router.delete("/delete-account")
def delete_my_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    user.is_active = False
    user.deleted_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "account_deleted"}


@router.get("/google/url")
def get_google_oauth_url(
    redirect_uri: Optional[str] = Query(default=None, max_length=512),
) -> dict:
    if not is_google_oauth_configured():
        return {"configured": False, "auth_url": None}
    return {
        "configured": True,
        "auth_url": build_google_auth_url(redirect_uri_override=redirect_uri),
    }


@router.post("/google/callback")
def google_oauth_callback(
    payload: GoogleCallbackRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    rate_limiter.check(f"auth:google:{client_ip(request)}", settings.rate_limit_auth_per_minute)

    if not is_google_oauth_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on this server.",
        )

    try:
        verify_oauth_state(payload.state)
        info = exchange_code_for_userinfo(payload.code, redirect_uri_override=payload.redirect_uri)
    except GoogleOAuthError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not info.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your Google account email address must be verified to sign in.",
        )

    user = db.scalar(select(User).where(User.email == info.email, User.deleted_at.is_(None)))
    action = "auth.google_login"

    if user is None:
        action = "auth.google_register"
        free_role = db.scalar(select(Role).where(Role.name == "free"))
        if free_role is None:
            free_role = Role(name="free", description="Free tier registered user")
            db.add(free_role)
            db.flush()

        user = User(
            email=info.email,
            password_hash=hash_password(generate_secure_token(32)),
            full_name=info.full_name,
            role_id=free_role.id,
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id))

        free_plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == "free"))
        if free_plan:
            db.add(
                Subscription(
                    user_id=user.id,
                    plan_id=free_plan.id,
                    status="active",
                    provider="local_dev" if settings.billing_mode == "development" else "gateway",
                    is_development_mode=(settings.billing_mode == "development"),
                )
            )
    else:
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is suspended")
        if not user.is_verified:
            user.is_verified = True
        if not user.full_name and info.full_name:
            user.full_name = info.full_name

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action=action,
            target_type="user",
            target_id=user.id,
            ip_address=client_ip(request),
        )
    )
    db.commit()
    db.refresh(user)
    return _issue_session_tokens(db, user)
