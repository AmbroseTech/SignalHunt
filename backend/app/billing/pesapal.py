"""Backend-only Pesapal API v3 payment gateway client (never surfaced in frontend UI)."""
from dataclasses import dataclass
from typing import Any, Optional

import httpx

PESAPAL_SANDBOX_BASE = "https://cybqa.pesapal.com/pesapalv3"
PESAPAL_LIVE_BASE = "https://pay.pesapal.com/v3"


class PaymentGatewayError(RuntimeError):
    """Generic payment gateway error (safe to surface without leaking provider internals)."""


@dataclass
class PaymentOrderResult:
    order_tracking_id: str
    merchant_reference: str
    checkout_url: str


@dataclass
class PaymentStatusResult:
    order_tracking_id: str
    status_code: int  # 0=INVALID, 1=COMPLETED, 2=FAILED, 3=REVERSED
    payment_status_description: str
    amount: float
    currency: str
    confirmation_code: str = ""


class PesapalClient:
    """HTTP client for Pesapal v3 REST API."""

    def __init__(
        self,
        consumer_key: str,
        consumer_secret: str,
        environment: str = "sandbox",
        timeout_seconds: float = 20.0,
    ) -> None:
        if not consumer_key or not consumer_secret:
            raise PaymentGatewayError("Payment gateway credentials are not configured.")
        self.consumer_key = consumer_key
        self.consumer_secret = consumer_secret
        self.base_url = PESAPAL_LIVE_BASE if environment.lower() == "live" else PESAPAL_SANDBOX_BASE
        self.timeout_seconds = timeout_seconds

    def request_access_token(self) -> str:
        url = f"{self.base_url}/api/Auth/RequestToken"
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(
                    url,
                    json={
                        "consumer_key": self.consumer_key,
                        "consumer_secret": self.consumer_secret,
                    },
                    headers={"Accept": "application/json", "Content-Type": "application/json"},
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise PaymentGatewayError("Unable to authenticate with payment processor.") from exc

        token = data.get("token")
        if not token:
            raise PaymentGatewayError("Payment processor authentication returned no token.")
        return str(token)

    def register_ipn(self, token: str, ipn_url: str, notification_type: str = "GET") -> str:
        url = f"{self.base_url}/api/URLSetup/RegisterIPN"
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(
                    url,
                    json={"url": ipn_url, "ipn_notification_type": notification_type},
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/json",
                        "Content-Type": "application/json",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise PaymentGatewayError("Unable to register payment notification callback.") from exc

        ipn_id = data.get("ipn_id")
        if not ipn_id:
            raise PaymentGatewayError("Payment notification callback registration failed.")
        return str(ipn_id)

    def submit_order(
        self,
        token: str,
        *,
        merchant_reference: str,
        amount: float,
        currency: str,
        description: str,
        callback_url: str,
        notification_id: str,
        customer_email: str,
        customer_name: str = "",
        cancellation_url: Optional[str] = None,
    ) -> PaymentOrderResult:
        url = f"{self.base_url}/api/Transactions/SubmitOrderRequest"
        first_name, _, last_name = (customer_name.strip() or "SignalHunt User").partition(" ")
        payload: dict[str, Any] = {
            "id": merchant_reference[:50],
            "currency": currency.upper(),
            "amount": round(float(amount), 2),
            "description": description[:100],
            "callback_url": callback_url,
            "notification_id": notification_id,
            "billing_address": {
                "email_address": customer_email,
                "first_name": first_name[:50],
                "last_name": (last_name or "Member")[:50],
            },
        }
        if cancellation_url:
            payload["cancellation_url"] = cancellation_url

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(
                    url,
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/json",
                        "Content-Type": "application/json",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise PaymentGatewayError("Unable to initialize checkout session.") from exc

        tracking_id = data.get("order_tracking_id")
        redirect_url = data.get("redirect_url")
        if not tracking_id or not redirect_url:
            raise PaymentGatewayError("Payment processor did not return a valid checkout URL.")
        return PaymentOrderResult(
            order_tracking_id=str(tracking_id),
            merchant_reference=str(data.get("merchant_reference") or merchant_reference),
            checkout_url=str(redirect_url),
        )

    def get_transaction_status(self, token: str, order_tracking_id: str) -> PaymentStatusResult:
        url = f"{self.base_url}/api/Transactions/GetTransactionStatus"
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.get(
                    url,
                    params={"orderTrackingId": order_tracking_id},
                    headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise PaymentGatewayError("Unable to verify payment status.") from exc

        return PaymentStatusResult(
            order_tracking_id=order_tracking_id,
            status_code=int(data.get("status_code", 0)),
            payment_status_description=str(data.get("payment_status_description", "UNKNOWN")),
            amount=float(data.get("amount", 0.0)),
            currency=str(data.get("currency", "USD")),
            confirmation_code=str(data.get("confirmation_code", "")),
        )
