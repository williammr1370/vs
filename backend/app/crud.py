# backend/app/crud.py
from sqlalchemy.orm import Session
from . import models
from typing import List, Dict, Optional
from datetime import datetime

def get_video_by_id(db: Session, video_id: str):
    """Obtener un video por su ID de YouTube"""
    return db.query(models.Video).filter(models.Video.video_id == video_id).first()

def get_videos_by_channel(db: Session, channel_id: str, limit: int = 50):
    """Obtener todos los videos de un canal"""
    return db.query(models.Video).filter(
        models.Video.channel_id == channel_id
    ).limit(limit).all()

def create_or_update_video(db: Session, video_data: Dict):
    """Crear o actualizar un video - versión robusta"""
    existing = get_video_by_id(db, video_data["video_id"])
    
    # Asegurar que todos los campos necesarios existen
    # Si falta algún campo, usar valor por defecto
    safe_video_data = {
        "video_id": video_data.get("video_id"),
        "title": video_data.get("title", ""),
        "channel_id": video_data.get("channel_id", ""),
        "channel_title": video_data.get("channel_title", ""),
        "duration": video_data.get("duration", ""),
        "published_at": video_data.get("published_at"),
        "views": video_data.get("views", 0),
        "likes": video_data.get("likes", 0),
        "comments": video_data.get("comments", 0),
    }
    
    if existing:
        # Actualizar existente
        for key, value in safe_video_data.items():
            if value is not None:
                setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Crear nuevo
        new_video = models.Video(**safe_video_data)
        db.add(new_video)
        db.commit()
        db.refresh(new_video)
        return new_video

def get_daily_stats(db: Session, video_id: str, days: int = 7):
    """Obtener estadísticas diarias de un video"""
    return db.query(models.DailyStats).filter(
        models.DailyStats.video_id == video_id
    ).order_by(models.DailyStats.date.desc()).limit(days).all()

def save_daily_stats(db: Session, video_id: str, stats: Dict):
    """Guardar estadísticas diarias"""
    daily_stats = models.DailyStats(
        video_id=video_id,
        date=stats.get("date"),
        views=stats.get("views", 0),
        likes=stats.get("likes", 0),
        comments=stats.get("comments", 0)
    )
    db.add(daily_stats)
    db.commit()
    db.refresh(daily_stats)
    return daily_stats

# ========== Funciones para MonitoredChannel ==========
def get_all_monitored_channels(db: Session, active_only: bool = True):
    """Obtener todos los canales monitoreados"""
    query = db.query(models.MonitoredChannel)
    if active_only:
        query = query.filter(models.MonitoredChannel.is_active == True)
    return query.all()

def add_monitored_channel(db: Session, channel_url: str, channel_id: str = None, channel_name: str = None, channel_country: str = None):
    """Agregar un canal a la lista de monitoreo - EVITA DUPLICADOS"""
    
    # 🔑 Verificar si ya existe por URL (ignorando mayúsculas/minúsculas y formato)
    existing_by_url = db.query(models.MonitoredChannel).filter(
        models.MonitoredChannel.channel_url.ilike(channel_url)
    ).first()
    
    if existing_by_url:
        print(f"⚠️ El canal ya existe (por URL): {channel_url}")
        return existing_by_url
    
    # Verificar si ya existe por channel_id (si tenemos uno)
    if channel_id:
        existing_by_id = db.query(models.MonitoredChannel).filter(
            models.MonitoredChannel.channel_id == channel_id
        ).first()
        if existing_by_id:
            print(f"⚠️ El canal ya existe (por ID): {channel_id}")
            return existing_by_id
    
    # Si no existe, crear uno nuevo
    new_channel = models.MonitoredChannel(
        channel_url=channel_url,
        channel_id=channel_id,
        channel_name=channel_name,
        channel_country=channel_country,  # ✅ Nuevo campo
        is_active=True
    )
    db.add(new_channel)
    db.commit()
    db.refresh(new_channel)
    print(f"✅ Nuevo canal agregado: {channel_name or channel_id}")
    return new_channel

def update_channel_last_fetched(db: Session, channel_id: str):
    """Actualizar timestamp de última consulta"""
    channel = db.query(models.MonitoredChannel).filter(models.MonitoredChannel.channel_id == channel_id).first()
    if channel:
        channel.last_fetched = datetime.utcnow()
        db.commit()

def update_channel_info(db: Session, channel_id: str, channel_name: str = None, channel_country: str = None):
    """Actualizar información del canal"""
    channel = db.query(models.MonitoredChannel).filter(
        models.MonitoredChannel.channel_id == channel_id
    ).first()
    
    if channel:
        if channel_name:
            channel.channel_name = channel_name
        if channel_country:
            channel.channel_country = channel_country
        db.commit()
        db.refresh(channel)
    return channel