from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, Float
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
    block_storage_url = Column(String(500), nullable=True)  # Original video URL in block storage
    file_path = Column(String(500), nullable=True)  # Local temp file path
    audio_path = Column(String(500), nullable=True)  # Local temp audio path
    audio_storage_url = Column(String(500), nullable=True)  # Audio URL in block storage
    transcription_text = Column(Text, nullable=True)
    transcription_timestamps = Column(Text, nullable=True)  # JSON string of word timestamps
    transcription_speaker_labels = Column(Text, nullable=True)  # JSON string of speaker labels
    key_moments = Column(Text, nullable=True)  # JSON string of key moments
    transition_moments = Column(Text, nullable=True)  # JSON string of transition points
    report_markdown = Column(Text, nullable=True)
    report_html = Column(Text, nullable=True)
    report_storage_url = Column(String(500), nullable=True)
    report_density = Column(String(20), nullable=True)  # none | low | medium | high | all
    report_source = Column(String(20), nullable=True)  # moments | transitions | summary | transcript
    report_saved_at = Column(DateTime(timezone=True), nullable=True)
    transcription_storage_url = Column(String(500), nullable=True)  # Transcription URL in block storage
    transcription_provider = Column(String(50), nullable=True)  # "azure" or "ibm"
    status = Column(String(50), default=VideoStatusEnum.PENDING.value)
    error_message = Column(Text, nullable=True)
    processing_started_at = Column(DateTime(timezone=True), nullable=True)
    processing_completed_at = Column(DateTime(timezone=True), nullable=True)
    processing_duration_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
