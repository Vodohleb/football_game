from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    AccountStatus,
    UserRole,
    WalletTransactionType,
)
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.modules.admin import schemas
from app.modules.admin.models import (
    AntiCheatEvent,
    AppSetting,
    AuditLog,
    ContentVersion,
    DailyLoginReward,
)
from app.modules.economy.models import Wallet, WalletTransaction
from app.modules.games.models import GameResult, GameSession
from app.modules.packs.models import PackOpening
from app.modules.pvp.models import PvpMatch
from app.modules.users.models import User
from app.services import audit_service, wallet_service
from app.utils.pagination import PageParams
from app.utils.time import utcnow


async def _get_user_or_404(db: AsyncSession, user_id: UUID) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user


async def list_users(
    db: AsyncSession, page: PageParams, search: str | None
) -> tuple[list[schemas.AdminUserRead], int]:
    conditions = []
    if search:
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                User.email.ilike(pattern),
                User.username.ilike(pattern),
            )
        )

    total = int(
        await db.scalar(
            select(func.count()).select_from(User).where(*conditions)
        )
        or 0
    )
    result = await db.execute(
        select(User)
        .where(*conditions)
        .order_by(User.created_at.desc(), User.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    users = [
        schemas.AdminUserRead.model_validate(user)
        for user in result.scalars().all()
    ]
    return users, total


async def update_user(
    db: AsyncSession,
    admin: User,
    user_id: UUID,
    payload: schemas.AdminUserUpdateRequest,
) -> schemas.AdminUserRead:
    if not payload.model_fields_set:
        raise BadRequestError("No fields to update")

    user = await _get_user_or_404(db, user_id)

    if "role" in payload.model_fields_set:
        if admin.role != UserRole.SUPERADMIN.value:
            raise ForbiddenError(
                "Only superadmin can change roles"
            )
        if payload.role is None:
            raise BadRequestError("Role cannot be null")
        user.role = payload.role

    if "status" in payload.model_fields_set:
        if payload.status is None:
            raise BadRequestError("Status cannot be null")
        if user.id == admin.id and payload.status != AccountStatus.ACTIVE.value:
            raise BadRequestError("Cannot deactivate your own account")
        user.status = payload.status

    if "email_verified" in payload.model_fields_set:
        if payload.email_verified is None:
            raise BadRequestError("email_verified cannot be null")
        user.email_verified = payload.email_verified

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="USER_UPDATE",
        entity_type="user",
        entity_id=str(user.id),
        details={
            field: getattr(payload, field)
            for field in payload.model_fields_set
        },
    )
    await db.commit()
    await db.refresh(user)
    return schemas.AdminUserRead.model_validate(user)


async def adjust_balance(
    db: AsyncSession,
    admin: User,
    payload: schemas.EconomyAdjustRequest,
) -> schemas.AdminTransactionRead:
    user = await _get_user_or_404(db, payload.user_id)

    transaction = await wallet_service.process_transaction(
        db,
        user_id=user.id,
        amount=payload.amount,
        transaction_type=WalletTransactionType.ADMIN_ADJUSTMENT,
        idempotency_key=payload.idempotency_key,
        description=payload.reason,
    )
    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="ECONOMY_ADJUST",
        entity_type="user",
        entity_id=str(user.id),
        details={
            "amount": payload.amount,
            "reason": payload.reason,
            "balance_after": transaction.balance_after,
        },
    )
    await db.commit()
    await db.refresh(transaction)

    return schemas.AdminTransactionRead(
        id=transaction.id,
        user_id=user.id,
        username=user.username,
        email=user.email,
        amount=transaction.amount,
        balance_after=transaction.balance_after,
        type=transaction.type,
        description=transaction.description,
        created_at=transaction.created_at,
    )


async def list_transactions(
    db: AsyncSession,
    page: PageParams,
    user_id: UUID | None,
    transaction_type: str | None,
) -> tuple[list[schemas.AdminTransactionRead], int]:
    conditions = []
    if user_id is not None:
        conditions.append(WalletTransaction.user_id == user_id)
    if transaction_type is not None:
        conditions.append(WalletTransaction.type == transaction_type)

    total = int(
        await db.scalar(
            select(func.count())
            .select_from(WalletTransaction)
            .where(*conditions)
        )
        or 0
    )
    result = await db.execute(
        select(WalletTransaction, User)
        .join(User, WalletTransaction.user_id == User.id)
        .where(*conditions)
        .order_by(WalletTransaction.created_at.desc(), WalletTransaction.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    items = [
        schemas.AdminTransactionRead(
            id=transaction.id,
            user_id=user.id,
            username=user.username,
            email=user.email,
            amount=transaction.amount,
            balance_after=transaction.balance_after,
            type=transaction.type,
            description=transaction.description,
            created_at=transaction.created_at,
        )
        for transaction, user in result.all()
    ]
    return items, total


async def list_audit_logs(
    db: AsyncSession,
    page: PageParams,
    action: str | None,
    admin_user_id: UUID | None,
) -> tuple[list[schemas.AuditLogRead], int]:
    conditions = []
    if action is not None:
        conditions.append(AuditLog.action == action)
    if admin_user_id is not None:
        conditions.append(AuditLog.admin_user_id == admin_user_id)

    total = int(
        await db.scalar(
            select(func.count()).select_from(AuditLog).where(*conditions)
        )
        or 0
    )
    result = await db.execute(
        select(AuditLog, User)
        .outerjoin(User, AuditLog.admin_user_id == User.id)
        .where(*conditions)
        .order_by(AuditLog.created_at.desc(), AuditLog.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    items = [
        schemas.AuditLogRead(
            id=entry.id,
            admin_user_id=entry.admin_user_id,
            admin_username=admin.username if admin else None,
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            details=entry.details,
            created_at=entry.created_at,
        )
        for entry, admin in result.all()
    ]
    return items, total


async def list_anti_cheat_events(
    db: AsyncSession,
    page: PageParams,
    user_id: UUID | None,
    severity: str | None,
    resolved: bool | None,
) -> tuple[list[schemas.AntiCheatEventRead], int]:
    conditions = []
    if user_id is not None:
        conditions.append(AntiCheatEvent.user_id == user_id)
    if severity is not None:
        conditions.append(AntiCheatEvent.severity == severity)
    if resolved is not None:
        conditions.append(AntiCheatEvent.resolved.is_(resolved))

    total = int(
        await db.scalar(
            select(func.count())
            .select_from(AntiCheatEvent)
            .where(*conditions)
        )
        or 0
    )
    result = await db.execute(
        select(AntiCheatEvent, User)
        .outerjoin(User, AntiCheatEvent.user_id == User.id)
        .where(*conditions)
        .order_by(AntiCheatEvent.created_at.desc(), AntiCheatEvent.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    items = [
        schemas.AntiCheatEventRead(
            id=event.id,
            user_id=event.user_id,
            username=user.username if user else None,
            event_type=event.event_type,
            severity=event.severity,
            details=event.details,
            resolved=event.resolved,
            created_at=event.created_at,
        )
        for event, user in result.all()
    ]
    return items, total


async def analytics_overview(
    db: AsyncSession,
) -> schemas.AnalyticsOverview:
    now = utcnow()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    users_total = int(
        await db.scalar(select(func.count()).select_from(User)) or 0
    )
    users_active = int(
        await db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.status == AccountStatus.ACTIVE.value)
        )
        or 0
    )
    users_blocked = int(
        await db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.status == AccountStatus.BLOCKED.value)
        )
        or 0
    )
    new_users_today = int(
        await db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.created_at >= day_start)
        )
        or 0
    )
    game_sessions_total = int(
        await db.scalar(select(func.count()).select_from(GameSession)) or 0
    )
    games_completed = int(
        await db.scalar(select(func.count()).select_from(GameResult)) or 0
    )
    active_sessions = int(
        await db.scalar(
            select(func.count())
            .select_from(GameSession)
            .where(GameSession.status == "STARTED")
        )
        or 0
    )
    pvp_matches_finished = int(
        await db.scalar(
            select(func.count())
            .select_from(PvpMatch)
            .where(PvpMatch.status == "FINISHED")
        )
        or 0
    )
    packs_opened_total = int(
        await db.scalar(select(func.count()).select_from(PackOpening)) or 0
    )
    coins_total = int(
        await db.scalar(select(func.coalesce(func.sum(Wallet.balance), 0)))
        or 0
    )
    anti_cheat_events_total = int(
        await db.scalar(select(func.count()).select_from(AntiCheatEvent))
        or 0
    )
    anti_cheat_events_unresolved = int(
        await db.scalar(
            select(func.count())
            .select_from(AntiCheatEvent)
            .where(AntiCheatEvent.resolved.is_(False))
        )
        or 0
    )

    return schemas.AnalyticsOverview(
        users_total=users_total,
        users_active=users_active,
        users_blocked=users_blocked,
        new_users_today=new_users_today,
        game_sessions_total=game_sessions_total,
        games_completed=games_completed,
        active_sessions=active_sessions,
        pvp_matches_finished=pvp_matches_finished,
        packs_opened_total=packs_opened_total,
        coins_total=coins_total,
        anti_cheat_events_total=anti_cheat_events_total,
        anti_cheat_events_unresolved=anti_cheat_events_unresolved,
    )


async def list_settings(
    db: AsyncSession,
) -> list[schemas.AppSettingRead]:
    result = await db.execute(select(AppSetting).order_by(AppSetting.key))
    return [
        schemas.AppSettingRead.model_validate(setting)
        for setting in result.scalars().all()
    ]


async def upsert_setting(
    db: AsyncSession,
    admin: User,
    key: str,
    payload: schemas.AppSettingUpsertRequest,
) -> schemas.AppSettingRead:
    if len(key) > 64:
        raise BadRequestError("Setting key is too long")

    setting = await db.get(AppSetting, key)
    if setting is None:
        setting = AppSetting(
            key=key,
            value=payload.value,
            description=payload.description,
            updated_by=admin.id,
        )
        db.add(setting)
    else:
        setting.value = payload.value
        setting.description = payload.description
        setting.updated_by = admin.id

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="SETTING_UPSERT",
        entity_type="setting",
        entity_id=key,
        details={"value": payload.value},
    )
    await db.commit()
    await db.refresh(setting)
    return schemas.AppSettingRead.model_validate(setting)


async def list_content_versions(
    db: AsyncSession,
) -> list[schemas.ContentVersionRead]:
    result = await db.execute(
        select(ContentVersion).order_by(ContentVersion.created_at.desc())
    )
    return [
        schemas.ContentVersionRead.model_validate(version)
        for version in result.scalars().all()
    ]


async def create_content_version(
    db: AsyncSession,
    admin: User,
    payload: schemas.ContentVersionCreateRequest,
) -> schemas.ContentVersionRead:
    version = ContentVersion(
        content_type=payload.content_type,
        version=payload.version,
        notes=payload.notes,
        created_by=admin.id,
    )
    db.add(version)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(
            "Content version already exists", code="VERSION_EXISTS"
        ) from exc

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="CONTENT_VERSION_CREATE",
        entity_type=payload.content_type,
        entity_id=payload.version,
        details={"notes": payload.notes},
    )
    await db.commit()
    await db.refresh(version)
    return schemas.ContentVersionRead.model_validate(version)


async def list_daily_rewards(
    db: AsyncSession,
) -> list[schemas.DailyRewardRead]:
    result = await db.execute(
        select(DailyLoginReward).order_by(DailyLoginReward.day_number)
    )
    return [
        schemas.DailyRewardRead.model_validate(reward)
        for reward in result.scalars().all()
    ]


async def upsert_daily_reward(
    db: AsyncSession,
    admin: User,
    day_number: int,
    payload: schemas.DailyRewardUpsertRequest,
) -> schemas.DailyRewardRead:
    if day_number <= 0:
        raise BadRequestError("day_number must be positive")

    reward = await db.scalar(
        select(DailyLoginReward).where(
            DailyLoginReward.day_number == day_number
        )
    )
    if reward is None:
        reward = DailyLoginReward(
            day_number=day_number,
            coins=payload.coins,
            xp=payload.xp,
            is_active=payload.is_active,
        )
        db.add(reward)
    else:
        reward.coins = payload.coins
        reward.xp = payload.xp
        reward.is_active = payload.is_active

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="DAILY_REWARD_UPSERT",
        entity_type="daily_reward",
        entity_id=str(day_number),
        details={
            "coins": payload.coins,
            "xp": payload.xp,
            "is_active": payload.is_active,
        },
    )
    await db.commit()
    await db.refresh(reward)
    return schemas.DailyRewardRead.model_validate(reward)
