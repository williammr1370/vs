# backend/app/routers/instagram.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from .. import crud, database, instagram_api, models, tasks

router = APIRouter(prefix="/api/instagram", tags=["instagram"])


class InstagramAccountInput(BaseModel):
    access_token: str
    instagram_user_id: str = "me"


@router.post("/connect")
async def connect_instagram_account(
    input_data: InstagramAccountInput,
    db: Session = Depends(database.get_db),
):
    """Conectar una cuenta de Instagram mediante access token."""
    try:
        client = instagram_api.InstagramAPI(access_token=input_data.access_token)
        user_info = await client.get_user_info(input_data.instagram_user_id)

        username = user_info.get("username")
        user_id = user_info.get("id")
        if not username or not user_id:
            raise ValueError("Respuesta inválida de Instagram Graph API")

        crud.add_monitored_channel(
            db,
            channel_url=f"https://instagram.com/{username}",
            channel_id=user_id,
            channel_name=username,
        )

        tasks.fetch_instagram_account_task.delay(user_id, input_data.access_token)

        return {
            "status": "success",
            "account": {
                "id": user_id,
                "username": username,
                "account_type": user_info.get("account_type"),
                "followers": user_info.get("followers_count", 0),
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/account/{account_id}")
async def get_instagram_account(
    account_id: str,
    db: Session = Depends(database.get_db),
):
    """Obtener información de una cuenta de Instagram monitoreada."""
    channel = (
        db.query(models.MonitoredChannel)
        .filter(
            models.MonitoredChannel.channel_id == account_id,
            models.MonitoredChannel.channel_url.ilike("%instagram.com%"),
        )
        .first()
    )

    if not channel:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    videos = crud.get_videos_by_channel(db, account_id)

    return {
        "account": {
            "id": channel.channel_id,
            "name": channel.channel_name,
            "url": channel.channel_url,
            "last_fetched": channel.last_fetched,
        },
        "content": videos,
        "total_posts": len(videos),
    }
