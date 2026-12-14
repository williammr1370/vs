"""Public YouTube video evidence, not a radio-detection or song-level total."""
from collections import deque
from html import unescape
import re
from threading import Lock
from time import monotonic

from fastapi import APIRouter, HTTPException, Query
from googleapiclient.errors import HttpError

from ..youtube_api import get_youtube_client

router = APIRouter(prefix="/api/videos", tags=["videos"])
_ID = re.compile(r"[A-Za-z0-9_-]{11}")
_CACHE_SECONDS = 900
_WINDOW_SECONDS = 86400
# Per-process backstop, not a shared provider quota across replicas.
_DAILY_SEARCH_LIMIT = 40
_cache = {}
_attempts = deque()
_pending = set()
_lock = Lock()


def _count(stats, key):
    value = stats.get(key)
    return int(value) if value is not None else None


def _fetch(artist, song):
    youtube = get_youtube_client()
    matches = youtube.search().list(
        part="snippet", q=f"{artist} {song}", type="video",
        order="relevance", maxResults=15,
    ).execute()
    candidates = (item.get("id", {}).get("videoId", "") for item in matches.get("items", []))
    ids = list(dict.fromkeys(vid for vid in candidates if _ID.fullmatch(vid)))
    if not ids:
        return []
    details = youtube.videos().list(part="snippet,statistics", id=",".join(ids)).execute()
    by_id = {item["id"]: item for item in details.get("items", [])}
    results = []
    for vid in ids:
        if vid not in by_id:
            continue
        item = by_id[vid]
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        results.append({
            "video_id": vid,
            "title": unescape(snippet.get("title", "Sin título")),
            "channel": unescape(snippet.get("channelTitle", "")),
            "published_at": snippet.get("publishedAt"),
            "views": _count(stats, "viewCount"),
            "likes": _count(stats, "likeCount"),
            "comments": _count(stats, "commentCount"),
        })
    return results


@router.get("/search")
def search_videos(
    artist: str = Query(min_length=1, max_length=120),
    song: str = Query(min_length=1, max_length=120),
):
    artist, song = " ".join(artist.split()), " ".join(song.split())
    if not artist or not song:
        raise HTTPException(422, "Completa el artista y el título de la canción.")

    key = (artist.casefold(), song.casefold())
    with _lock:
        now = monotonic()
        for expired in [k for k, (expires, _) in _cache.items() if expires <= now]:
            del _cache[expired]
        if key in _cache:
            return {"videos": _cache[key][1]}
        if key in _pending:
            raise HTTPException(429, "Esta búsqueda ya está en curso. Intenta de nuevo en un momento.")
        while _attempts and _attempts[0] <= now - _WINDOW_SECONDS:
            _attempts.popleft()
        if len(_attempts) >= _DAILY_SEARCH_LIMIT:
            raise HTTPException(429, "Se alcanzó el límite de búsquedas nuevas. Intenta más tarde.")
        _attempts.append(now)
        _pending.add(key)

    try:
        videos = _fetch(artist, song)
        with _lock:
            _cache[key] = (monotonic() + _CACHE_SECONDS, videos)
        return {"videos": videos}
    except HttpError as exc:
        raise HTTPException(502, "YouTube no pudo completar la consulta. Intenta más tarde.") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(503, "La búsqueda en YouTube no está disponible en este momento.") from exc
    finally:
        with _lock:
            _pending.discard(key)
