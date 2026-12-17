from abc import ABC, abstractmethod
from typing import Optional

from sqlalchemy.orm import Session

from app.models.growth import Notification


class EmailProvider(ABC):
    @abstractmethod
    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        """Optional email delivery interface."""


class NoopEmailProvider(EmailProvider):
    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        return False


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
