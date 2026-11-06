from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import UnauthorizedError
from app.core.rate_limit import enforce_rate_limit
from app.core.responses import success
from app.modules.auth import service
from app.modules.auth.cookies import (
    clear_refresh_cookie,
    extract_refresh_token,
    set_refresh_cookie,
)
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import (
    ForgotPasswordData,
    ForgotPasswordRequest,
    LoginData,
    LoginRequest,
    LogoutRequest,
    MessageData,
    RefreshData,
    RefreshRequest,
    RegisterData,
    RegisterRequest,
    ResetPasswordRequest,
    TokensRead,
    VerifyEmailRequest,
)
from app.modules.economy.schemas import WalletRead
from app.modules.profiles.schemas import ProfileRead
from app.modules.users.models import User
from app.modules.users.schemas import MeData, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _tokens_read(tokens: service.IssuedTokens) -> TokensRead:
    return TokensRead(
        access_token=tokens.access_token,
        token_type="bearer",
        expires_in=tokens.expires_in,
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    user, tokens, verification_token = await service.register(
        db,
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=_client_ip(request),
    )
    set_refresh_cookie(response, tokens.refresh_token)

    data = RegisterData(
        user=UserRead.model_validate(user),
        tokens=_tokens_read(tokens),
        verification_token=(
            verification_token if settings.expose_auth_tokens else None
        ),
    )
    return success(data.model_dump(mode="json"))


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    await enforce_rate_limit(
        f"login:{_client_ip(request)}:{payload.email}",
        settings.login_rate_limit,
        settings.login_rate_window_seconds,
    )

    user, tokens = await service.login(
        db,
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=_client_ip(request),
    )
    set_refresh_cookie(response, tokens.refresh_token)

    data = LoginData(
        user=UserRead.model_validate(user),
        tokens=_tokens_read(tokens),
    )
    return success(data.model_dump(mode="json"))


@router.post("/refresh")
async def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    raw_token = extract_refresh_token(
        request, payload.refresh_token if payload else None
    )
    if not raw_token:
        raise UnauthorizedError("Refresh token is required")

    user, tokens = await service.refresh(
        db,
        raw_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=_client_ip(request),
    )
    set_refresh_cookie(response, tokens.refresh_token)

    data = RefreshData(tokens=_tokens_read(tokens))
    return success(data.model_dump(mode="json"))


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    raw_token = extract_refresh_token(
        request, payload.refresh_token if payload else None
    )
    await service.logout(db, raw_token)
    clear_refresh_cookie(response)
    return success(MessageData(message="Logged out").model_dump(mode="json"))


@router.post("/verify-email")
async def verify_email(
    payload: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
):
    await service.verify_email(db, payload.token)
    return success(MessageData(message="Email verified").model_dump(mode="json"))


@router.post("/forgot-password")
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await enforce_rate_limit(
        f"forgot:{_client_ip(request)}",
        settings.forgot_rate_limit,
        settings.forgot_rate_window_seconds,
    )

    reset_token = await service.forgot_password(db, payload.email)
    data = ForgotPasswordData(
        message="If the email is registered, a password reset link has been sent",
        reset_token=reset_token if settings.expose_auth_tokens else None,
    )
    return success(data.model_dump(mode="json"))


@router.post("/reset-password")
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    await service.reset_password(db, payload.token, payload.new_password)
    return success(MessageData(message="Password has been reset").model_dump(mode="json"))


@router.get("/me")
async def me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile, wallet = await service.get_me(db, current_user.id)
    data = MeData(
        user=UserRead.model_validate(current_user),
        profile=ProfileRead.model_validate(profile) if profile else None,
        wallet=WalletRead.model_validate(wallet) if wallet else None,
    )
    return success(data.model_dump(mode="json"))
