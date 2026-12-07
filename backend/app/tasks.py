# backend/app/tasks.py
import asyncio
from datetime import datetime
from .celery_worker import celery_app
from .database import SessionLocal
from . import crud, instagram_api, youtube_api
from .models import Video


@celery_app.task(name="app.tasks.fetch_youtube_channel")
def fetch_youtube_channel_task(channel_id: str):
    """Tarea para actualizar los videos recientes de un canal de YouTube."""
    db = SessionLocal()
    try:
        videos_list = youtube_api.search_channel_videos(channel_id, max_results=50)
        video_ids = [v["video_id"] for v in videos_list]
        details = youtube_api.get_video_details(video_ids)

        for video in details:
            crud.create_or_update_video(db, video)
            crud.save_daily_stats(
                db,
                video["video_id"],
                {
                    "date": datetime.utcnow(),
                    "views": video.get("views", 0),
                    "likes": video.get("likes", 0),
                    "comments": video.get("comments", 0),
                },
            )

        crud.update_channel_last_fetched(db, channel_id)
        return {
            "status": "success",
            "channel_id": channel_id,
            "updated_videos": len(details),
        }
    except Exception as exc:
        return {"status": "error", "channel_id": channel_id, "error": str(exc)}
    finally:
        db.close()


@celery_app.task(name="app.tasks.fetch_instagram_account")
def fetch_instagram_account_task(account_id: str, access_token: str):
    """Tarea para actualizar una cuenta de Instagram."""
    db = SessionLocal()
    try:
        instagram_api.instagram_api.access_token = access_token
        media_list = asyncio.run(
            instagram_api.instagram_api.get_user_media(account_id)
        )

        saved = 0
        for media in media_list:
            timestamp = media.get("timestamp", "")
            published_at = (
                datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if timestamp
                else datetime.utcnow()
            )
            video_data = {
                "video_id": str(media["id"])[:20],
                "title": (media.get("caption") or "")[:500],
                "channel_id": account_id,
                "channel_title": media.get("username", ""),
                "published_at": published_at,
                "views": 0,
                "likes": media.get("like_count", 0),
                "comments": media.get("comments_count", 0),
            }
            crud.create_or_update_video(db, video_data)
            saved += 1

        return {"status": "success", "account_id": account_id, "saved": saved}
    except Exception as exc:
        return {"status": "error", "account_id": account_id, "error": str(exc)}
    finally:
        db.close()


@celery_app.task(name="app.tasks.fetch_all_platforms_data")
def fetch_all_platforms_data():
    """Tarea periódica para actualizar todos los canales monitoreados."""
    db = SessionLocal()
    try:
        channels = crud.get_all_monitored_channels(db)
    finally:
        db.close()

    results = []
    for channel in channels:
        if channel.channel_id:
            task = fetch_youtube_channel_task.delay(channel.channel_id)
            results.append(
                {
                    "platform": "youtube",
                    "account": channel.channel_name or channel.channel_id,
                    "task_id": task.id,
                }
            )

    return {"status": "started", "tasks": results}


@celery_app.task(name="app.tasks.classify_all_existing_videos")
def classify_all_existing_videos():
    """Calcula la clasificación de todos los videos almacenados."""
    db = SessionLocal()
    try:
        videos = db.query(Video).all()
        counts = {"video": 0, "short": 0, "live": 0, "premiere": 0}
        for video in videos:
            content_type = youtube_api.classify_youtube_video(
                {
                    "title": video.title or "",
                    "description": video.description or "",
                    "tags": video.tags or [],
                    "duration_seconds": video.duration_seconds or 0,
                    "live_start_time": video.live_start_time,
                }
            )
            counts[content_type] = counts.get(content_type, 0) + 1
        return {"total": len(videos), "breakdown": counts}
    finally:
        db.close()
