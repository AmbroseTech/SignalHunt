"""SaaS Subscription Plans, Entitlements, Checkout, and Background Payment IPN endpoints."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.billing.pesapal import PaymentGatewayError
from app.billing.provider import get_billing_provider, get_user_entitlements
from app.core.config import get_settings
from app.core.database import get_db
from app.models.billing import Subscription, SubscriptionPlan
from app.models.user import User
from app.schemas.common import ChangePlanRequest
from app.security.deps import get_current_user

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/plans")
def list_plans(db: Session = Depends(get_db)) -> dict:
    plans = db.scalars(
        select(SubscriptionPlan).where(SubscriptionPlan.is_active.is_(True)).order_by(SubscriptionPlan.price_monthly_cents.asc())
    ).all()
    settings = get_settings()
    return {
        "billing_mode": settings.billing_mode,
        "items": [
            {
                "id": p.id,
                "slug": p.slug,
                "name": p.name,
                "price_monthly_cents": p.price_monthly_cents,
                "currency": p.currency,
                "entitlements": p.entitlements,
            }
            for p in plans
        ],
    }


@router.get("/subscription")
def get_my_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    sub = db.scalar(select(Subscription).where(Subscription.user_id == user.id))
    settings = get_settings()
    entitlements = get_user_entitlements(db, user.id)
    if sub is None:
        return {
            "billing_mode": settings.billing_mode,
            "plan_slug": "free",
            "plan_name": "Free",
            "status": "active",
            "is_development_mode": settings.billing_mode == "development",
            "entitlements": entitlements,
        }
    return {
        "id": sub.id,
        "billing_mode": settings.billing_mode,
        "plan_slug": sub.plan.slug if sub.plan else "free",
        "plan_name": sub.plan.name if sub.plan else "Free",
        "status": sub.status,
        "is_development_mode": sub.is_development_mode,
        "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
        "entitlements": entitlements,
    }


@router.post("/change-plan")
def change_plan(
    payload: ChangePlanRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == payload.plan_slug, SubscriptionPlan.is_active.is_(True)))
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription plan not found")
    provider = get_billing_provider()
    try:
        result = provider.change_subscription(db, user, plan)
    except (PaymentGatewayError, RuntimeError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    sub = result.subscription
    return {
        "id": sub.id,
        "plan_slug": plan.slug,
        "plan_name": plan.name,
        "status": sub.status,
        "is_development_mode": sub.is_development_mode,
        "requires_checkout": result.requires_checkout,
        "checkout_url": result.checkout_url,
        "entitlements": plan.entitlements,
    }


@router.get("/verify-payment")
def verify_payment(
    order_tracking_id: str = Query(..., min_length=4, max_length=128),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    provider = get_billing_provider()
    try:
        sub = provider.confirm_payment(db, order_tracking_id)
    except (PaymentGatewayError, RuntimeError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    if sub is None or sub.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment order not found")
    return {
        "id": sub.id,
        "status": sub.status,
        "plan_slug": sub.plan.slug if sub.plan else "free",
        "entitlements": get_user_entitlements(db, user.id),
    }


@router.api_route("/webhook/ipn", methods=["GET", "POST"])
async def payment_ipn_callback(
    request: Request,
    OrderTrackingId: Optional[str] = Query(default=None),
    OrderMerchantReference: Optional[str] = Query(default=None),
    OrderNotificationType: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    tracking_id = OrderTrackingId
    merchant_ref = OrderMerchantReference
    notification_type = OrderNotificationType or "IPNCHANGE"
    if not tracking_id and request.method == "POST":
        try:
            body = await request.json()
            tracking_id = body.get("OrderTrackingId") or body.get("order_tracking_id")
            merchant_ref = body.get("OrderMerchantReference") or merchant_ref
            notification_type = body.get("OrderNotificationType") or notification_type
        except Exception:
            pass
    if not tracking_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing OrderTrackingId")

    provider = get_billing_provider()
    try:
        sub = provider.confirm_payment(db, tracking_id)
    except (PaymentGatewayError, RuntimeError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    return {
        "orderNotificationType": notification_type,
        "orderTrackingId": tracking_id,
        "orderMerchantReference": merchant_ref or "",
        "status": 200 if sub is not None else 404,
    }


@router.post("/cancel")
def cancel_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    sub = db.scalar(select(Subscription).where(Subscription.user_id == user.id))
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active subscription")
    provider = get_billing_provider()
    try:
        sub = provider.cancel_subscription(db, sub)
    except (PaymentGatewayError, RuntimeError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    return {"id": sub.id, "status": sub.status}
