import hashlib
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.constants import AccountStatus, WalletTransactionType
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    UnauthorizedError,
)
from app.core.security import (
    create_access_token,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.modules.auth import repository as repo
from app.modules.auth.models import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
)
from app.modules.auth.schemas import LoginRequest, RegisterRequest
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.economy.models import Wallet, WalletTransaction
from app.modules.profiles.models import Profile
from app.modules.ratings.models import UserRating
from app.modules.users.models import User
from app.services.email_service import send_password_reset_email, send_verification_email
from app.utils.random import generate_token
from app.utils.time import utcnow


@dataclass(slots=True)
class IssuedTokens:
    access_token: str
    refresh_token: str
    expires_in: int


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _build_tokens(user: User, refresh_token: str) -> IssuedTokens:
    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role},
    )
    return IssuedTokens(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


def _issue_refresh_token(
    db: AsyncSession,
    user: User,
    user_agent: str | None,
    ip_address: str | None,
) -> str:
    raw_token = generate_token(48)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=_hash_token(raw_token),
            expires_at=utcnow() + timedelta(days=settings.refresh_token_expire_days),
            user_agent=(user_agent or "")[:255] or None,
            ip_address=ip_address,
        )
    )
    return raw_token


async def _grant_starter_cards(db: AsyncSession, user: User) -> None:
    if settings.starter_card_count <= 0:
        return

    result = await db.execute(
        select(PlayerCard)
        .where(PlayerCard.is_active.is_(True))
        .order_by(
            PlayerCard.rarity,
            PlayerCard.overall_rating.desc(),
            PlayerCard.id,
        )
        .limit(settings.starter_card_count)
    )
    for card in result.scalars().all():
        db.add(
            UserCard(
                user_id=user.id,
                card_id=card.id,
                acquired_from="starter",
            )
        )


async def register(
    db: AsyncSession,
    payload: RegisterRequest,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, IssuedTokens, str]:
    if await repo.get_user_by_email(db, payload.email) is not None:
        raise ConflictError("Email is already registered")
    if await repo.get_user_by_username(db, payload.username) is not None:
        raise ConflictError("Username is already taken")

    password_hash = await run_in_threadpool(hash_password, payload.password)
    user = User(
        email=payload.email,
        username=payload.username,
        password_hash=password_hash,
    )
    db.add(user)
    await db.flush()

    db.add(
        Profile(
            user_id=user.id,
            display_name=payload.username,
            level=1,
            xp=0,
        )
    )
    db.add(Wallet(user_id=user.id, balance=settings.starting_coins))
    db.add(
        UserRating(
            user_id=user.id,
            game_type_id=None,
            rating=settings.default_rating,
        )
    )
    if settings.starting_coins > 0:
        db.add(
            WalletTransaction(
                user_id=user.id,
                amount=settings.starting_coins,
                balance_after=settings.starting_coins,
                type=WalletTransactionType.ADMIN_ADJUSTMENT.value,
                description="Starting balance",
            )
        )

    verification_token = generate_token(32)
    db.add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=_hash_token(verification_token),
            expires_at=utcnow()
            + timedelta(hours=settings.email_verification_token_expire_hours),
        )
    )

    refresh_token = _issue_refresh_token(db, user, user_agent, ip_address)
    await _grant_starter_cards(db, user)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError("Email or username is already registered") from exc

    await db.refresh(user)
    send_verification_email(user.email, verification_token)
    return user, _build_tokens(user, refresh_token), verification_token


async def login(
    db: AsyncSession,
    payload: LoginRequest,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, IssuedTokens]:
    user = await repo.get_user_by_email(db, payload.email)
    if user is None:
        raise UnauthorizedError("Invalid email or password")

    password_valid = await run_in_threadpool(
        verify_password, payload.password, user.password_hash
    )
    if not password_valid:
        raise UnauthorizedError("Invalid email or password")

    if user.status != AccountStatus.ACTIVE.value:
        raise ForbiddenError("Account is not active")

    if password_needs_rehash(user.password_hash):
        user.password_hash = await run_in_threadpool(hash_password, payload.password)

    user.last_login_at = utcnow()
    refresh_token = _issue_refresh_token(db, user, user_agent, ip_address)
    await db.commit()
    await db.refresh(user)
    return user, _build_tokens(user, refresh_token)


async def refresh(
    db: AsyncSession,
    raw_refresh_token: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, IssuedTokens]:
    token_hash = _hash_token(raw_refresh_token)
    record = await repo.get_refresh_token_for_update(db, token_hash)
    if record is None:
        raise UnauthorizedError("Invalid refresh token")

    now = utcnow()
    if record.revoked_at is not None:
        await repo.revoke_all_refresh_tokens(db, record.user_id, now)
        await db.commit()
        raise UnauthorizedError("Refresh token has been revoked")

    if record.expires_at <= now:
        raise UnauthorizedError("Refresh token has expired")

    user = await repo.get_user_by_id(db, record.user_id)
    if user is None or user.status != AccountStatus.ACTIVE.value:
        raise UnauthorizedError("Account is not active")

    record.revoked_at = now
    new_refresh_token = _issue_refresh_token(db, user, user_agent, ip_address)
    await db.commit()
    await db.refresh(user)
    return user, _build_tokens(user, new_refresh_token)


async def logout(db: AsyncSession, raw_refresh_token: str | None) -> None:
    if not raw_refresh_token:
        return

    record = await repo.get_refresh_token_for_update(db, _hash_token(raw_refresh_token))
    if record is not None and record.revoked_at is None:
        record.revoked_at = utcnow()
        await db.commit()


async def verify_email(db: AsyncSession, raw_token: str) -> User:
    record = await repo.get_email_verification_token(db, _hash_token(raw_token))
    now = utcnow()
    if record is None or record.used_at is not None or record.expires_at <= now:
        raise BadRequestError("Invalid or expired verification token")

    user = await repo.get_user_by_id(db, record.user_id)
    if user is None:
        raise BadRequestError("Invalid or expired verification token")

    user.email_verified = True
    record.used_at = now
    await db.commit()
    await db.refresh(user)
    return user


async def forgot_password(db: AsyncSession, email: str) -> str | None:
    user = await repo.get_user_by_email(db, email)
    if user is None or user.status != AccountStatus.ACTIVE.value:
        return None

    raw_token = generate_token(32)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_token(raw_token),
            expires_at=utcnow()
            + timedelta(minutes=settings.password_reset_token_expire_minutes),
        )
    )
    await db.commit()
    send_password_reset_email(user.email, raw_token)
    return raw_token


async def reset_password(db: AsyncSession, raw_token: str, new_password: str) -> None:
    record = await repo.get_password_reset_token(db, _hash_token(raw_token))
    now = utcnow()
    if record is None or record.used_at is not None or record.expires_at <= now:
        raise BadRequestError("Invalid or expired password reset token")

    user = await repo.get_user_by_id(db, record.user_id)
    if user is None:
        raise BadRequestError("Invalid or expired password reset token")

    user.password_hash = await run_in_threadpool(hash_password, new_password)
    record.used_at = now
    await repo.revoke_all_refresh_tokens(db, user.id, now)
    await db.commit()


async def get_me(
    db: AsyncSession, user_id: UUID
) -> tuple[Profile | None, Wallet | None]:
    return await repo.get_profile(db, user_id), await repo.get_wallet(db, user_id)
