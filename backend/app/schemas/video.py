from sqlalchemy import Column, Integer, String, Text, DateTime, Enum
from sqlalchemy.sql import func
from app.database import Base
import enum


class VideoStatusEnum(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class Video(Base):
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=True)
    title = Column(String(255), nullable=True)
    youtube_url = Column(String(500), nullable=True)
    file_path = Column(String(500), nullable=True)
    audio_path = Column(String(500), nullable=True)
    transcription_text = Column(Text, nullable=True)
    status = Column(String(50), default=VideoStatusEnum.PENDING.value)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())




