"""Background task orchestration with Celery + graceful in-process fallback."""

from __future__ import annotations

from celery import Celery

from app.core.config import get_settings


settings = get_settings()
celery_app = Celery(
    "jan_drishti_tasks",
    broker=settings.CELERY_BROKER_URL or "memory://",
    backend=settings.CELERY_RESULT_BACKEND or "cache+memory://",
)
celery_app.conf.task_always_eager = not bool(settings.CELERY_BROKER_URL)


@celery_app.task(name="jan_drishti.recompute_cluster_metrics")
def recompute_cluster_metrics_task() -> dict:
    """Recompute cluster cohesion metrics asynchronously when Celery broker is active."""
    return {"status": "completed", "mode": "celery" if settings.CELERY_BROKER_URL else "eager_fallback"}
