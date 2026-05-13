from celery import Celery
from celery.schedules import crontab

from shared.config import settings

celery_app = Celery(
    "eatsync",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "workers.tasks.reminder_tasks",
        "workers.tasks.accountability_tasks",
        "workers.tasks.grocery_tasks",
        "workers.tasks.memory_tasks",
        "workers.tasks.voice_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=False,
    task_routes={
        "workers.tasks.voice_tasks.*": {"queue": "voice"},
        "workers.tasks.reminder_tasks.*": {"queue": "reminders"},
        "workers.tasks.accountability_tasks.*": {"queue": "accountability"},
        "workers.tasks.memory_tasks.*": {"queue": "memory"},
    },
    task_reject_on_worker_lost=True,
    acks_late=True,
    beat_schedule={
        "daily-adherence-check": {
            "task": "workers.tasks.accountability_tasks.run_daily_adherence_check_all_users",
            "schedule": crontab(hour=21, minute=30),
        },
        "weekly-grocery-reminder": {
            "task": "workers.tasks.grocery_tasks.send_weekly_grocery_prompt_all_users",
            "schedule": crontab(hour=10, minute=0, day_of_week=0),
        },
        "memory-compression-sweep": {
            "task": "workers.tasks.memory_tasks.compress_stale_sessions_all_users",
            "schedule": crontab(hour="*/6"),
        },
        "cart-expiry-cleanup": {
            "task": "workers.tasks.grocery_tasks.expire_stale_carts",
            "schedule": crontab(hour=2, minute=0),
        },
    },
)
