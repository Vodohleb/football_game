from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import UserRole, WalletTransactionType
from app.core.database import get_db
from app.core.responses import success
from app.modules.admin import content, schemas, service, uploads
from app.modules.auth.dependencies import require_roles
from app.modules.users.models import User
from app.utils.pagination import PageParams, build_meta, pagination_params

router = APIRouter(prefix="/admin", tags=["admin"])

AdminUser = Depends(
    require_roles(UserRole.ADMIN, UserRole.SUPERADMIN)
)


@router.get("/users")
async def list_users(
    search: str | None = Query(default=None, max_length=64),
    role: str | None = Query(default=None, max_length=32),
    status: str | None = Query(default=None, max_length=32),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    users, total = await service.list_users(
        db, page, search, role, status
    )
    items = [user.model_dump(mode="json") for user in users]
    return success(items, build_meta(page.page, page.limit, total))


@router.patch("/users/{user_id}")
async def update_user(
    user_id: UUID,
    payload: schemas.AdminUserUpdateRequest,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    user = await service.update_user(db, admin, user_id, payload)
    return success(user.model_dump(mode="json"))


@router.post("/economy/adjust")
async def adjust_balance(
    payload: schemas.EconomyAdjustRequest,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    transaction = await service.adjust_balance(db, admin, payload)
    return success(transaction.model_dump(mode="json"))


@router.get("/economy/transactions")
async def list_transactions(
    user_id: UUID | None = Query(default=None),
    transaction_type: WalletTransactionType | None = Query(
        default=None, alias="type"
    ),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await service.list_transactions(
        db,
        page,
        user_id,
        transaction_type.value if transaction_type else None,
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.get("/audit-logs")
async def list_audit_logs(
    action: str | None = Query(default=None, max_length=64),
    admin_user_id: UUID | None = Query(default=None),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await service.list_audit_logs(
        db, page, action, admin_user_id
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.get("/anti-cheat/events")
async def list_anti_cheat_events(
    user_id: UUID | None = Query(default=None),
    severity: str | None = Query(default=None, max_length=16),
    resolved: bool | None = Query(default=None),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await service.list_anti_cheat_events(
        db, page, user_id, severity, resolved
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.get("/analytics/overview")
async def analytics_overview(
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    overview = await service.analytics_overview(db)
    return success(overview.model_dump(mode="json"))


@router.get("/analytics/games")
async def analytics_games(
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items = await service.game_popularity(db)
    return success([item.model_dump(mode="json") for item in items])


@router.get("/matches")
async def list_matches(
    source: str | None = Query(default=None, max_length=16),
    game_code: str | None = Query(default=None, max_length=32),
    status: str | None = Query(default=None, max_length=32),
    user_id: UUID | None = Query(default=None),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await service.list_matches(
        db,
        page,
        source=source,
        game_code=game_code,
        status=status,
        user_id=user_id,
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.post("/uploads", status_code=201)
async def upload_image(
    file: UploadFile = File(...),
    admin: User = AdminUser,
):
    upload = await uploads.save_image(file)
    return success(upload.model_dump(mode="json"))


@router.get("/settings")
async def list_settings(
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    settings = await service.list_settings(db)
    return success(
        [setting.model_dump(mode="json") for setting in settings]
    )


@router.put("/settings/{key}")
async def upsert_setting(
    key: str,
    payload: schemas.AppSettingUpsertRequest,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    setting = await service.upsert_setting(db, admin, key, payload)
    return success(setting.model_dump(mode="json"))


@router.get("/content-versions")
async def list_content_versions(
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    versions = await service.list_content_versions(db)
    return success(
        [version.model_dump(mode="json") for version in versions]
    )


@router.post("/content-versions")
async def create_content_version(
    payload: schemas.ContentVersionCreateRequest,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    version = await service.create_content_version(db, admin, payload)
    return success(version.model_dump(mode="json"))


@router.get("/daily-login-rewards")
async def list_daily_rewards(
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    rewards = await service.list_daily_rewards(db)
    return success([reward.model_dump(mode="json") for reward in rewards])


@router.put("/daily-login-rewards/{day_number}")
async def upsert_daily_reward(
    day_number: int,
    payload: schemas.DailyRewardUpsertRequest,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    reward = await service.upsert_daily_reward(
        db, admin, day_number, payload
    )
    return success(reward.model_dump(mode="json"))


@router.get("/players")
async def list_players(
    search: str | None = Query(default=None, max_length=64),
    is_active: bool | None = Query(default=None),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await content.list_players(
        db, page, search, is_active
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.post("/players", status_code=201)
async def create_player(
    payload: schemas.AdminPlayerCreate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    player = await content.create_player(db, admin, payload)
    return success(player.model_dump(mode="json"))


@router.patch("/players/{player_id}")
async def update_player(
    player_id: UUID,
    payload: schemas.AdminPlayerUpdate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    player = await content.update_player(
        db, admin, player_id, payload
    )
    return success(player.model_dump(mode="json"))


@router.get("/cards")
async def list_cards(
    search: str | None = Query(default=None, max_length=64),
    player_id: UUID | None = Query(default=None),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await content.list_cards(
        db, page, search, player_id
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.post("/cards", status_code=201)
async def create_card(
    payload: schemas.AdminCardCreate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    card = await content.create_card(db, admin, payload)
    return success(card.model_dump(mode="json"))


@router.patch("/cards/{card_id}")
async def update_card(
    card_id: UUID,
    payload: schemas.AdminCardUpdate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    card = await content.update_card(
        db, admin, card_id, payload
    )
    return success(card.model_dump(mode="json"))


@router.get("/packs")
async def list_packs(
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await content.list_packs(db, page)
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.post("/packs", status_code=201)
async def create_pack(
    payload: schemas.AdminPackCreate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    pack = await content.create_pack(db, admin, payload)
    return success(pack.model_dump(mode="json"))


@router.patch("/packs/{pack_id}")
async def update_pack(
    pack_id: UUID,
    payload: schemas.AdminPackUpdate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    pack = await content.update_pack(
        db, admin, pack_id, payload
    )
    return success(pack.model_dump(mode="json"))


@router.put("/packs/{pack_id}/probabilities")
async def replace_pack_probabilities(
    pack_id: UUID,
    payload: list[schemas.AdminPackProbabilityInput],
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    pack = await content.replace_pack_probabilities(
        db, admin, pack_id, payload
    )
    return success(pack.model_dump(mode="json"))


@router.get("/questions")
async def list_questions(
    game_code: str | None = Query(default=None, max_length=32),
    page: PageParams = Depends(pagination_params),
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    items, total = await content.list_questions(
        db, page, game_code
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.post("/questions", status_code=201)
async def create_question(
    payload: schemas.AdminQuestionCreate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    question = await content.create_question(db, admin, payload)
    return success(question.model_dump(mode="json"))


@router.patch("/questions/{question_id}")
async def update_question(
    question_id: UUID,
    payload: schemas.AdminQuestionUpdate,
    admin: User = AdminUser,
    db: AsyncSession = Depends(get_db),
):
    question = await content.update_question(
        db, admin, question_id, payload
    )
    return success(question.model_dump(mode="json"))
