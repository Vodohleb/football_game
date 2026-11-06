import asyncio

from app.core.database import SessionFactory, dispose_engine
from app.modules.games import service as game_service
from app.modules.quests import service as quest_service
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.ping")
def ping() -> str:
    return "pong"


@celery_app.task(name="app.workers.tasks.expire_game_sessions")
def expire_game_sessions() -> int:
    async def _run() -> int:
        try:
            async with SessionFactory() as db:
                return await game_service.expire_stale_sessions(db)
        finally:
            await dispose_engine()

    return asyncio.run(_run())


@celery_app.task(name="app.workers.tasks.expire_user_quests")
def expire_user_quests() -> int:
    async def _run() -> int:
        try:
            async with SessionFactory() as db:
                return await quest_service.expire_stale_user_quests(db)
        finally:
            await dispose_engine()

    return asyncio.run(_run())
