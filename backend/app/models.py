from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from datetime import datetime
from enum import Enum


class VideoStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


# Video Models
class VideoBase(BaseModel):
    title: Optional[str] = None


class VideoCreate(VideoBase):
    pass


class YouTubeRequest(BaseModel):
    url: str
    transcription_provider: Optional[str] = None  # "azure" or "ibm"


class BlockStorageRequest(BaseModel):
    url: str
    title: Optional[str] = None
    transcription_provider: Optional[str] = None  # "azure" or "ibm"


class KeyMomentsRequest(BaseModel):
    count: Optional[int] = 5


class TransitionMomentsRequest(BaseModel):
    density: Optional[str] = "medium"  # low | medium | high
    count: Optional[int] = None


class ReportSaveRequest(BaseModel):
    report_markdown: str
    report_html: str
    density: str
    source: str


class VideoResponse(BaseModel):
    id: int
    filename: Optional[str] = None
    title: Optional[str] = None
    youtube_url: Optional[str] = None
    block_storage_url: Optional[str] = None
    file_path: Optional[str] = None
    audio_path: Optional[str] = None
    audio_storage_url: Optional[str] = None
    transcription_text: Optional[str] = None
    transcription_timestamps: Optional[str] = None
    transcription_speaker_labels: Optional[str] = None
    key_moments: Optional[str] = None
    transition_moments: Optional[str] = None
    report_storage_url: Optional[str] = None
    report_density: Optional[str] = None
    report_source: Optional[str] = None
    report_saved_at: Optional[datetime] = None
    transcription_storage_url: Optional[str] = None
    transcription_provider: Optional[str] = None
    status: VideoStatus
    error_message: Optional[str] = None
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    processing_duration_seconds: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VideoListItem(BaseModel):
    id: int
    filename: Optional[str] = None
    title: Optional[str] = None
    youtube_url: Optional[str] = None
    block_storage_url: Optional[str] = None
    file_path: Optional[str] = None
    audio_path: Optional[str] = None
    audio_storage_url: Optional[str] = None
    transcription_storage_url: Optional[str] = None
    transcription_provider: Optional[str] = None
    report_storage_url: Optional[str] = None
    report_density: Optional[str] = None
    report_source: Optional[str] = None
    report_saved_at: Optional[datetime] = None
    status: VideoStatus
    error_message: Optional[str] = None
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    processing_duration_seconds: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    has_transcript: bool = False
    has_timestamps: bool = False
    has_speakers: bool = False

    class Config:
        from_attributes = True


class VideoListResponse(BaseModel):
    videos: List[VideoListItem]
    total: int


# Persona Models
class PersonaBase(BaseModel):
    name: str
    prompt_text: str


class PersonaCreate(PersonaBase):
    pass


class PersonaUpdate(BaseModel):
    name: Optional[str] = None
    prompt_text: Optional[str] = None


class PersonaResponse(BaseModel):
    id: int
    name: str
    prompt_text: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PersonaListResponse(BaseModel):
    personas: List[PersonaResponse]
    total: int


# Chat Models
class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    video_ids: List[int]
    message: str
    persona_id: Optional[int] = None
    conversation_history: Optional[List[ChatMessage]] = []


class ChatResponse(BaseModel):
    response: str
    video_ids: List[int]
    persona_id: Optional[int] = None


# Summarize Models
class SummarizeRequest(BaseModel):
    video_ids: List[int]
    detail: Optional[str] = None  # low | medium | high


class SummarizeResponse(BaseModel):
    summary: str
    video_ids: List[int]
