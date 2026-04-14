from celery import Celery
from datetime import datetime
from .youtube_api import get_video_details
from .crud import save_daily_stats

celery_app = Celery(
    "tasks",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

@celery_app.task
def update_all_videos_stats():
    """Actualiza estadísticas de todos los videos monitoreados"""
    videos = get_all_monitored_videos()
    
    for video in videos:
        stats = get_video_details([video.video_id])[0]
        save_daily_stats(video.video_id, stats)
    
    return f"Actualizados {len(videos)} videos"
