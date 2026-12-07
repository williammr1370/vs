# backend/app/youtube_api.py
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
from typing import Dict, List, Optional
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.discovery_cache.base import Cache
from googleapiclient.errors import HttpError


class NullCache(Cache):
    def get(self, url):
        return None

    def set(self, url, content):
        pass


def _get_api_key() -> str:
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        env_path = Path(__file__).resolve().parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
        api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        raise ValueError("YOUTUBE_API_KEY no está configurada en el entorno")
    return api_key


def get_youtube_client():
    """Construye el cliente de YouTube Data API v3 sin caché en disco."""
    return build("youtube", "v3", developerKey=_get_api_key(), cache=NullCache())


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _parse_duration_to_seconds(duration: str) -> int:
    """Convierte duración ISO 8601 (PT1H2M3S) a segundos."""
    if not duration or duration == "PT0S":
        return 0
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    secs = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + secs


def extract_channel_id_from_url(url: str) -> str:
    """
    Convierte una URL, handle (@usuario), o ID de YouTube a Channel ID (UC...).
    Prioriza `channels.list(forHandle=...)` y `forUsername=...` (1 unidad de cuota)
    antes de usar `search.list` (100 unidades).
    """
    raw = (url or "").strip()
    if not raw:
        raise ValueError("URL o identificador de canal vacío")

    # Si ya es un Channel ID
    if re.fullmatch(r"UC[a-zA-Z0-9_-]{10,}", raw):
        return raw

    # Extraer channel ID directo de /channel/UC...
    channel_match = re.search(r"/channel/(UC[a-zA-Z0-9_-]+)", raw)
    if channel_match:
        return channel_match.group(1)

    youtube = get_youtube_client()

    # Extraer handle (@usuario, permite letras, números, _, -, .)
    handle_match = re.search(r"@([a-zA-Z0-9_.-]+)", raw)
    if handle_match:
        handle = handle_match.group(1)
        response = youtube.channels().list(part="id", forHandle=handle).execute()
        if response.get("items"):
            return response["items"][0]["id"]

        # Fallback a búsqueda si forHandle no devolvió coincidencia
        search_resp = (
            youtube.search()
            .list(part="snippet", q=f"@{handle}", type="channel", maxResults=1)
            .execute()
        )
        if search_resp.get("items"):
            return search_resp["items"][0]["snippet"]["channelId"]

    # Extraer /user/<username>
    user_match = re.search(r"/user/([a-zA-Z0-9_.-]+)", raw)
    if user_match:
        username = user_match.group(1)
        response = youtube.channels().list(part="id", forUsername=username).execute()
        if response.get("items"):
            return response["items"][0]["id"]

    # Extraer /c/<custom_name> o último segmento de URL personalizada
    custom_match = re.search(r"/c/([a-zA-Z0-9_.-]+)", raw)
    if custom_match:
        custom_name = custom_match.group(1)
        search_resp = (
            youtube.search()
            .list(part="snippet", q=custom_name, type="channel", maxResults=1)
            .execute()
        )
        if search_resp.get("items"):
            return search_resp["items"][0]["snippet"]["channelId"]

    raise ValueError(f"No se pudo extraer el Channel ID de: {url}")


def get_channel_info(channel_id: str) -> Optional[dict]:
    """Obtener información básica del canal incluyendo país de origen y estadísticas."""
    youtube = get_youtube_client()
    request = youtube.channels().list(part="snippet,statistics", id=channel_id)
    response = request.execute()

    if not response.get("items"):
        return None

    item = response["items"][0]
    snippet = item.get("snippet", {})
    statistics = item.get("statistics", {})

    return {
        "channel_id": item["id"],
        "channel_name": snippet.get("title", ""),
        "channel_description": snippet.get("description", ""),
        "subscriber_count": int(statistics.get("subscriberCount", 0)),
        "view_count": int(statistics.get("viewCount", 0)),
        "video_count": int(statistics.get("videoCount", 0)),
        "channel_country": snippet.get("country"),
        "published_at": snippet.get("publishedAt"),
        "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
    }


def search_channel_videos(
    channel_id: str,
    published_after: Optional[str] = None,
    max_results: Optional[int] = None,
) -> List[Dict]:
    """
    Obtiene videos de un canal usando la playlist de Uploads.
    published_after: fecha ISO 8601 (ej: 2026-03-01T00:00:00Z).
    """
    youtube = get_youtube_client()

    channel_response = (
        youtube.channels().list(part="contentDetails", id=channel_id).execute()
    )
    if not channel_response.get("items"):
        return []

    uploads_playlist_id = channel_response["items"][0]["contentDetails"][
        "relatedPlaylists"
    ]["uploads"]

    published_after_dt = _parse_iso_datetime(published_after)
    videos: List[Dict] = []
    next_page_token = None
    consecutive_older = 0

    while True:
        page_size = 50
        if max_results is not None:
            remaining = max_results - len(videos)
            if remaining <= 0:
                break
            page_size = min(50, remaining)

        playlist_response = (
            youtube.playlistItems()
            .list(
                part="snippet,contentDetails",
                playlistId=uploads_playlist_id,
                maxResults=page_size,
                pageToken=next_page_token,
            )
            .execute()
        )

        stop_early = False
        for item in playlist_response.get("items", []):
            published_str = item["snippet"].get("publishedAt")
            published_dt = _parse_iso_datetime(published_str)

            if published_after_dt and published_dt:
                if published_dt < published_after_dt:
                    consecutive_older += 1
                    # Tolerar pocos elementos fuera de orden (p. ej. estrenos/fijados)
                    if consecutive_older >= 5:
                        stop_early = True
                        break
                    continue
                consecutive_older = 0

            videos.append(
                {
                    "video_id": item["contentDetails"]["videoId"],
                    "title": item["snippet"].get("title", ""),
                    "published_at": published_str,
                    "channel_id": channel_id,
                    "channel_title": item["snippet"].get("channelTitle", ""),
                }
            )

            if max_results is not None and len(videos) >= max_results:
                stop_early = True
                break

        if stop_early:
            break

        next_page_token = playlist_response.get("nextPageToken")
        if not next_page_token:
            break

    return videos


def _normalize_video_item(item: Dict) -> Dict:
    content_details = item.get("contentDetails", {})
    duration_iso = content_details.get("duration", "PT0S")
    snippet = item.get("snippet", {})
    statistics = item.get("statistics", {})
    status = item.get("status", {})
    thumbnails = snippet.get("thumbnails", {})
    thumbnail_url = (
        thumbnails.get("high", {}).get("url")
        or thumbnails.get("medium", {}).get("url")
        or thumbnails.get("default", {}).get("url")
        or ""
    )

    published_dt = _parse_iso_datetime(snippet.get("publishedAt")) or datetime.now(
        timezone.utc
    )

    video_data = {
        "video_id": item["id"],
        "title": snippet.get("title", "Sin título"),
        "description": snippet.get("description", ""),
        "channel_id": snippet.get("channelId", ""),
        "channel_title": snippet.get("channelTitle", ""),
        "published_at": published_dt,
        "category_id": snippet.get("categoryId"),
        "tags": snippet.get("tags", []),
        "thumbnail": thumbnail_url,
        "live_broadcast": snippet.get("liveBroadcastContent", "none"),
        "duration": duration_iso,
        "duration_seconds": _parse_duration_to_seconds(duration_iso),
        "dimension": content_details.get("dimension"),
        "definition": content_details.get("definition"),
        "caption": content_details.get("caption", "false") == "true",
        "has_captions": content_details.get("caption", "false") == "true",
        "licensed_content": content_details.get("licensedContent", False),
        "views": int(statistics.get("viewCount", 0)),
        "likes": int(statistics.get("likeCount", 0)),
        "dislikes": int(statistics.get("dislikeCount", 0)),
        "comments": int(statistics.get("commentCount", 0)),
        "favorites": int(statistics.get("favoriteCount", 0)),
        "privacy_status": status.get("privacyStatus", "public"),
        "embeddable": status.get("embeddable", True),
        "made_for_kids": status.get("madeForKids", False),
        "topic_categories": item.get("topicDetails", {}).get("topicCategories", []),
    }

    live_details = item.get("liveStreamingDetails", {})
    if live_details:
        video_data["live_start_time"] = _parse_iso_datetime(
            live_details.get("actualStartTime") or live_details.get("scheduledStartTime")
        )
        video_data["live_end_time"] = _parse_iso_datetime(
            live_details.get("actualEndTime")
        )
        video_data["concurrent_viewers"] = int(
            live_details.get("concurrentViewers", 0)
        )

    return video_data


def get_video_details(video_ids: List[str]) -> List[Dict]:
    """
    Obtiene todos los detalles disponibles de videos por sus IDs.
    Divide automáticamente en lotes de 50 (límite de YouTube Data API v3).
    """
    unique_ids = list(dict.fromkeys([vid for vid in video_ids if vid]))
    if not unique_ids:
        return []

    youtube = get_youtube_client()
    videos_data: List[Dict] = []

    for i in range(0, len(unique_ids), 50):
        batch = unique_ids[i : i + 50]
        response = (
            youtube.videos()
            .list(
                part="snippet,contentDetails,statistics,status,topicDetails,liveStreamingDetails",
                id=",".join(batch),
            )
            .execute()
        )
        for item in response.get("items", []):
            videos_data.append(_normalize_video_item(item))

    return videos_data


def classify_youtube_video(video_data: dict) -> str:
    """
    Clasifica un video de YouTube ('short', 'live', 'premiere', 'video').
    Compatible con el objeto normalizado de `get_video_details` y con ítems crudos de la API.
    Considera la regla actualizada de Shorts (<= 60s, o <= 180s con etiqueta #short).
    """
    snippet = video_data.get("snippet", {})
    live_broadcast = (
        video_data.get("live_broadcast")
        or snippet.get("liveBroadcastContent")
        or "none"
    )
    duration_seconds = video_data.get("duration_seconds", 0)
    if not duration_seconds and video_data.get("contentDetails"):
        duration_seconds = _parse_duration_to_seconds(
            video_data["contentDetails"].get("duration", "PT0S")
        )

    if live_broadcast == "live":
        return "live"
    if live_broadcast == "upcoming":
        if video_data.get("liveStreamingDetails") or video_data.get("live_start_time"):
            return "premiere"
        return "live"

    title = (video_data.get("title") or snippet.get("title") or "").lower()
    description = (
        video_data.get("description") or snippet.get("description") or ""
    ).lower()
    tags = [
        str(t).lower()
        for t in (video_data.get("tags") or snippet.get("tags") or [])
    ]
    has_short_marker = (
        "#short" in title
        or "#short" in description
        or any("short" in t for t in tags)
    )

    if 0 < duration_seconds <= 60:
        return "short"
    if 60 < duration_seconds <= 180 and has_short_marker:
        return "short"

    return "video"


def get_video_categories_from_api(region_code: str = "PE") -> List[Dict]:
    """Obtiene únicamente las categorías asignables disponibles en la región."""
    youtube = get_youtube_client()
    response = (
        youtube.videoCategories()
        .list(part="snippet", regionCode=region_code.upper())
        .execute()
    )
    categories = [
        {"id": item["id"], "name": item["snippet"]["title"]}
        for item in response.get("items", [])
        if item.get("snippet", {}).get("assignable", False)
    ]
    categories.sort(key=lambda x: x["name"])
    return categories


def _format_trending_item(video: Dict) -> Dict:
    published_at = video.get("published_at")
    published_str = (
        published_at.isoformat()
        if isinstance(published_at, datetime)
        else published_at
    )
    return {
        "video_id": video["video_id"],
        "title": video["title"],
        "channel_title": video["channel_title"],
        "channel_id": video["channel_id"],
        "published_at": published_str,
        "thumbnail": video.get("thumbnail", ""),
        "duration": video.get("duration", "PT0S"),
        "duration_seconds": video.get("duration_seconds", 0),
        "views": video.get("views", 0),
        "likes": video.get("likes", 0),
        "comments": video.get("comments", 0),
        "live_broadcast": video.get("live_broadcast", "none"),
        "content_type": classify_youtube_video(video),
    }


def get_trending_videos_from_api(
    region_code: str = "PE",
    category_id: Optional[str] = None,
    max_results: int = 50,
) -> Dict:
    """
    Obtiene videos populares de YouTube paginando en lotes de hasta 50 resultados.
    Si `chart=mostPopular` falla (p. ej. 404 por restricciones de categoría/región),
    hace fallback automático a `search.list(order='viewCount')` + `videos.list`.
    """
    youtube = get_youtube_client()
    target_count = max(1, min(max_results, 100))
    region = region_code.upper()
    videos: List[Dict] = []
    source = "mostPopular"

    try:
        next_page_token = None
        while len(videos) < target_count:
            batch_size = min(50, target_count - len(videos))
            params = {
                "part": "snippet,contentDetails,statistics,status,liveStreamingDetails",
                "chart": "mostPopular",
                "regionCode": region,
                "maxResults": batch_size,
            }
            if category_id:
                params["videoCategoryId"] = str(category_id)
            if next_page_token:
                params["pageToken"] = next_page_token

            response = youtube.videos().list(**params).execute()
            for item in response.get("items", []):
                normalized = _normalize_video_item(item)
                videos.append(_format_trending_item(normalized))

            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break

        if videos or not category_id:
            return {"source": source, "videos": videos}
    except HttpError as exc:
        # 404/400 suele ocurrir cuando YouTube no tiene chart mostPopular para esa categoría/región
        if exc.resp.status not in (400, 404):
            raise

    # Fallback usando search.list ordenado por vistas de los últimos 14 días
    source = "search_fallback"
    published_after = (
        datetime.now(timezone.utc) - timedelta(days=14)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    search_params = {
        "part": "snippet",
        "type": "video",
        "regionCode": region,
        "order": "viewCount",
        "publishedAfter": published_after,
        "maxResults": min(50, target_count),
    }
    if category_id:
        search_params["videoCategoryId"] = str(category_id)

    search_response = youtube.search().list(**search_params).execute()
    video_ids = [
        item["id"]["videoId"]
        for item in search_response.get("items", [])
        if item.get("id", {}).get("videoId")
    ]
    details = get_video_details(video_ids)
    details.sort(key=lambda v: v.get("views", 0), reverse=True)
    videos = [_format_trending_item(v) for v in details[:target_count]]
    return {"source": source, "videos": videos}
