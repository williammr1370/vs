# backend/app/youtube_api.py
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.discovery_cache.base import Cache
import os
from datetime import datetime
from typing import List, Dict
import re

API_KEY = os.getenv("YOUTUBE_API_KEY")

class NullCache(Cache):
    def get(self, url):
        return None
    def set(self, url, content):
        pass

def get_youtube_client():
    # Usar caché nulo para evitar advertencias
    return build("youtube", "v3", developerKey=API_KEY, cache=NullCache())

def extract_channel_id_from_url(url: str) -> str:
    """Convierte URL de YouTube a Channel ID (UC...)"""
    # Si ya es un ID
    if url.startswith('UC') and len(url) > 10:
        return url
    
    # Extraer handle (@usuario)
    match = re.search(r'@([a-zA-Z0-9_-]+)', url)
    if match:
        handle = match.group(1)
        youtube = get_youtube_client()
        request = youtube.search().list(
            part="snippet",
            q=handle,
            type="channel",
            maxResults=1
        )
        response = request.execute()
        if response.get('items'):
            return response['items'][0]['snippet']['channelId']
    
    # Extraer channel ID directo
    channel_match = re.search(r'/channel/(UC[a-zA-Z0-9_-]+)', url)
    if channel_match:
        return channel_match.group(1)
    
    raise ValueError(f"No se pudo extraer el Channel ID de: {url}")

def get_channel_info(channel_id: str) -> dict:
    """
    Obtener información básica del canal incluyendo el país de origen.
    El país es el que el creador seleccionó en la configuración de su canal.
    """
    youtube = get_youtube_client()
    request = youtube.channels().list(
        part="snippet,statistics",
        id=channel_id
    )
    response = request.execute()
    
    if response.get('items'):
        item = response['items'][0]
        snippet = item.get('snippet', {})
        statistics = item.get('statistics', {})
        
        return {
            "channel_id": item['id'],
            "channel_name": snippet.get('title', ''),
            "channel_description": snippet.get('description', ''),
            "subscriber_count": int(statistics.get('subscriberCount', 0)),
            "view_count": int(statistics.get('viewCount', 0)),
            "video_count": int(statistics.get('videoCount', 0)),
            "channel_country": snippet.get('country'),  # ✅ Código ISO 3166-1 (ej: 'PE', 'US')
            "published_at": snippet.get('publishedAt'),
            "thumbnail": snippet.get('thumbnails', {}).get('high', {}).get('url', '')
        }
    return None

def search_channel_videos(channel_id: str, published_after: str = None) -> List[Dict]:
    """
    Obtiene videos de un canal usando la playlist de Uploads.
    published_after: fecha ISO 8601 (ej: 2026-03-01T00:00:00Z)
    """
    youtube = get_youtube_client()
    
    # 1. Obtener playlist ID de Uploads
    channel_request = youtube.channels().list(
        part="contentDetails",
        id=channel_id
    )
    channel_response = channel_request.execute()
    
    if not channel_response.get('items'):
        print(f"⚠️ Canal no encontrado: {channel_id}")
        return []
    
    uploads_playlist_id = channel_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    
    # 2. Obtener videos de la playlist
    videos = []
    next_page_token = None
    
    while True:
        playlist_request = youtube.playlistItems().list(
            part="snippet,contentDetails",
            playlistId=uploads_playlist_id,
            maxResults=50,
            pageToken=next_page_token
        )
        playlist_response = playlist_request.execute()
        
        for item in playlist_response["items"]:
            published_at = item["snippet"]["publishedAt"]
            
            # Filtrar por fecha si se especificó
            if published_after:
                if published_at < published_after:
                    # Como los videos vienen ordenados por fecha descendente,
                    # al encontrar uno anterior a la fecha, podemos terminar
                    return videos
            
            videos.append({
                "video_id": item["contentDetails"]["videoId"],
                "title": item["snippet"]["title"],
                "published_at": published_at,
                "channel_id": channel_id,
                "channel_title": item["snippet"]["channelTitle"]
            })
        
        next_page_token = playlist_response.get("nextPageToken")
        if not next_page_token:
            break
    
    return videos

def get_video_details(video_ids: List[str]) -> List[Dict]:
    """
    Obtiene TODOS los detalles disponibles de videos por sus IDs.
    Maneja casos donde faltan campos como 'duration'.
    """
    if not video_ids:
        return []
    
    youtube = get_youtube_client()
    
    # Solicitar todas las partes disponibles
    request = youtube.videos().list(
        part="snippet,contentDetails,statistics,status,topicDetails,liveStreamingDetails",
        id=",".join(video_ids)
    )
    response = request.execute()
    
    videos_data = []
    for item in response.get("items", []):
        # 🔑 Manejar duración - puede no existir en videos en vivo o sin duración definida
        content_details = item.get("contentDetails", {})
        duration_iso = content_details.get("duration", "PT0S")  # Default a 0 segundos si no existe
        
        # Extraer snippet (puede faltar en algunos casos)
        snippet = item.get("snippet", {})
        statistics = item.get("statistics", {})
        status = item.get("status", {})
        
        video_data = {
            # Identificación
            "video_id": item["id"],
            
            # Metadatos básicos (snippet)
            "title": snippet.get("title", "Sin título"),
            "description": snippet.get("description", ""),
            "channel_id": snippet.get("channelId", ""),
            "channel_title": snippet.get("channelTitle", ""),
            "published_at": datetime.fromisoformat(
                snippet.get("publishedAt", datetime.now().isoformat()).replace("Z", "+00:00")
            ) if snippet.get("publishedAt") else datetime.now(),
            "category_id": snippet.get("categoryId"),
            "tags": snippet.get("tags", []),
            
            # Contenido (contentDetails) - con valores por defecto
            "duration": duration_iso,
            "duration_seconds": _parse_duration_to_seconds(duration_iso),
            "dimension": content_details.get("dimension"),
            "definition": content_details.get("definition"),
            "caption": content_details.get("caption", "false") == "true",
            "licensed_content": content_details.get("licensedContent", False),
            
            # Estadísticas (statistics) - con valores por defecto
            "views": int(statistics.get("viewCount", 0)),
            "likes": int(statistics.get("likeCount", 0)),
            "dislikes": int(statistics.get("dislikeCount", 0)),
            "comments": int(statistics.get("commentCount", 0)),
            "favorites": int(statistics.get("favoriteCount", 0)),
            
            # Estado (status)
            "privacy_status": status.get("privacyStatus", "public"),
            "embeddable": status.get("embeddable", True),
            "made_for_kids": status.get("madeForKids", False),
            
            # Tópicos
            "topic_categories": item.get("topicDetails", {}).get("topicCategories", []),
        }
        
        # Datos de Live Stream (si aplica)
        live_details = item.get("liveStreamingDetails", {})
        if live_details:
            video_data["live_start_time"] = live_details.get("actualStartTime")
            video_data["live_end_time"] = live_details.get("actualEndTime")
            video_data["concurrent_viewers"] = int(live_details.get("concurrentViewers", 0))
        
        videos_data.append(video_data)
    
    return videos_data

def _parse_duration_to_seconds(duration: str) -> int:
    """Convierte duración ISO 8601 (PT1H2M3S) a segundos"""
    import re
    if not duration or duration == "PT0S":
        return 0
    seconds = 0
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
    if match:
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        secs = int(match.group(3) or 0)
        seconds = hours * 3600 + minutes * 60 + secs
    return seconds
