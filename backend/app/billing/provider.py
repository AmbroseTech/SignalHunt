"""Provider-agnostic SaaS subscription billing with local development and backend gateway adapters."""
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.billing.pesapal import PaymentGatewayError, PesapalClient
from app.core.config import get_settings
from app.models.billing import Subscription, SubscriptionPlan, UsageEvent
from app.models.user import User


@dataclass
class SubscriptionChangeResult:
    subscription: Subscription
    checkout_url: Optional[str] = None
    requires_checkout: bool = False


class BillingProvider(ABC):
    @abstractmethod
    def change_subscription(
        self,
        db: Session,
        user: User,
        plan: SubscriptionPlan,
    ) -> SubscriptionChangeResult:
        """Create or update a user's subscription."""

    @abstractmethod
    def cancel_subscription(self, db: Session, subscription: Subscription) -> Subscription:
        """Cancel an active subscription."""

    def confirm_payment(self, db: Session, order_tracking_id: str) -> Optional[Subscription]:
        """Verify and finalize an asynchronous payment callback if supported."""
        return None


class LocalDevBillingProvider(BillingProvider):
    """Local development billing provider. Clearly flagged as non-production."""

    def change_subscription(
        self,
        db: Session,
        user: User,
        plan: SubscriptionPlan,
    ) -> SubscriptionChangeResult:
        now = datetime.now(timezone.utc)
        sub = db.scalar(select(Subscription).where(Subscription.user_id == user.id))
        if sub is None:
            sub = Subscription(
                user_id=user.id,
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
        return SubscriptionChangeResult(subscription=sub)

    def cancel_subscription(self, db: Session, subscription: Subscription) -> Subscription:
        subscription.status = "canceled"
        subscription.canceled_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(subscription)
        return subscription


class PesapalBillingProvider(BillingProvider):
    """Backend payment gateway adapter (intentionally not named in user-facing UI)."""

    def __init__(self) -> None:
        settings = get_settings()
        self.settings = settings
        self.client = PesapalClient(
            consumer_key=settings.pesapal_consumer_key,
            consumer_secret=settings.pesapal_consumer_secret,
            environment=settings.pesapal_env,
        )

    def change_subscription(
        self,
        db: Session,
        user: User,
        plan: SubscriptionPlan,
    ) -> SubscriptionChangeResult:
        now = datetime.now(timezone.utc)
        sub = db.scalar(select(Subscription).where(Subscription.user_id == user.id))

        # Free plan requires no payment checkout
        if plan.price_monthly_cents <= 0:
            if sub is None:
                sub = Subscription(
                    user_id=user.id,
                    plan_id=plan.id,
                    status="active",
                    provider="gateway",
                    is_development_mode=False,
                    current_period_start=now,
                    current_period_end=now + timedelta(days=30),
                )
                db.add(sub)
            else:
                sub.plan_id = plan.id
                sub.status = "active"
                sub.provider = "gateway"
                sub.is_development_mode = False
                sub.canceled_at = None
                sub.current_period_start = now
                sub.current_period_end = now + timedelta(days=30)
            db.commit()
            db.refresh(sub)
            return SubscriptionChangeResult(subscription=sub)

        token = self.client.request_access_token()
        ipn_id = self.settings.pesapal_ipn_id
        if not ipn_id:
            ipn_url = self.settings.pesapal_ipn_url or f"{self.settings.app_public_url.rstrip('/')}/api/v1/billing/webhook/ipn"
            ipn_id = self.client.register_ipn(token, ipn_url)

        callback_url = (
            self.settings.pesapal_callback_url
            or f"{self.settings.app_public_url.rstrip('/')}/billing?checkout=return"
        )
        merchant_ref = f"SH-{plan.slug[:8].upper()}-{uuid.uuid4().hex[:12].upper()}"
        order = self.client.submit_order(
            token,
            merchant_reference=merchant_ref,
            amount=plan.price_monthly_cents / 100.0,
            currency=plan.currency or "USD",
            description=f"SignalHunt {plan.name} Monthly Subscription",
            callback_url=callback_url,
            notification_id=ipn_id,
            customer_email=user.email,
            customer_name=user.full_name,
        )

        if sub is None:
            sub = Subscription(
                user_id=user.id,
                plan_id=plan.id,
                status="pending_payment",
                provider="gateway",
                provider_subscription_id=order.order_tracking_id,
                is_development_mode=False,
            )
            db.add(sub)
        else:
            sub.plan_id = plan.id
            sub.status = "pending_payment"
            sub.provider = "gateway"
            sub.provider_subscription_id = order.order_tracking_id
            sub.is_development_mode = False
            sub.canceled_at = None
        db.commit()
        db.refresh(sub)
        record_usage_event(
            db,
            user.id,
            "checkout_initiated",
            metadata={"plan_slug": plan.slug, "order_tracking_id": order.order_tracking_id},
        )
        return SubscriptionChangeResult(
            subscription=sub,
            checkout_url=order.checkout_url,
            requires_checkout=True,
        )

    def confirm_payment(self, db: Session, order_tracking_id: str) -> Optional[Subscription]:
        sub = db.scalar(
            select(Subscription).where(Subscription.provider_subscription_id == order_tracking_id)
        )
        if sub is None:
            return None

        token = self.client.request_access_token()
        tx = self.client.get_transaction_status(token, order_tracking_id)
        now = datetime.now(timezone.utc)
        if tx.status_code == 1:  # COMPLETED
            sub.status = "active"
            sub.canceled_at = None
            sub.current_period_start = now
            sub.current_period_end = now + timedelta(days=30)
            db.commit()
            db.refresh(sub)
            record_usage_event(
                db,
                sub.user_id,
                "payment_completed",
                metadata={"order_tracking_id": order_tracking_id, "amount": tx.amount, "currency": tx.currency},
            )
        elif tx.status_code in (2, 3):  # FAILED or REVERSED
            sub.status = "payment_failed"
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
    """Honest unavailable state when production billing is enabled without gateway credentials."""

    def change_subscription(
        self,
        db: Session,
        user: User,
        plan: SubscriptionPlan,
    ) -> SubscriptionChangeResult:
        raise PaymentGatewayError(
            "Online billing is currently unavailable. Configure payment gateway credentials on the server."
        )

    def cancel_subscription(self, db: Session, subscription: Subscription) -> Subscription:
        raise PaymentGatewayError("Online billing is currently unavailable.")


def get_billing_provider() -> BillingProvider:
    settings = get_settings()
    if settings.billing_mode == "development":
        return LocalDevBillingProvider()
    if (
        settings.payment_provider.lower() == "pesapal"
        and settings.pesapal_consumer_key
        and settings.pesapal_consumer_secret
    ):
        return PesapalBillingProvider()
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
