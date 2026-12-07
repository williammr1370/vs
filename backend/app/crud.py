# backend/app/crud.py
from datetime import datetime
from typing import Dict, Optional
from sqlalchemy.orm import Session
from . import models


def get_video_by_id(db: Session, video_id: str):
    """Obtener un video por su ID de YouTube."""
    return db.query(models.Video).filter(models.Video.video_id == video_id).first()


def get_videos_by_channel(db: Session, channel_id: str, limit: int = 50):
    """Obtener videos de un canal ordenados del más reciente al más antiguo."""
    return (
        db.query(models.Video)
        .filter(models.Video.channel_id == channel_id)
        .order_by(models.Video.published_at.desc())
        .limit(limit)
        .all()
    )


def create_or_update_video(db: Session, video_data: Dict):
    """Crear o actualizar un video guardando todos los campos soportados por el modelo."""
    video_id = video_data.get("video_id")
    if not video_id:
        raise ValueError("video_data debe incluir 'video_id'")

    existing = get_video_by_id(db, video_id)

    has_captions = video_data.get("has_captions")
    if has_captions is None:
        has_captions = bool(video_data.get("caption", False))

    safe_video_data = {
        "video_id": video_id,
        "title": video_data.get("title", ""),
        "description": video_data.get("description"),
        "channel_id": video_data.get("channel_id", ""),
        "channel_title": video_data.get("channel_title", ""),
        "published_at": video_data.get("published_at"),
        "duration": video_data.get("duration", "PT0S"),
        "duration_seconds": video_data.get("duration_seconds", 0),
        "views": video_data.get("views", 0),
        "likes": video_data.get("likes", 0),
        "dislikes": video_data.get("dislikes", 0),
        "comments": video_data.get("comments", 0),
        "favorites": video_data.get("favorites", 0),
        "category_id": video_data.get("category_id"),
        "tags": video_data.get("tags", []),
        "privacy_status": video_data.get("privacy_status", "public"),
        "embeddable": video_data.get("embeddable", True),
        "made_for_kids": video_data.get("made_for_kids", False),
        "has_captions": has_captions,
        "licensed_content": video_data.get("licensed_content", False),
        "live_start_time": video_data.get("live_start_time"),
        "live_end_time": video_data.get("live_end_time"),
        "concurrent_viewers": video_data.get("concurrent_viewers", 0),
    }

    if existing:
        for key, value in safe_video_data.items():
            if value is not None:
                setattr(existing, key, value)
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing

    new_video = models.Video(**safe_video_data)
    db.add(new_video)
    db.commit()
    db.refresh(new_video)
    return new_video


def get_daily_stats(db: Session, video_id: str, days: int = 7):
    """Obtener estadísticas diarias de un video."""
    return (
        db.query(models.DailyStats)
        .filter(models.DailyStats.video_id == video_id)
        .order_by(models.DailyStats.date.desc())
        .limit(days)
        .all()
    )


def save_daily_stats(db: Session, video_id: str, stats: Dict):
    """Guardar estadísticas diarias de un video."""
    daily_stats = models.DailyStats(
        video_id=video_id,
        date=stats.get("date") or datetime.utcnow(),
        views=stats.get("views", 0),
        likes=stats.get("likes", 0),
        comments=stats.get("comments", 0),
    )
    db.add(daily_stats)
    db.commit()
    db.refresh(daily_stats)
    return daily_stats


# ========== Funciones para MonitoredChannel ==========
def get_all_monitored_channels(db: Session, active_only: bool = True):
    """Obtener todos los canales monitoreados."""
    query = db.query(models.MonitoredChannel)
    if active_only:
        query = query.filter(models.MonitoredChannel.is_active == True)
    return query.order_by(models.MonitoredChannel.id.asc()).all()


def add_monitored_channel(
    db: Session,
    channel_url: str,
    channel_id: Optional[str] = None,
    channel_name: Optional[str] = None,
    channel_country: Optional[str] = None,
    subscriber_count: int = 0,
    total_views: int = 0,
    video_count: int = 0,
):
    """Agregar un canal a la lista de monitoreo evitando duplicados."""
    existing = (
        db.query(models.MonitoredChannel)
        .filter(models.MonitoredChannel.channel_url.ilike(channel_url))
        .first()
    )

    if not existing and channel_id:
        existing = (
            db.query(models.MonitoredChannel)
            .filter(models.MonitoredChannel.channel_id == channel_id)
            .first()
        )

    if existing:
        if channel_id and not existing.channel_id:
            existing.channel_id = channel_id
        if channel_name:
            existing.channel_name = channel_name
        if channel_country:
            existing.channel_country = channel_country
        if subscriber_count:
            existing.subscriber_count = subscriber_count
        if total_views:
            existing.total_views = total_views
        if video_count:
            existing.video_count = video_count
        existing.is_active = True
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing

    new_channel = models.MonitoredChannel(
        channel_url=channel_url,
        channel_id=channel_id,
        channel_name=channel_name,
        channel_country=channel_country,
        subscriber_count=subscriber_count or 0,
        total_views=total_views or 0,
        video_count=video_count or 0,
        is_active=True,
    )
    db.add(new_channel)
    db.commit()
    db.refresh(new_channel)
    return new_channel


def update_channel_last_fetched(db: Session, channel_id: str):
    """Actualizar timestamp de última consulta."""
    channel = (
        db.query(models.MonitoredChannel)
        .filter(models.MonitoredChannel.channel_id == channel_id)
        .first()
    )
    if channel:
        channel.last_fetched = datetime.utcnow()
        db.commit()


def update_channel_info(
    db: Session,
    channel_id: str,
    channel_name: Optional[str] = None,
    channel_country: Optional[str] = None,
    subscriber_count: Optional[int] = None,
    total_views: Optional[int] = None,
    video_count: Optional[int] = None,
):
    """Actualizar información y estadísticas de un canal monitoreado."""
    channel = (
        db.query(models.MonitoredChannel)
        .filter(models.MonitoredChannel.channel_id == channel_id)
        .first()
    )

    if channel:
        if channel_name is not None:
            channel.channel_name = channel_name
        if channel_country is not None:
            channel.channel_country = channel_country
        if subscriber_count is not None:
            channel.subscriber_count = subscriber_count
        if total_views is not None:
            channel.total_views = total_views
        if video_count is not None:
            channel.video_count = video_count
        channel.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(channel)
    return channel
