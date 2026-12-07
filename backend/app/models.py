# backend/app/models.py
from datetime import datetime
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from .database import Base


class Video(Base):
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String(20), unique=True, index=True, nullable=False)
    title = Column(String(500))
    description = Column(Text, nullable=True)
    channel_id = Column(String(50), index=True)
    channel_title = Column(String(200))
    published_at = Column(DateTime)
    duration = Column(String(20))
    duration_seconds = Column(Integer, default=0)

    # Estadísticas
    views = Column(BigInteger, default=0)
    likes = Column(BigInteger, default=0)
    dislikes = Column(BigInteger, default=0)
    comments = Column(BigInteger, default=0)
    favorites = Column(BigInteger, default=0)

    # Metadatos adicionales
    category_id = Column(String(10))
    tags = Column(JSON, default=list)
    privacy_status = Column(String(20), default="public")
    embeddable = Column(Boolean, default=True)
    made_for_kids = Column(Boolean, default=False)
    has_captions = Column(Boolean, default=False)
    licensed_content = Column(Boolean, default=False)

    # Live streaming (si aplica)
    live_start_time = Column(DateTime, nullable=True)
    live_end_time = Column(DateTime, nullable=True)
    concurrent_viewers = Column(BigInteger, default=0)

    # Fechas de seguimiento
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DailyStats(Base):
    __tablename__ = "daily_stats"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String(20), ForeignKey("videos.video_id"), index=True)
    date = Column(DateTime, default=datetime.utcnow)
    views = Column(BigInteger, default=0)
    likes = Column(BigInteger, default=0)
    comments = Column(BigInteger, default=0)


class MonitoredChannel(Base):
    __tablename__ = "monitored_channels"

    id = Column(Integer, primary_key=True, index=True)
    channel_url = Column(String(200), unique=True, index=True, nullable=False)
    channel_id = Column(String(50), index=True)
    channel_name = Column(String(200))
    channel_country = Column(String(2), nullable=True)
    subscriber_count = Column(BigInteger, default=0)
    total_views = Column(BigInteger, default=0)
    video_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    last_fetched = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
