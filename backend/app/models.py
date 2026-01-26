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


class VideoResponse(BaseModel):
    id: int
    filename: Optional[str] = None
    title: Optional[str] = None
    youtube_url: Optional[str] = None
    file_path: Optional[str] = None
    transcription_text: Optional[str] = None
    status: VideoStatus
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VideoListResponse(BaseModel):
    videos: List[VideoResponse]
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


class SummarizeResponse(BaseModel):
    summary: str
    video_ids: List[int]




