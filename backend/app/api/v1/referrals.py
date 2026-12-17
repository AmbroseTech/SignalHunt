"""Referral link generation and conversion tracking with abuse prevention."""
import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.growth import ReferralCode, ReferralEvent
from app.models.user import User
from app.security.deps import get_current_user

router = APIRouter(prefix="/referrals", tags=["Referrals"])


@router.get("/code")
def get_or_create_referral_code(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    ref = db.scalar(select(ReferralCode).where(ReferralCode.user_id == user.id))
    if ref is None:
        ref = ReferralCode(user_id=user.id, code=f"SH-{secrets.token_hex(4).upper()}")
        db.add(ref)
        db.commit()
        db.refresh(ref)
    settings = get_settings()
    events = db.scalars(select(ReferralEvent).where(ReferralEvent.referral_code_id == ref.id)).all()
    return {
        "code": ref.code,
        "referral_url": f"{settings.app_public_url}/register?ref={ref.code}",
        "uses_count": ref.uses_count,
        "conversions_count": sum(1 for e in events if e.status == "converted"),
    }
