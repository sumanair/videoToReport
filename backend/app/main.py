from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import logging
import sys

from app.database import init_db
from app.config import ensure_upload_dir, get_settings
from app.routers import videos, chat, personas

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Video Transcription Chat API",
    description="API for video transcription and chat with Azure OpenAI",
    version="1.0.0"
)

settings = get_settings()

# Serve local uploads for dev (audio/video outputs)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(videos.router, prefix="/api/videos", tags=["videos"])
app.include_router(chat.router, prefix="/api", tags=["chat"])
app.include_router(personas.router, prefix="/api/personas", tags=["personas"])


@app.on_event("startup")
async def startup_event():
    logger.info("Starting Video Transcription Chat API...")
    init_db()
    logger.info("Database initialized")
    ensure_upload_dir()
    logger.info("Upload directories created")
    logger.info("API startup complete")


@app.get("/")
async def root():
    return {
        "message": "Video Transcription Chat API",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/config-check")
async def config_check():
    """Check if required configuration is set (for debugging)."""
    from app.config import get_settings
    settings = get_settings()
    
    return {
        "azure_speech_configured": bool(settings.azure_speech_key and settings.azure_speech_region),
        "azure_speech_region": settings.azure_speech_region if settings.azure_speech_region else "NOT SET",
        "azure_openai_configured": bool(settings.azure_openai_api_key and settings.azure_openai_endpoint),
        "azure_openai_endpoint": settings.azure_openai_endpoint if settings.azure_openai_endpoint else "NOT SET",
        "upload_dir": settings.upload_dir,
        "database_url": "configured" if settings.database_url else "NOT SET"
    }
