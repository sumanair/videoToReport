from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
import asyncio
import logging

from app.database import get_db
from app.schemas.video import Video, VideoStatusEnum
from app.models import VideoResponse, VideoListResponse, YouTubeRequest
from app.config import get_settings
from app.services.audio import extract_audio
from app.services.youtube import download_youtube_video, validate_youtube_url
from app.services.transcription import transcribe_audio

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()
settings = get_settings()


def process_video_transcription(video_id: int, audio_path: str):
    """Background task to transcribe video audio (sync wrapper)."""
    asyncio.run(_process_video_transcription_async(video_id, audio_path))


async def _process_video_transcription_async(video_id: int, audio_path: str):
    """Async implementation of video transcription."""
    from app.database import SessionLocal
    
    logger.info(f"Starting transcription for video {video_id}")
    
    db = SessionLocal()
    try:
        # Update status to processing
        video = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            logger.error(f"Video {video_id} not found in database")
            return
        
        video.status = VideoStatusEnum.PROCESSING.value
        db.commit()
        logger.info(f"Video {video_id} status updated to PROCESSING")
        
        # Transcribe audio (this will handle chunking automatically for large files)
        logger.info(f"Starting Azure transcription for {audio_path}")
        transcription = await transcribe_audio(audio_path)
        logger.info(f"Transcription completed for video {video_id}, length: {len(transcription)} chars")
        
        # Update video with complete transcription (all chunks combined)
        video.transcription_text = transcription
        video.status = VideoStatusEnum.COMPLETED.value
        db.commit()
        logger.info(f"✅ Video {video_id} status updated to COMPLETED - Full transcript ({len(transcription)} chars) saved to database")
        
    except Exception as e:
        logger.error(f"Transcription error for video {video_id}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        
        video = db.query(Video).filter(Video.id == video_id).first()
        if video:
            video.status = VideoStatusEnum.ERROR.value
            video.error_message = str(e)
            db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=VideoResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload a video file for transcription."""
    # Validate file type
    allowed_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.m4v', '.wmv'}
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed types: {', '.join(allowed_extensions)}"
        )
    
    # Create video record
    video = Video(
        filename=file.filename,
        title=os.path.splitext(file.filename)[0],
        status=VideoStatusEnum.PENDING.value
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    
    # Save video file
    video_dir = os.path.join(settings.upload_dir, "videos")
    os.makedirs(video_dir, exist_ok=True)
    
    video_filename = f"video_{video.id}{file_ext}"
    video_path = os.path.join(video_dir, video_filename)
    
    try:
        # Read file content
        contents = await file.read()
        
        if not contents:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        with open(video_path, "wb") as buffer:
            buffer.write(contents)
        
        # Verify file was written
        if not os.path.exists(video_path):
            raise Exception("Failed to save video file")
        
        video.file_path = video_path
        db.commit()
        
        # Extract audio
        try:
            logger.info(f"Extracting audio from {video_path}")
            audio_path = await extract_audio(video_path, video.id)
            video.audio_path = audio_path
            db.commit()
            logger.info(f"Audio extracted successfully: {audio_path}")
        except Exception as audio_error:
            # If audio extraction fails, still save the video but mark it
            logger.error(f"Audio extraction failed: {str(audio_error)}")
            video.error_message = f"Audio extraction failed: {str(audio_error)}"
            db.commit()
            # Return video without audio - transcription will fail gracefully
            db.refresh(video)
            return video
        
        # Start transcription in background
        logger.info(f"Starting background transcription task for video {video.id}")
        background_tasks.add_task(
            process_video_transcription,
            video.id,
            audio_path
        )
        logger.info(f"Background task added for video {video.id}")
        
        db.refresh(video)
        return video
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Clean up on error
        if video:
            video.status = VideoStatusEnum.ERROR.value
            video.error_message = str(e)
            db.commit()
        # Log the full error for debugging
        import traceback
        error_details = traceback.format_exc()
        print(f"Video upload error: {error_details}")
        raise HTTPException(status_code=500, detail=f"Failed to process video: {str(e)}")


@router.post("/youtube", response_model=VideoResponse)
async def process_youtube(
    request: YouTubeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Process a YouTube video URL for transcription."""
    logger.info(f"Processing YouTube URL: {request.url}")
    
    # Validate URL
    if not validate_youtube_url(request.url):
        logger.warning(f"Invalid YouTube URL: {request.url}")
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")
    
    # Create video record
    video = Video(
        youtube_url=request.url,
        status=VideoStatusEnum.PENDING.value
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    logger.info(f"Created video record id={video.id} for YouTube URL")
    
    try:
        # Download YouTube video
        logger.info(f"Starting YouTube download for video id={video.id}")
        result = await download_youtube_video(request.url, video.id)
        logger.info(f"YouTube download complete: title='{result['title']}'")
        
        video.title = result['title']
        video.audio_path = result['audio_path']
        db.commit()
        
        # Start transcription in background
        logger.info(f"Starting background transcription for video id={video.id}")
        background_tasks.add_task(
            process_video_transcription,
            video.id,
            result['audio_path']
        )
        
        db.refresh(video)
        return video
        
    except Exception as e:
        logger.error(f"YouTube processing error for video id={video.id}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        video.status = VideoStatusEnum.ERROR.value
        video.error_message = str(e)
        db.commit()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=VideoListResponse)
async def list_videos(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all videos."""
    videos = db.query(Video).order_by(Video.created_at.desc()).offset(skip).limit(limit).all()
    total = db.query(Video).count()
    
    return VideoListResponse(videos=videos, total=total)


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(video_id: int, db: Session = Depends(get_db)):
    """Get a specific video by ID."""
    video = db.query(Video).filter(Video.id == video_id).first()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    return video


@router.delete("/{video_id}")
async def delete_video(video_id: int, db: Session = Depends(get_db)):
    """Delete a video and its associated files."""
    video = db.query(Video).filter(Video.id == video_id).first()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    # Delete associated files
    if video.file_path and os.path.exists(video.file_path):
        os.remove(video.file_path)
    
    if video.audio_path and os.path.exists(video.audio_path):
        os.remove(video.audio_path)
    
    # Delete database record
    db.delete(video)
    db.commit()
    
    return {"message": "Video deleted successfully"}

