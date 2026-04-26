from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from .. import crud, database, youtube_api, models
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/videos", tags=["videos"])

@router.get("/channel/{channel_id}")
async def get_channel_videos(
    channel_id: str, 
    db: Session = Depends(database.get_db)
):
    """
    Obtener videos de un canal de YouTube.
    Primero busca en la base de datos local,
    si no hay datos, consulta la API de YouTube.
    """
    try:
        # Buscar en base de datos local
        videos = crud.get_videos_by_channel(db, channel_id)
        
        # Si no hay datos locales, consultar YouTube API
        if not videos:
            print(f"📡 Consultando YouTube API para canal: {channel_id}")
            
            # Obtener lista de videos del canal
            youtube_videos = youtube_api.search_channel_videos(channel_id)
            
            if not youtube_videos:
                return []
            
            # Obtener detalles (vistas, likes, etc.)
            video_ids = [v["video_id"] for v in youtube_videos[:10]]
            video_details = youtube_api.get_video_details(video_ids)
            
            # Guardar en base de datos
            for video in video_details:
                crud.create_or_update_video(db, video)
            
            return video_details
        
        return videos
        
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
class ChannelURLInput(BaseModel):
    urls: List[str]

# backend/app/routers/videos.py - en el endpoint /channels/add

# backend/app/routers/videos.py

@router.post("/channels/add")
async def add_channels(
    input_data: ChannelURLInput,
    db: Session = Depends(database.get_db)
):
    """Agregar múltiples canales por URL - incluye país de origen"""
    results = []
    
    for url in input_data.urls:
        if not url or not url.strip():
            results.append({"url": url, "status": "error", "error": "URL vacía"})
            continue
            
        try:
            print(f"📝 Procesando: {url}")
            
            # Verificar si ya existe
            existing = db.query(models.MonitoredChannel).filter(
                models.MonitoredChannel.channel_url.ilike(url.strip())
            ).first()
            
            if existing:
                results.append({
                    "url": url,
                    "status": "already_exists",
                    "channel_id": existing.channel_id,
                    "channel_name": existing.channel_name,
                    "channel_country": existing.channel_country
                })
                continue
            
            # Extraer channel ID
            channel_id = youtube_api.extract_channel_id_from_url(url.strip())
            
            # Obtener información completa del canal (incluye país)
            channel_info = youtube_api.get_channel_info(channel_id)
            
            if not channel_info:
                raise ValueError("No se pudo obtener información del canal")
            
            channel_name = channel_info.get('channel_name', 'Desconocido')
            channel_country = channel_info.get('channel_country')  # ✅ País de origen
            
            print(f"  ✅ Canal: {channel_name}")
            print(f"  📍 País: {channel_country if channel_country else 'No especificado'}")
            
            # Guardar en base de datos
            channel = crud.add_monitored_channel(
                db, 
                channel_url=url.strip(),
                channel_id=channel_id,
                channel_name=channel_name,
                channel_country=channel_country
            )
            
            results.append({
                "url": url,
                "status": "success",
                "channel_id": channel_id,
                "channel_name": channel_name,
                "channel_country": channel_country
            })
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            results.append({
                "url": url,
                "status": "error",
                "error": str(e)
            })
    
    return results

@router.get("/channels/monitored")
async def get_monitored_channels(db: Session = Depends(database.get_db)):
    """Obtener lista de canales monitoreados con su país de origen"""
    channels = crud.get_all_monitored_channels(db)
    
    # Mapeo de códigos de país a nombres y banderas
    country_names = {
        'PE': '🇵🇪 Perú', 'AR': '🇦🇷 Argentina', 'MX': '🇲🇽 México',
        'ES': '🇪🇸 España', 'CO': '🇨🇴 Colombia', 'CL': '🇨🇱 Chile',
        'US': '🇺🇸 Estados Unidos', 'GB': '🇬🇧 Reino Unido', 'FR': '🇫🇷 Francia',
        'DE': '🇩🇪 Alemania', 'IT': '🇮🇹 Italia', 'BR': '🇧🇷 Brasil',
        'CA': '🇨🇦 Canadá', 'AU': '🇦🇺 Australia', 'JP': '🇯🇵 Japón',
        'KR': '🇰🇷 Corea del Sur', 'IN': '🇮🇳 India'
    }
    
    result = []
    for channel in channels:
        # Obtener videos recientes para estadísticas
        videos = crud.get_videos_by_channel(db, channel.channel_id, limit=5)
        total_views = sum(v.views for v in videos) if videos else 0
        
        # ✅ Formatear país para mostrar
        country_display = None
        if channel.channel_country:
            country_display = country_names.get(channel.channel_country, f"🏳️ {channel.channel_country}")
        
        result.append({
            "id": channel.id,
            "url": channel.channel_url,
            "channel_id": channel.channel_id,
            "channel_name": channel.channel_name,
            "channel_country": channel.channel_country,  # ✅ Código ISO
            "channel_country_display": country_display,  # ✅ Texto con bandera
            "is_active": channel.is_active,
            "last_fetched": channel.last_fetched,
            "total_views_last_5_videos": total_views,
            "videos_count": len(videos) if videos else 0
        })
    
    return result

@router.post("/channels/fetch-all")
async def fetch_all_channels_stats(
    background_tasks: BackgroundTasks,
    db: Session = Depends(database.get_db)
):
    """Actualizar estadísticas de TODOS los canales monitoreados"""
    channels = crud.get_all_monitored_channels(db)
    
    def update_all():
        # ✅ Usar database.SessionLocal (importado desde database)
        bg_db = database.SessionLocal()
        try:
            for channel in channels:
                try:
                    print(f"🔄 Actualizando canal: {channel.channel_name or channel.channel_id}")
                    
                    # Obtener videos del canal
                    youtube_videos = youtube_api.search_channel_videos(channel.channel_id)
                    
                    if not youtube_videos:
                        print(f"  ⚠️ No se encontraron videos para {channel.channel_id}")
                        continue
                    
                    video_ids = [v["video_id"] for v in youtube_videos[:10]]
                    video_details = youtube_api.get_video_details(video_ids)
                    
                    # Guardar en base de datos
                    for video in video_details:
                        crud.create_or_update_video(bg_db, video)
                    
                    crud.update_channel_last_fetched(bg_db, channel.channel_id)
                    print(f"  ✅ Actualizados {len(video_details)} videos")
                    
                except Exception as e:
                    print(f"  ❌ Error actualizando {channel.channel_id}: {e}")
        finally:
            bg_db.close()
    
    background_tasks.add_task(update_all)
    
    return {"message": "Actualización iniciada en segundo plano", "channels_count": len(channels)}

@router.options("/channels/add")
async def options_add_channels():
    """Manejar solicitudes OPTIONS para CORS"""
    return {"message": "OK"}

# backend/app/routers/videos.py - Agregar este endpoint

@router.get("/channel/{channel_id}/videos")
async def get_channel_videos_with_metrics(
    channel_id: str,
    start_date: str = "2026-03-01",
    db: Session = Depends(database.get_db)
):
    """
    Obtener TODOS los videos de un canal desde una fecha específica
    con TODAS las métricas disponibles.
    
    Args:
        channel_id: ID del canal o URL
        start_date: Fecha de inicio en formato YYYY-MM-DD
    """
    # Convertir entrada a channel_id si es URL
    if not channel_id.startswith('UC'):
        try:
            channel_id = youtube_api.extract_channel_id_from_url(channel_id)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error al procesar URL: {e}")
    
    # Formatear fecha para la API de YouTube
    published_after = f"{start_date}T00:00:00Z"
    
    # 1. Obtener información del canal
    channel_info = youtube_api.get_channel_info(channel_id)
    if not channel_info:
        raise HTTPException(status_code=404, detail="Canal no encontrado")
    
    # 2. Obtener lista de videos desde la fecha especificada
    print(f"📹 Obteniendo videos de {channel_info['channel_name']} desde {start_date}")
    videos_list = youtube_api.search_channel_videos(channel_id, published_after)
    
    if not videos_list:
        return {
            "channel": channel_info,
            "videos": [],
            "total_videos": 0,
            "date_range": {"start": start_date, "end": datetime.now().isoformat()}
        }
    
    # 3. Obtener detalles completos de los videos (en lotes de 50)
    video_ids = [v["video_id"] for v in videos_list]
    all_video_details = []
    
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        details = youtube_api.get_video_details(batch)
        all_video_details.extend(details)
        print(f"  Procesado lote {i//50 + 1}/{(len(video_ids)-1)//50 + 1}")
    
    # 4. Guardar en base de datos
    for video in all_video_details:
        crud.create_or_update_video(db, video)
    
    # 5. Actualizar información del canal
    crud.add_monitored_channel(
        db,
        channel_url=f"https://youtube.com/channel/{channel_id}",
        channel_id=channel_id,
        channel_name=channel_info['channel_name']
    )
    
    # 6. Calcular estadísticas agregadas
    total_views = sum(v["views"] for v in all_video_details)
    total_likes = sum(v["likes"] for v in all_video_details)
    total_comments = sum(v["comments"] for v in all_video_details)
    total_watch_time_minutes = sum(v.get("duration_seconds", 0) for v in all_video_details) / 60
    
    return {
        "channel": channel_info,
        "date_range": {"start": start_date, "end": datetime.now().isoformat()},
        "summary": {
            "total_videos": len(all_video_details),
            "total_views": total_views,
            "total_likes": total_likes,
            "total_comments": total_comments,
            "total_watch_time_minutes": round(total_watch_time_minutes, 2),
            "avg_views_per_video": round(total_views / len(all_video_details), 2) if all_video_details else 0
        },
        "videos": [
            {
                "video_id": v["video_id"],
                "title": v["title"],
                "published_at": v["published_at"].isoformat(),
                "duration_seconds": v["duration_seconds"],
                "views": v["views"],
                "likes": v["likes"],
                "dislikes": v["dislikes"],
                "comments": v["comments"],
                "tags": v.get("tags", [])[:5],  # Mostrar solo primeros 5 tags
                "embeddable": v["embeddable"],
                "made_for_kids": v["made_for_kids"],
                "has_captions": v["caption"]
            }
            for v in all_video_details
        ]
    }

# backend/app/routers/videos.py - Agregar al final del archivo

@router.get("/trending")
async def get_trending_videos(
    region_code: str = "PE",
    category_id: str = None,
    max_results: int = 50
):
    """
    Obtiene los videos en tendencia de YouTube por país y categoría
    Usa el chart 'mostPopular' de la YouTube Data API
    """
    from googleapiclient.errors import HttpError
    
    youtube = youtube_api.get_youtube_client()
    
    try:
        # Construir parámetros de la solicitud
        params = {
            "part": "snippet,contentDetails,statistics",
            "chart": "mostPopular",
            "regionCode": region_code,
            "maxResults": min(max_results, 100)  # Máximo 100 por solicitud
        }
        
        # Agregar categoría si se especificó
        if category_id:
            params["videoCategoryId"] = category_id
        
        request = youtube.videos().list(**params)
        response = request.execute()
        
        videos = []
        for item in response.get("items", []):
            snippet = item.get("snippet", {})
            content_details = item.get("contentDetails", {})
            statistics = item.get("statistics", {})
            
            # Obtener miniaturas
            thumbnails = snippet.get("thumbnails", {})
            thumbnail_url = thumbnails.get("high", {}).get("url", "")
            if not thumbnail_url:
                thumbnail_url = thumbnails.get("medium", {}).get("url", "")
            
            videos.append({
                "video_id": item["id"],
                "title": snippet.get("title", ""),
                "channel_title": snippet.get("channelTitle", ""),
                "channel_id": snippet.get("channelId", ""),
                "published_at": snippet.get("publishedAt"),
                "thumbnail": thumbnail_url,
                "duration": content_details.get("duration", "PT0S"),
                "duration_seconds": youtube_api._parse_duration_to_seconds(content_details.get("duration", "PT0S")),
                "views": int(statistics.get("viewCount", 0)),
                "likes": int(statistics.get("likeCount", 0)),
                "comments": int(statistics.get("commentCount", 0)),
                "live_broadcast": snippet.get("liveBroadcastContent", "none"),
            })
        
        return {
            "region": region_code,
            "category_id": category_id,
            "total_results": len(videos),
            "videos": videos
        }
        
    except HttpError as e:
        print(f"❌ Error de YouTube API: {e}")
        raise HTTPException(status_code=500, detail=f"Error de YouTube API: {e.reason}")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        raise HTTPException(status_code=500, detail=f"Error inesperado: {str(e)}")


@router.get("/categories")
async def get_video_categories(region_code: str = "PE"):
    """
    Obtiene las categorías de video disponibles para un país
    """
    from googleapiclient.errors import HttpError
    
    youtube = youtube_api.get_youtube_client()
    
    try:
        request = youtube.videoCategories().list(
            part="snippet",
            regionCode=region_code
        )
        response = request.execute()
        
        categories = []
        for item in response.get("items", []):
            categories.append({
                "id": item["id"],
                "name": item["snippet"]["title"]
            })
        
        # Ordenar por nombre
        categories.sort(key=lambda x: x["name"])
        
        return {
            "region": region_code,
            "categories": categories
        }
        
    except HttpError as e:
        print(f"❌ Error obteniendo categorías: {e}")
        raise HTTPException(status_code=500, detail=f"Error de YouTube API: {e.reason}")


@router.get("/trending/country/{region_code}")
async def get_trending_by_country(
    region_code: str,
    max_results: int = 50
):
    """
    Obtiene tendencias específicas por país
    """
    return await get_trending_videos(region_code, None, max_results)

@router.get("/channels/by-country/{country_code}")
async def get_channels_by_country(
    country_code: str,
    db: Session = Depends(database.get_db)
):
    """
    Obtener canales monitoreados filtrados por país
    Ejemplo: /channels/by-country/PE para canales peruanos
    """
    channels = db.query(models.MonitoredChannel).filter(
        models.MonitoredChannel.channel_country == country_code.upper(),
        models.MonitoredChannel.is_active == True
    ).all()
    
    result = []
    for channel in channels:
        result.append({
            "id": channel.id,
            "channel_name": channel.channel_name,
            "channel_id": channel.channel_id,
            "channel_country": channel.channel_country,
            "url": channel.channel_url
        })
    
    return {"country": country_code.upper(), "channels": result}

@router.delete("/channels/{channel_id}")
async def delete_monitored_channel(
    channel_id: int,
    db: Session = Depends(database.get_db)
):
    """
    Eliminar un canal monitoreado por su ID
    """
    channel = db.query(models.MonitoredChannel).filter(
        models.MonitoredChannel.id == channel_id
    ).first()
    
    if not channel:
        raise HTTPException(status_code=404, detail="Canal no encontrado")
    
    # Eliminar el canal
    db.delete(channel)
    db.commit()
    
    return {"message": f"Canal '{channel.channel_name}' eliminado exitosamente"}