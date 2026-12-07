# backend/app/celery_worker.py
from celery import Celery
import os

# Configuración de Redis (necesitas Redis instalado localmente o usar Redis Cloud)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "vs_metrics",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Lima",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    beat_schedule={
        "fetch-all-platforms-daily": {
            "task": "app.tasks.fetch_all_platforms_data",
            "schedule": 86400.0,  # 24 horas
            "options": {"queue": "periodic"}
        },
        "classify-existing-videos": {
            "task": "app.tasks.classify_all_existing_videos",
            "schedule": 3600.0,  # 1 hora (solo para migración inicial)
        }
    }
)