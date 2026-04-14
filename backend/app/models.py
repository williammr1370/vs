from sqlalchemy import Column, Integer, String, BigInteger, DateTime, Float, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Video(Base):
    __tablename__ = "videos"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String(20), unique=True, index=True)  # ID de YouTube
    title = Column(String(500))
    channel_id = Column(String(50), index=True)
    channel_title = Column(String(200))
    duration = Column(String(20))
    published_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

class DailyStats(Base):
    __tablename__ = "daily_stats"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String(20), ForeignKey("videos.video_id"), index=True)
    date = Column(DateTime, default=datetime.utcnow)
    views = Column(BigInteger, default=0)
    likes = Column(BigInteger, default=0)
    comments = Column(BigInteger, default=0)
