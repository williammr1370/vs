from googleapiclient.discovery import build
import os
from datetime import datetime
from typing import Dict, List

API_KEY = os.getenv("YOUTUBE_API_KEY")

def get_youtube_client():
    """Construye el cliente de YouTube API"""
    return build("youtube", "v3", developerKey=API_KEY)

def get_video_details(video_ids: List[str]) -> List[Dict]:
    """
    Obtiene detalles de videos por sus IDs.
    La API cuesta 1-5 unidades por llamada y tiene 10,000 unidades/día[citation:9]
    """
    youtube = get_youtube_client()
    
    # videos.list puede aceptar hasta 50 IDs por llamada[citation:9]
    request = youtube.videos().list(
        part="snippet,contentDetails,statistics",
        id=",".join(video_ids)
    )
    response = request.execute()
    
    videos_data = []
    for item in response.get("items", []):
        videos_data.append({
            "video_id": item["id"],
            "title": item["snippet"]["title"],
            "channel_id": item["snippet"]["channelId"],
            "channel_title": item["snippet"]["channelTitle"],
            "published_at": datetime.fromisoformat(
                item["snippet"]["publishedAt"].replace("Z", "+00:00")
            ),
            "duration": item["contentDetails"]["duration"],
            "views": int(item["statistics"].get("viewCount", 0)),
            "likes": int(item["statistics"].get("likeCount", 0)),
            "comments": int(item["statistics"].get("commentCount", 0))
        })
    
    return videos_data

def search_channel_videos(channel_id: str, max_results: int = 50) -> List[Dict]:
    """
    Obtiene los videos más recientes de un canal.
    IMPORTANTE: Usar search cuesta 100 unidades, usar playlistItems cuesta solo 1[citation:6]
    """
    youtube = get_youtube_client()
    
    # Método eficiente: obtener playlist ID del canal
    channel_request = youtube.channels().list(
        part="contentDetails",
        id=channel_id
    )
    channel_response = channel_request.execute()
    
    if not channel_response["items"]:
        return []
    
    uploads_playlist_id = channel_response["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    
    # Obtener videos de la playlist (MUCHO más económico que search)
    videos = []
    next_page_token = None
    
    while len(videos) < max_results:
        playlist_request = youtube.playlistItems().list(
            part="snippet,contentDetails",
            playlistId=uploads_playlist_id,
            maxResults=min(50, max_results - len(videos)),
            pageToken=next_page_token
        )
        playlist_response = playlist_request.execute()
        
        for item in playlist_response["items"]:
            videos.append({
                "video_id": item["contentDetails"]["videoId"],
                "title": item["snippet"]["title"],
                "published_at": datetime.fromisoformat(
                    item["snippet"]["publishedAt"].replace("Z", "+00:00")
                )
            })
        
        next_page_token = playlist_response.get("nextPageToken")
        if not next_page_token:
            break
    
    return videos
