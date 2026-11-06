from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "football_game",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "expire-game-sessions": {
            "task": "app.workers.tasks.expire_game_sessions",
            "schedule": 60.0,
        },
        "expire-user-quests": {
            "task": "app.workers.tasks.expire_user_quests",
            "schedule": 3600.0,
        },
    },
)
