from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from .. import crud, schemas, database, youtube_api

router = APIRouter(prefix="/api/videos", tags=["videos"])

@router.get("/channel/{channel_id}")
async def get_channel_videos(
    channel_id: str, 
    db: Session = Depends(database.get_db)
):
    """Obtiene videos de un canal (con caché en DB)"""
    # Primero buscar en DB local
    videos = crud.get_videos_by_channel(db, channel_id)
    
    if not videos or len(videos) == 0:
        # Si no hay datos, consultar YouTube API
        youtube_videos = youtube_api.search_channel_videos(channel_id)
        
        # Guardar en DB para futuras consultas
        for video in youtube_videos:
            crud.create_or_update_video(db, video)
        
        return youtube_videos
    
    return videos

@router.get("/stats/{video_id}")
async def get_video_stats(
    video_id: str,
    db: Session = Depends(database.get_db)
):
    """Obtiene estadísticas diarias de un video"""
    stats = crud.get_daily_stats(db, video_id)
    return stats

@router.post("/fetch-and-store/{channel_id}")
async def fetch_and_store(
    channel_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(database.get_db)
):
    """Tarea en segundo plano para actualizar datos diariamente"""
    background_tasks.add_task(update_channel_data, channel_id, db)
    return {"message": "Actualización programada"}
