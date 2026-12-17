"""Provider-agnostic SaaS subscription billing with explicit local development mode."""
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.billing import Subscription, SubscriptionPlan, UsageEvent


class BillingProvider(ABC):
    @abstractmethod
    def change_subscription(self, db: Session, user_id: str, plan: SubscriptionPlan) -> Subscription:
        """Create or update a user's subscription."""

    @abstractmethod
    def cancel_subscription(self, db: Session, subscription: Subscription) -> Subscription:
        """Cancel an active subscription."""


class LocalDevBillingProvider(BillingProvider):
    """Local development billing provider. Clearly flagged as non-production."""

    def change_subscription(self, db: Session, user_id: str, plan: SubscriptionPlan) -> Subscription:
        now = datetime.now(timezone.utc)
        sub = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
        if sub is None:
            sub = Subscription(
                user_id=user_id,
                plan_id=plan.id,
                status="active",
                provider="local_dev",
                is_development_mode=True,
                current_period_start=now,
                current_period_end=now + timedelta(days=30),
            )
            db.add(sub)
        else:
            sub.plan_id = plan.id
            sub.status = "active"
            sub.canceled_at = None
            sub.is_development_mode = True
            sub.current_period_start = now
            sub.current_period_end = now + timedelta(days=30)
        db.commit()
        db.refresh(sub)
        return sub

    def cancel_subscription(self, db: Session, subscription: Subscription) -> Subscription:
        subscription.status = "canceled"
        subscription.canceled_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(subscription)
        return subscription


class UnconfiguredProductionBillingProvider(BillingProvider):
    """Honest unavailable state when production billing is enabled without a payment provider."""

    def change_subscription(self, db: Session, user_id: str, plan: SubscriptionPlan) -> Subscription:
        raise RuntimeError(
            "Production payment provider is not configured. Configure a BillingProvider adapter before processing real payments."
        )

    def cancel_subscription(self, db: Session, subscription: Subscription) -> Subscription:
        raise RuntimeError("Production payment provider is not configured.")


def get_billing_provider() -> BillingProvider:
    settings = get_settings()
    if settings.billing_mode == "development":
        return LocalDevBillingProvider()
    return UnconfiguredProductionBillingProvider()


def get_user_entitlements(db: Session, user_id: str) -> dict:
    sub = db.scalar(select(Subscription).where(Subscription.user_id == user_id, Subscription.status == "active"))
    if sub and sub.plan:
        return dict(sub.plan.entitlements or {})
    free_plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == "free"))
    if free_plan:
        return dict(free_plan.entitlements or {})
    return {
        "max_watchlists": 1,
        "max_validation_projects": 2,
        "can_export_reports": False,
        "advanced_filters": False,
        "api_access": False,
    }


def record_usage_event(db: Session, user_id: str, event_type: str, quantity: int = 1, metadata: Optional[dict] = None) -> None:
    db.add(UsageEvent(user_id=user_id, event_type=event_type, quantity=quantity, metadata_json=metadata or {}))
    db.commit()
