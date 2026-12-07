# backend/app/instagram_api.py
import httpx
from typing import Dict, List, Optional
from datetime import datetime
import os

class InstagramAPI:
    """Cliente para la Instagram Graph API"""
    
    def __init__(self, access_token: str = None):
        self.base_url = "https://graph.facebook.com/v18.0"
        self.access_token = access_token or os.getenv("INSTAGRAM_ACCESS_TOKEN")
    
    async def get_user_info(self, instagram_user_id: str = "me") -> Dict:
        """Obtener información básica del usuario de Instagram"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/{instagram_user_id}",
                params={
                    "fields": "id,username,account_type,name,media_count,followers_count,follows_count",
                    "access_token": self.access_token
                }
            )
            return response.json()
    
    async def get_user_media(self, instagram_user_id: str = "me", limit: int = 25) -> List[Dict]:
        """Obtener los posts/reels más recientes del usuario"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/{instagram_user_id}/media",
                params={
                    "fields": "id,caption,media_type,media_url,permalink,timestamp,like_count,comments_count,insights_metric",
                    "limit": limit,
                    "access_token": self.access_token
                }
            )
            data = response.json()
            return data.get("data", [])
    
    async def get_media_insights(self, media_id: str) -> Dict:
        """Obtener métricas detalladas de un post/reel específico"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/{media_id}/insights",
                params={
                    "metric": "engagement,impressions,reach,shares,saved",
                    "access_token": self.access_token
                }
            )
            return response.json()
    
    async def get_user_insights(self, instagram_user_id: str = "me") -> Dict:
        """Obtener métricas agregadas del usuario"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/{instagram_user_id}/insights",
                params={
                    "metric": "follower_count,impressions,reach,profile_views",
                    "period": "day",
                    "access_token": self.access_token
                }
            )
            return response.json()
    
    def classify_instagram_content(self, media_data: Dict) -> str:
        """
        Clasifica el contenido de Instagram: 'reel', 'video', 'post', 'story'
        """
        media_type = media_data.get("media_type", "")
        if media_type == "VIDEO":
            return "reel" if "reel" in media_data.get("permalink", "") else "video"
        elif media_type == "CAROUSEL_ALBUM":
            return "post"
        elif media_type == "IMAGE":
            return "post"
        return "post"

instagram_api = InstagramAPI()