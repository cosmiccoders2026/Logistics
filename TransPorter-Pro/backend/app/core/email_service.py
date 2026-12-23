"""Honest SMTP email delivery adapter for password resets and account invitations.

When NOTIFICATION_PROVIDER=smtp and SMTP_HOST + EMAIL_FROM_ADDRESS are configured,
sends real email via SMTP (STARTTLS supported). Otherwise, returns sent=False without
pretending an email was delivered and never logs raw tokens or passwords.
"""

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailDeliveryResult:
    sent: bool
    provider: str
    detail: str


def send_email(to_address: str, subject: str, body_text: str) -> EmailDeliveryResult:
    """Send a transactional plaintext email only when a real SMTP provider is configured."""
    settings = get_settings()
    if not settings.has_smtp_configured:
        logger.info("Email delivery skipped: no SMTP provider configured (subject=%s).", subject)
        return EmailDeliveryResult(
            sent=False,
            provider=settings.NOTIFICATION_PROVIDER,
            detail="Email provider is not configured; message was not sent.",
        )

    msg = EmailMessage()
    msg["From"] = settings.EMAIL_FROM_ADDRESS
    msg["To"] = to_address
    msg["Subject"] = subject
    msg.set_content(body_text)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as client:
            if settings.SMTP_USE_TLS:
                client.starttls()
            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                client.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            client.send_message(msg)
        return EmailDeliveryResult(sent=True, provider="smtp", detail="Email dispatched via SMTP.")
    except Exception as exc:  # noqa: BLE001
        logger.error("SMTP delivery failed: %s", type(exc).__name__)
        return EmailDeliveryResult(
            sent=False,
            provider="smtp",
            detail="Email delivery failed due to an SMTP transport error.",
        )
