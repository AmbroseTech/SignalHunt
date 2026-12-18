"""In-app notifications with optional SMTP email delivery."""
import logging
import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.growth import Notification

logger = logging.getLogger(__name__)


class EmailProvider(ABC):
    @abstractmethod
    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        """Optional email delivery interface."""


class NoopEmailProvider(EmailProvider):
    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        return False


class SMTPEmailProvider(EmailProvider):
    def __init__(self) -> None:
        self.settings = get_settings()

    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        if not self.settings.smtp_host:
            return False
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.settings.smtp_from_email
        msg["To"] = to_email
        msg.set_content(body)
        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=15) as server:
                if self.settings.smtp_use_tls:
                    server.starttls()
                if self.settings.smtp_username and self.settings.smtp_password:
                    server.login(self.settings.smtp_username, self.settings.smtp_password)
                server.send_message(msg)
            return True
        except Exception as exc:
            logger.warning("SMTP email delivery failed: %s", exc)
            return False


def get_email_provider() -> EmailProvider:
    settings = get_settings()
    if settings.smtp_host:
        return SMTPEmailProvider()
    return NoopEmailProvider()


def create_notification(
    db: Session,
    user_id: str,
    title: str,
    body: str,
    notification_type: str = "info",
    link_url: Optional[str] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title[:200],
        body=body,
        notification_type=notification_type,
        link_url=link_url,
        is_read=False,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif
