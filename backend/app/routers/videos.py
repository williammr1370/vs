# backend/app/routers/videos.py
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from googleapiclient.errors import HttpError
from pydantic import BaseModel
from sqlalchemy.orm import Session
from .. import crud, database, models, youtube_api

router = APIRouter(prefix="/api/videos", tags=["videos"])

COUNTRY_NAMES = {
    "PE": "🇵🇪 Perú",
    "AR": "🇦🇷 Argentina",
    "MX": "🇲🇽 México",
    "ES": "🇪🇸 España",
    "CO": "🇨🇴 Colombia",
    "CL": "🇨🇱 Chile",
    "US": "🇺🇸 Estados Unidos",
    "GB": "🇬🇧 Reino Unido",
    "FR": "🇫🇷 Francia",
    "DE": "🇩🇪 Alemania",
    "IT": "🇮🇹 Italia",
    "BR": "🇧🇷 Brasil",
    "CA": "🇨🇦 Canadá",
    "AU": "🇦🇺 Australia",
    "JP": "🇯🇵 Japón",
    "KR": "🇰🇷 Corea del Sur",
    "IN": "🇮🇳 India",
}


class ChannelURLInput(BaseModel):
    urls: List[str]


class TrendingChannelInput(BaseModel):
    channel_id: str
    channel_name: str


class TrendingChannelsInput(BaseModel):
    channels: List[TrendingChannelInput]


@router.get("/channel/{channel_id}")
async def get_channel_videos(
    channel_id: str,
    db: Session = Depends(database.get_db),
):
    """
    Obtener videos de un canal de YouTube.
    Busca primero en la base de datos local y, si no hay registros, consulta YouTube API.
    """
    try:
        resolved_id = (
            channel_id
            if channel_id.startswith("UC")
            else youtube_api.extract_channel_id_from_url(channel_id)
        )
        videos = crud.get_videos_by_channel(db, resolved_id)

        if not videos:
            youtube_videos = youtube_api.search_channel_videos(
                resolved_id, max_results=20
            )
            if not youtube_videos:
                return []

            video_ids = [v["video_id"] for v in youtube_videos]
            video_details = youtube_api.get_video_details(video_ids)
            for video in video_details:
                crud.create_or_update_video(db, video)

            return video_details

        return videos
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HttpError as exc:
        raise HTTPException(
            status_code=502, detail=f"Error de YouTube API: {exc.reason}"
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/channels/add")
async def add_channels(
    input_data: ChannelURLInput,
    db: Session = Depends(database.get_db),
):
    """Agregar múltiples canales por URL o @handle, incluyendo país de origen."""
    results = []

    for url in input_data.urls:
        clean_url = (url or "").strip()
        if not clean_url:
            results.append({"url": url, "status": "error", "error": "URL vacía"})
            continue

        try:
            existing = (
                db.query(models.MonitoredChannel)
                .filter(
                    models.MonitoredChannel.channel_url.ilike(clean_url),
                    models.MonitoredChannel.is_active == True,
                )
                .first()
            )
            if existing:
                results.append(
                    {
                        "url": clean_url,
                        "status": "already_exists",
                        "channel_id": existing.channel_id,
                        "channel_name": existing.channel_name,
                        "channel_country": existing.channel_country,
                    }
                )
                continue

            channel_id = youtube_api.extract_channel_id_from_url(clean_url)
            channel_info = youtube_api.get_channel_info(channel_id)
            if not channel_info:
                raise ValueError("No se pudo obtener información del canal")

            channel_name = channel_info.get("channel_name", "Desconocido")
            channel_country = channel_info.get("channel_country")

            crud.add_monitored_channel(
                db,
                channel_url=clean_url,
                channel_id=channel_id,
                channel_name=channel_name,
                channel_country=channel_country,
                subscriber_count=channel_info.get("subscriber_count", 0),
                total_views=channel_info.get("view_count", 0),
                video_count=channel_info.get("video_count", 0),
            )

            results.append(
                {
                    "url": clean_url,
                    "status": "success",
                    "channel_id": channel_id,
                    "channel_name": channel_name,
                    "channel_country": channel_country,
                }
            )
        except Exception as exc:
            results.append(
                {"url": clean_url, "status": "error", "error": str(exc)}
            )

    return results


@router.post("/channels/add-trending")
async def add_trending_channels(
    input_data: TrendingChannelsInput,
    db: Session = Depends(database.get_db),
):
    """Monitorear los canales que aparecen en Tendencias sin consultas extra a YouTube."""
    results = []
    pending = {}
    for channel in input_data.channels:
        channel_id = channel.channel_id.strip()
        channel_name = channel.channel_name.strip() or channel_id
        if not channel_id.startswith("UC"):
            results.append({"channel_id": channel_id, "status": "error"})
            continue
        pending.setdefault(channel_id, channel_name)

    if not pending:
        return {"added": 0, "existing": 0, "results": results}

    existing_channels = (
        db.query(models.MonitoredChannel)
        .filter(models.MonitoredChannel.channel_id.in_(list(pending)))
        .all()
    )
    existing_by_id = {channel.channel_id: channel for channel in existing_channels}
    added_count = 0

    for channel_id, channel_name in pending.items():
        existing = existing_by_id.get(channel_id)
        if existing:
            changed = not existing.is_active or existing.channel_name != channel_name
            existing.is_active = True
            existing.channel_name = channel_name
            if changed:
                existing.updated_at = datetime.utcnow()
            results.append({"channel_id": channel_id, "status": "already_exists"})
            continue

        db.add(models.MonitoredChannel(
            channel_url=f"https://youtube.com/channel/{channel_id}",
            channel_id=channel_id,
            channel_name=channel_name,
            is_active=True,
        ))
        added_count += 1
        results.append({"channel_id": channel_id, "status": "success"})

    db.commit()
    return {
        "added": added_count,
        "existing": len(pending) - added_count,
        "results": results,
    }


@router.options("/channels/add")
async def options_add_channels():
    """Manejar solicitudes OPTIONS para CORS."""
    return {"message": "OK"}


@router.get("/channels/monitored")
async def get_monitored_channels(db: Session = Depends(database.get_db)):
    """Obtener lista de canales monitoreados con su país de origen y métricas recientes."""
    channels = crud.get_all_monitored_channels(db)
    result = []

    for channel in channels:
        videos = (
            crud.get_videos_by_channel(db, channel.channel_id, limit=5)
            if channel.channel_id
            else []
        )
        total_views = sum(v.views or 0 for v in videos)
        country_display = None
        if channel.channel_country:
            country_display = COUNTRY_NAMES.get(
                channel.channel_country, f"🏳️ {channel.channel_country}"
            )

        result.append(
            {
                "id": channel.id,
                "url": channel.channel_url,
                "channel_id": channel.channel_id,
                "channel_name": channel.channel_name,
                "channel_country": channel.channel_country,
                "channel_country_display": country_display,
                "subscriber_count": channel.subscriber_count or 0,
                "total_views": channel.total_views or 0,
                "video_count": channel.video_count or 0,
                "is_active": channel.is_active,
                "last_fetched": channel.last_fetched,
                "total_views_last_5_videos": total_views,
                "videos_count": len(videos),
            }
        )

    return result


@router.post("/channels/fetch-all")
async def fetch_all_channels_stats(
    background_tasks: BackgroundTasks,
    db: Session = Depends(database.get_db),
):
    """Actualizar estadísticas de todos los canales monitoreados en segundo plano."""
    channels = crud.get_all_monitored_channels(db)
    channel_targets = [
        {"channel_id": ch.channel_id, "channel_name": ch.channel_name}
        for ch in channels
        if ch.channel_id
    ]

    def update_all():
        bg_db = database.SessionLocal()
        try:
            for target in channel_targets:
                cid = target["channel_id"]
                try:
                    info = youtube_api.get_channel_info(cid)
                    if info:
                        crud.update_channel_info(
                            bg_db,
                            cid,
                            channel_name=info.get("channel_name"),
                            channel_country=info.get("channel_country"),
                            subscriber_count=info.get("subscriber_count"),
                            total_views=info.get("view_count"),
                            video_count=info.get("video_count"),
                        )

                    youtube_videos = youtube_api.search_channel_videos(
                        cid, max_results=25
                    )
                    if not youtube_videos:
                        continue

                    video_ids = [v["video_id"] for v in youtube_videos]
                    video_details = youtube_api.get_video_details(video_ids)
                    for video in video_details:
                        crud.create_or_update_video(bg_db, video)

                    crud.update_channel_last_fetched(bg_db, cid)
                except Exception as exc:
                    print(f"❌ Error actualizando {cid}: {exc}")
        finally:
            bg_db.close()

    background_tasks.add_task(update_all)
    return {
        "message": "Actualización iniciada en segundo plano",
        "channels_count": len(channel_targets),
    }


@router.get("/channel/{channel_id}/videos")
async def get_channel_videos_with_metrics(
    channel_id: str,
    start_date: Optional[str] = None,
    db: Session = Depends(database.get_db),
):
    """Obtener todos los videos de un canal desde `start_date` con sus métricas."""
    try:
        if not channel_id.startswith("UC"):
            channel_id = youtube_api.extract_channel_id_from_url(channel_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error al procesar URL: {exc}")

    try:
        if start_date:
            parsed_start = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            if parsed_start.tzinfo is None:
                parsed_start = parsed_start.replace(tzinfo=timezone.utc)
            published_after = parsed_start.astimezone(timezone.utc).isoformat().replace(
                "+00:00", "Z"
            )
        else:
            published_after = (
                datetime.now(timezone.utc) - timedelta(days=7)
            ).isoformat().replace("+00:00", "Z")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Fecha de inicio inválida: {exc}")

    start_label = published_after

    try:
        channel_info = youtube_api.get_channel_info(channel_id)
        if not channel_info:
            raise HTTPException(status_code=404, detail="Canal no encontrado")

        videos_list = youtube_api.search_channel_videos(channel_id, published_after)
        if not videos_list:
            return {
                "channel": channel_info,
                "videos": [],
                "total_videos": 0,
                "date_range": {"start": start_label, "end": datetime.now(timezone.utc).isoformat()},
            }

        video_ids = [v["video_id"] for v in videos_list]
        all_video_details = youtube_api.get_video_details(video_ids)

        for video in all_video_details:
            crud.create_or_update_video(db, video)

        crud.add_monitored_channel(
            db,
            channel_url=f"https://youtube.com/channel/{channel_id}",
            channel_id=channel_id,
            channel_name=channel_info["channel_name"],
            channel_country=channel_info.get("channel_country"),
            subscriber_count=channel_info.get("subscriber_count", 0),
            total_views=channel_info.get("view_count", 0),
            video_count=channel_info.get("video_count", 0),
        )
        crud.update_channel_last_fetched(db, channel_id)

        total_views = sum(v["views"] for v in all_video_details)
        total_likes = sum(v["likes"] for v in all_video_details)
        total_comments = sum(v["comments"] for v in all_video_details)
        total_watch_time_minutes = (
            sum(v.get("duration_seconds", 0) for v in all_video_details) / 60
        )

        return {
            "channel": channel_info,
            "date_range": {"start": start_label, "end": datetime.now(timezone.utc).isoformat()},
            "summary": {
                "total_videos": len(all_video_details),
                "total_views": total_views,
                "total_likes": total_likes,
                "total_comments": total_comments,
                "total_watch_time_minutes": round(total_watch_time_minutes, 2),
                "avg_views_per_video": round(
                    total_views / len(all_video_details), 2
                )
                if all_video_details
                else 0,
            },
            "videos": [
                {
                    "video_id": v["video_id"],
                    "title": v["title"],
                    "published_at": v["published_at"].isoformat()
                    if isinstance(v["published_at"], datetime)
                    else v["published_at"],
                    "duration_seconds": v["duration_seconds"],
                    "content_type": youtube_api.classify_youtube_video(v),
                    "views": v["views"],
                    "likes": v["likes"],
                    "dislikes": v["dislikes"],
                    "comments": v["comments"],
                    "tags": v.get("tags", [])[:5],
                    "embeddable": v["embeddable"],
                    "made_for_kids": v["made_for_kids"],
                    "has_captions": v["has_captions"],
                }
                for v in all_video_details
            ],
        }
    except HTTPException:
        raise
    except HttpError as exc:
        raise HTTPException(
            status_code=502, detail=f"Error de YouTube API: {exc.reason}"
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/trending")
async def get_trending_videos(
    region_code: str = "PE",
    category_id: Optional[str] = None,
    max_results: int = 50,
):
    """
    Obtiene los videos populares de YouTube por país y categoría.
    Pagina en lotes de 50 e incluye fallback cuando una categoría/región no está
    disponible en `chart=mostPopular`.
    """
    try:
        data = youtube_api.get_trending_videos_from_api(
            region_code=region_code,
            category_id=category_id,
            max_results=max_results,
        )
        videos = data["videos"]
        return {
            "region": region_code.upper(),
            "category_id": category_id,
            "source": data["source"],
            "total_results": len(videos),
            "videos": videos,
        }
    except HttpError as exc:
        raise HTTPException(
            status_code=502, detail=f"Error de YouTube API: {exc.reason}"
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error inesperado: {str(exc)}")


@router.get("/categories")
async def get_video_categories(region_code: str = "PE"):
    """Obtiene las categorías de video asignables disponibles para un país."""
    try:
        categories = youtube_api.get_video_categories_from_api(region_code)
        return {"region": region_code.upper(), "categories": categories}
    except HttpError as exc:
        raise HTTPException(
            status_code=502, detail=f"Error de YouTube API: {exc.reason}"
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/trending/country/{region_code}")
async def get_trending_by_country(region_code: str, max_results: int = 50):
    """Obtiene tendencias específicas por país."""
    return await get_trending_videos(region_code, None, max_results)


@router.get("/channels/by-country/{country_code}")
async def get_channels_by_country(
    country_code: str,
    db: Session = Depends(database.get_db),
):
    """Obtener canales monitoreados filtrados por país."""
    channels = (
        db.query(models.MonitoredChannel)
        .filter(
            models.MonitoredChannel.channel_country == country_code.upper(),
            models.MonitoredChannel.is_active == True,
        )
        .all()
    )

    result = [
        {
            "id": ch.id,
            "channel_name": ch.channel_name,
            "channel_id": ch.channel_id,
            "channel_country": ch.channel_country,
            "url": ch.channel_url,
        }
        for ch in channels
    ]
    return {"country": country_code.upper(), "channels": result}


@router.delete("/channels/{channel_id}")
async def delete_monitored_channel(
    channel_id: int,
    db: Session = Depends(database.get_db),
):
    """Eliminar un canal monitoreado por su ID en base de datos."""
    channel = (
        db.query(models.MonitoredChannel)
        .filter(models.MonitoredChannel.id == channel_id)
        .first()
    )
    if not channel:
        raise HTTPException(status_code=404, detail="Canal no encontrado")

    channel_name = channel.channel_name
    db.delete(channel)
    db.commit()
    return {"message": f"Canal '{channel_name}' eliminado exitosamente"}
