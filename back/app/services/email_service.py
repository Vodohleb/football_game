from app.core.logging import get_logger

logger = get_logger(__name__)


def send_verification_email(email: str, token: str) -> None:
    logger.info("email_verification_requested", email=email)


def send_password_reset_email(email: str, token: str) -> None:
    logger.info("password_reset_requested", email=email)
