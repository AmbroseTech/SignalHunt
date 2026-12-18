"""Tests for backend-only Pesapal payment integration, IPN verification, UI isolation, and SMTP email."""
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.notifications.service import NoopEmailProvider, SMTPEmailProvider, get_email_provider


def test_pesapal_checkout_and_ipn_activation_flow(client: TestClient, monkeypatch):
    monkeypatch.setenv("BILLING_MODE", "production")
    monkeypatch.setenv("PAYMENT_PROVIDER", "pesapal")
    monkeypatch.setenv("PESAPAL_ENV", "sandbox")
    monkeypatch.setenv("PESAPAL_CONSUMER_KEY", "test-key")
    monkeypatch.setenv("PESAPAL_CONSUMER_SECRET", "test-secret")
    monkeypatch.setenv("PESAPAL_IPN_ID", "ipn-12345")
    get_settings.cache_clear()

    try:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "payer@example.com",
                "password": "PayerPassword123!",
                "full_name": "Paying Founder",
            },
        )
        assert reg.status_code == 201
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # Mock Pesapal RequestToken + SubmitOrderRequest
        token_resp = MagicMock()
        token_resp.raise_for_status.return_value = None
        token_resp.json.return_value = {"token": "mock-jwt-token"}

        order_resp = MagicMock()
        order_resp.raise_for_status.return_value = None
        order_resp.json.return_value = {
            "order_tracking_id": "trk-order-9999",
            "merchant_reference": "SH-PRO-TEST",
            "redirect_url": "https://checkout.example.com/pay/trk-order-9999",
        }

        status_resp = MagicMock()
        status_resp.raise_for_status.return_value = None
        status_resp.json.return_value = {
            "status_code": 1,
            "payment_status_description": "COMPLETED",
            "amount": 29.0,
            "currency": "USD",
            "confirmation_code": "CONF123",
        }

        with patch("app.billing.pesapal.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value.__enter__.return_value
            mock_client.post.side_effect = [token_resp, order_resp, token_resp]
            mock_client.get.return_value = status_resp

            # Initiate paid upgrade
            upgrade = client.post("/api/v1/billing/change-plan", headers=headers, json={"plan_slug": "pro"})
            assert upgrade.status_code == 200
            data = upgrade.json()
            assert data["status"] == "pending_payment"
            assert data["requires_checkout"] is True
            assert data["checkout_url"] == "https://checkout.example.com/pay/trk-order-9999"
            assert "pesapal" not in str(data).lower()

            # Simulate background IPN callback from payment gateway
            ipn = client.get(
                "/api/v1/billing/webhook/ipn",
                params={
                    "OrderTrackingId": "trk-order-9999",
                    "OrderMerchantReference": "SH-PRO-TEST",
                    "OrderNotificationType": "IPNCHANGE",
                },
            )
            assert ipn.status_code == 200
            assert ipn.json()["status"] == 200

        # Subscription is now active and never leaks provider name in UI payload
        sub = client.get("/api/v1/billing/subscription", headers=headers)
        assert sub.status_code == 200
        sub_json = sub.json()
        assert sub_json["status"] == "active"
        assert sub_json["plan_slug"] == "pro"
        assert "pesapal" not in str(sub_json).lower()
    finally:
        get_settings.cache_clear()


def test_frontend_ui_never_mentions_pesapal():
    frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
    for ext in ("*.ts", "*.tsx"):
        for path in frontend_dir.rglob(ext):
            if "node_modules" in path.parts or ".next" in path.parts:
                continue
            content = path.read_text(encoding="utf-8", errors="ignore").lower()
            assert "pesapal" not in content, f"Frontend file {path} must not mention Pesapal"


def test_email_provider_selection_and_smtp_mock(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    get_settings.cache_clear()
    assert isinstance(get_email_provider(), NoopEmailProvider)

    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "user")
    monkeypatch.setenv("SMTP_PASSWORD", "pass")
    get_settings.cache_clear()
    try:
        provider = get_email_provider()
        assert isinstance(provider, SMTPEmailProvider)
        with patch("app.notifications.service.smtplib.SMTP") as mock_smtp:
            sent = provider.send_email("founder@example.com", "Alert", "New trend detected")
            assert sent is True
            mock_smtp.return_value.__enter__.return_value.send_message.assert_called_once()
    finally:
        get_settings.cache_clear()
