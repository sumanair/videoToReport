from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, Response
from sqlalchemy.orm import Session
import os
import asyncio
import logging
import json
from datetime import datetime, timezone
import httpx

from app.database import get_db
from app.schemas.video import Video, VideoStatusEnum
from app.models import VideoResponse, VideoListResponse, VideoListItem, YouTubeRequest, BlockStorageRequest, KeyMomentsRequest, TransitionMomentsRequest, ReportSaveRequest
from app.config import get_settings
from app.services.audio import extract_audio
from app.services.youtube import download_youtube_video, validate_youtube_url
from app.services.block_storage import maybe_add_azure_sas
from app.services.transcription_router import transcribe_audio_with_provider, transcribe_audio_with_provider_metadata, validate_transcription_provider
from app.auth import require_auth

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(require_auth)])
settings = get_settings()


def _apply_storage_access(video: Video) -> None:
    if settings.storage_provider != "azure":
        return
    if video.block_storage_url:
        video.block_storage_url = maybe_add_azure_sas(video.block_storage_url)
    if video.audio_storage_url:
        video.audio_storage_url = maybe_add_azure_sas(video.audio_storage_url)
    if video.transcription_storage_url:
        video.transcription_storage_url = maybe_add_azure_sas(video.transcription_storage_url)
    if video.report_storage_url:
        video.report_storage_url = maybe_add_azure_sas(video.report_storage_url)


def _video_to_list_item(video: Video) -> VideoListItem:
    return VideoListItem(
        id=video.id,
        filename=video.filename,
        title=video.title,
        youtube_url=video.youtube_url,
        block_storage_url=video.block_storage_url,
        file_path=video.file_path,
        audio_path=video.audio_path,
        audio_storage_url=video.audio_storage_url,
        transcription_storage_url=video.transcription_storage_url,
        transcription_provider=video.transcription_provider,
        report_storage_url=video.report_storage_url,
        report_density=video.report_density,
        report_source=video.report_source,
        report_saved_at=video.report_saved_at,
        status=video.status,
        error_message=video.error_message,
        processing_started_at=video.processing_started_at,
        processing_completed_at=video.processing_completed_at,
        processing_duration_seconds=video.processing_duration_seconds,
        created_at=video.created_at,
        updated_at=video.updated_at,
        has_transcript=bool(video.transcription_text or video.transcription_storage_url),
        has_timestamps=bool(video.transcription_timestamps),
        has_speakers=bool(video.transcription_speaker_labels),
    )


def process_video_transcription(video_id: int, audio_path: str, transcription_provider: str):
    """Background task to transcribe video audio (sync wrapper)."""
    asyncio.run(_process_video_transcription_async(video_id, audio_path, transcription_provider))


async def _process_video_transcription_async(video_id: int, audio_path: str, transcription_provider: str):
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
        if not video.processing_started_at:
            video.processing_started_at = datetime.utcnow()
        db.commit()
        logger.info(f"Video {video_id} status updated to PROCESSING")
        
        # Transcribe audio (with metadata)
        logger.info(f"Starting transcription for {audio_path} using {transcription_provider}")
        transcription, timestamps, speaker_labels = await transcribe_audio_with_provider_metadata(audio_path, transcription_provider)
        logger.info(f"Transcription completed for video {video_id}, length: {len(transcription)} chars")
        
        # Update video with complete transcription (all chunks combined)
        video.transcription_text = transcription
        video.transcription_timestamps = json.dumps(timestamps) if timestamps else None
        video.transcription_speaker_labels = json.dumps(speaker_labels) if speaker_labels else None
        video.status = VideoStatusEnum.COMPLETED.value
        video.processing_completed_at = datetime.utcnow()
        if video.processing_started_at:
            video.processing_duration_seconds = (video.processing_completed_at - video.processing_started_at).total_seconds()
        db.commit()
        logger.info(f"✅ Video {video_id} status updated to COMPLETED - Full transcript ({len(transcription)} chars) saved to database")
        
    except Exception as e:
        logger.error(f"Transcription error for video {video_id}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        
        video = db.query(Video).filter(Video.id == video_id).first()
        if video:
            video.status = VideoStatusEnum.ERROR.value
            if video.processing_started_at and not video.processing_completed_at:
                video.processing_completed_at = datetime.utcnow()
                video.processing_duration_seconds = (video.processing_completed_at - video.processing_started_at).total_seconds()
            video.error_message = str(e)
            db.commit()
    finally:
        db.close()


def process_uploaded_video(video_id: int, video_path: str, transcription_provider: str = "ibm"):
    """Background task to upload video, extract audio, transcribe, and upload outputs (sync wrapper)."""
    asyncio.run(_process_uploaded_video_async(video_id, video_path, transcription_provider))


async def _process_uploaded_video_async(video_id: int, video_path: str, transcription_provider: str):
    """Async implementation for processing an uploaded video end-to-end."""
    from app.database import SessionLocal
    from app.services.block_storage import upload_to_block_storage, delete_local_file

    logger.info(f"Starting async processing for uploaded video {video_id}")

    db = SessionLocal()
    try:
        video = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            logger.error(f"Video {video_id} not found in database")
            return

        logger.info(f"[UPLOAD] Video {video_id} set to PROCESSING")
        video.status = VideoStatusEnum.PROCESSING.value
        if not video.processing_started_at:
            video.processing_started_at = datetime.utcnow()
        db.commit()

        # Upload original video to IBM COS (optional)
        provider = settings.storage_provider
        if settings.blob_uploads_enabled:
            try:
                file_ext = os.path.splitext(video_path)[1].lower()
                video_filename = f"video_{video_id}{file_ext}"
                logger.info(f"[UPLOAD] Uploading original video to block storage: {video_filename}")
                video_cos_url = await upload_to_block_storage(video_path, f"videos/{video_filename}", provider=provider)
                video.block_storage_url = video_cos_url
                db.commit()
                logger.info(f"[UPLOAD] Video uploaded to block storage: {video_cos_url}")
            except Exception as upload_error:
                logger.error(f"[UPLOAD] Failed to upload video to block storage: {str(upload_error)}")
        else:
            logger.info("[UPLOAD] Storage uploads disabled; skipping original video upload")

        # Extract audio
        try:
            logger.info(f"[UPLOAD] Extracting audio from {video_path}")
            audio_path = await extract_audio(video_path, video_id)
            video.audio_path = audio_path
            db.commit()
            logger.info(f"[UPLOAD] Audio extracted successfully: {audio_path}")
        except Exception as audio_error:
            logger.error(f"[UPLOAD] Audio extraction failed: {str(audio_error)}")
            video.error_message = f"Audio extraction failed: {str(audio_error)}"
            video.status = VideoStatusEnum.ERROR.value
            db.commit()
            return

        # Upload audio to IBM COS (optional)
        if settings.blob_uploads_enabled:
            try:
                audio_filename = os.path.basename(audio_path)
                logger.info(f"[UPLOAD] Uploading audio to block storage: {audio_filename}")
                audio_cos_url = await upload_to_block_storage(audio_path, f"audio/{audio_filename}", provider=provider)
                video.audio_storage_url = audio_cos_url
                db.commit()
                logger.info(f"[UPLOAD] Audio uploaded to block storage: {audio_cos_url}")
            except Exception as audio_upload_error:
                logger.error(f"[UPLOAD] Failed to upload audio to block storage: {str(audio_upload_error)}")
        else:
            logger.info("[UPLOAD] Storage uploads disabled; skipping audio upload")

        # Transcribe and upload transcription
        try:
            logger.info(f"[UPLOAD] Starting transcription for {audio_path} using {transcription_provider}")
            transcription, timestamps, speaker_labels = await transcribe_audio_with_provider_metadata(audio_path, transcription_provider)
            video.transcription_timestamps = json.dumps(timestamps) if timestamps else None
            video.transcription_speaker_labels = json.dumps(speaker_labels) if speaker_labels else None

            logger.info(f"[UPLOAD] Transcription completed for video {video_id}, length: {len(transcription)} chars")

            video.transcription_text = transcription
            db.commit()

            if settings.blob_uploads_enabled:
                try:
                    transcription_filename = f"transcriptions/video_{video_id}_transcription.txt"
                    logger.info(f"[UPLOAD] Uploading transcription to block storage: {transcription_filename}")

                    import tempfile
                    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                        f.write(transcription)
                        temp_transcription_path = f.name

                    transcription_url = await upload_to_block_storage(
                        temp_transcription_path,
                        transcription_filename,
                        provider=provider
                    )
                    video.transcription_storage_url = transcription_url
                    db.commit()
                    logger.info(f"[UPLOAD] Transcription uploaded to block storage: {transcription_url}")
                    await delete_local_file(temp_transcription_path)
                except Exception as upload_error:
                    logger.error(f"[UPLOAD] Failed to upload transcription to block storage: {str(upload_error)}")
            else:
                logger.info("[UPLOAD] Storage uploads disabled; skipping transcription upload")
        except Exception as transcription_error:
            logger.error(f"[UPLOAD] Transcription failed: {str(transcription_error)}")
            video.error_message = f"Transcription failed: {str(transcription_error)}"
            video.status = VideoStatusEnum.ERROR.value
            db.commit()
            return

        # Cleanup local files after successful uploads
        if settings.blob_uploads_enabled and settings.local_cleanup_enabled:
            if video.audio_storage_url:
                await delete_local_file(audio_path)
                video.audio_path = None
            if video.block_storage_url:
                await delete_local_file(video_path)
                video.file_path = None
            db.commit()

        video.status = VideoStatusEnum.COMPLETED.value
        video.processing_completed_at = datetime.utcnow()
        if video.processing_started_at:
            video.processing_duration_seconds = (video.processing_completed_at - video.processing_started_at).total_seconds()
        db.commit()
        logger.info(f"[UPLOAD] ✅ Video {video_id} completed")

    except Exception as e:
        logger.error(f"Processing error for video {video_id}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())

        video = db.query(Video).filter(Video.id == video_id).first()
        if video:
            video.status = VideoStatusEnum.ERROR.value
            if video.processing_started_at and not video.processing_completed_at:
                video.processing_completed_at = datetime.utcnow()
                video.processing_duration_seconds = (video.processing_completed_at - video.processing_started_at).total_seconds()
            video.error_message = str(e)
            db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=VideoResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    transcription_provider: str = None,
    db: Session = Depends(get_db)
):
    """Upload a video file for transcription. Uploads to IBM COS."""
    if not transcription_provider:
        transcription_provider = settings.transcription_provider_default
    
    # Validate transcription provider
    if not validate_transcription_provider(transcription_provider):
        raise HTTPException(status_code=400, detail=f"Invalid transcription provider: {transcription_provider}")
    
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
        status=VideoStatusEnum.PENDING.value,
        transcription_provider=transcription_provider
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    
    # Save video file temporarily
    video_dir = os.path.join(settings.upload_dir, "videos")
    os.makedirs(video_dir, exist_ok=True)
    
    video_filename = f"video_{video.id}{file_ext}"
    video_path = os.path.join(video_dir, video_filename)
    
    try:
        # Read and save file content
        contents = await file.read()
        
        if not contents:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        with open(video_path, "wb") as buffer:
            buffer.write(contents)
        
        # Verify file was written
        if not os.path.exists(video_path):
            raise Exception("Failed to save video file")
        
        logger.info(f"Video saved temporarily: {video_path}")
        
        video.file_path = video_path
        db.commit()

        # Start background processing (upload, audio extraction, transcription, COS uploads)
        logger.info(f"Starting background processing task for video {video.id}")
        background_tasks.add_task(
            process_uploaded_video,
            video.id,
            video_path,
            transcription_provider
        )
        logger.info(f"Background task added for video {video.id}")
        
        db.refresh(video)
        return video
        
    except HTTPException:
        raise
    except Exception as e:
        if video:
            video.status = VideoStatusEnum.ERROR.value
            video.error_message = str(e)
            db.commit()
        import traceback
        error_details = traceback.format_exc()
        logger.error(f"Video upload error: {error_details}")
        raise HTTPException(status_code=500, detail=f"Failed to process video: {str(e)}")


@router.post("/youtube", response_model=VideoResponse)
async def process_youtube(
    request: YouTubeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Process a YouTube video URL for transcription."""
    logger.info(f"Processing YouTube URL: {request.url}")
    request.transcription_provider = request.transcription_provider or settings.transcription_provider_default
    
    # Validate URL
    if not validate_youtube_url(request.url):
        logger.warning(f"Invalid YouTube URL: {request.url}")
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")
    
    # Create video record
    video = Video(
        youtube_url=request.url,
        status=VideoStatusEnum.PENDING.value,
        transcription_provider=request.transcription_provider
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
            result['audio_path'],
            request.transcription_provider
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

@router.post("/block-storage", response_model=VideoResponse)
async def process_block_storage(
    request: BlockStorageRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Process a video from block storage URL.
    Downloads video, extracts audio, transcribes, then uploads results back to block storage.
    """
    from app.models import BlockStorageRequest
    from app.services.block_storage import (
        download_from_block_storage,
        validate_block_storage_url,
        upload_to_block_storage,
        delete_local_file
    )
    
    logger.info(f"Processing block storage URL: {request.url}")
    request.transcription_provider = request.transcription_provider or settings.transcription_provider_default
    
    # Validate URL
    if not validate_block_storage_url(request.url):
        logger.warning(f"Invalid block storage URL: {request.url}")
        raise HTTPException(status_code=400, detail="Invalid block storage URL")
    
    # Create video record
    video = Video(
        block_storage_url=request.url,
        title=request.title,
        status=VideoStatusEnum.PENDING.value,
        transcription_provider=request.transcription_provider
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    logger.info(f"Created video record id={video.id} for block storage URL")
    
    try:
        # Download video from block storage
        logger.info(f"Starting block storage download for video id={video.id}")
        result = await download_from_block_storage(request.url, video.id)
        logger.info(f"Block storage download complete: title='{result['title']}'")
        
        video.title = video.title or result['title']
        video.filename = result['filename']
        video.file_path = result['file_path']
        db.commit()
        
        # Extract audio
        try:
            logger.info(f"Extracting audio from {result['file_path']}")
            audio_path = await extract_audio(result['file_path'], video.id)
            video.audio_path = audio_path
            db.commit()
            logger.info(f"Audio extracted successfully: {audio_path}")
        except Exception as audio_error:
            logger.error(f"Audio extraction failed: {str(audio_error)}")
            video.error_message = f"Audio extraction failed: {str(audio_error)}"
            video.status = VideoStatusEnum.ERROR.value
            db.commit()
            # Clean up downloaded video
            await delete_local_file(result['file_path'])
            db.refresh(video)
            return video
        
        # Start transcription and upload in background
        logger.info(f"Starting background processing for video id={video.id}")
        background_tasks.add_task(
            process_block_storage_video,
            video.id,
            audio_path,
            result['file_path']
        )
        
        db.refresh(video)
        return video
        
    except Exception as e:
        logger.error(f"Block storage processing error for video id={video.id}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        video.status = VideoStatusEnum.ERROR.value
        video.error_message = str(e)
        db.commit()
        raise HTTPException(status_code=500, detail=str(e))


def process_block_storage_video(video_id: int, audio_path: str, video_path: str):
    """Background task to transcribe and upload to block storage (sync wrapper)."""
    asyncio.run(_process_block_storage_video_async(video_id, audio_path, video_path))


async def _process_block_storage_video_async(video_id: int, audio_path: str, video_path: str):
    """
    Async implementation of block storage video processing.
    Transcribes audio, uploads audio and transcription to block storage, then deletes local files.
    """
    from app.database import SessionLocal
    from app.services.block_storage import upload_to_block_storage, delete_local_file
    from app.config import get_settings
    
    settings = get_settings()
    storage_provider = settings.storage_provider
    
    logger.info(f"Starting block storage processing for video {video_id}")
    
    db = SessionLocal()
    try:
        # Update status to processing
        video = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            logger.error(f"Video {video_id} not found in database")
            return
        
        video.status = VideoStatusEnum.PROCESSING.value
        if not video.processing_started_at:
            video.processing_started_at = datetime.utcnow()
        db.commit()
        logger.info(f"Video {video_id} status updated to PROCESSING")
        
        # Transcribe audio (with metadata)
        logger.info(f"Starting transcription for {audio_path}")
        transcription, timestamps, speaker_labels = await transcribe_audio_with_provider_metadata(
            audio_path,
            video.transcription_provider or "azure"
        )
        logger.info(f"Transcription completed for video {video_id}, length: {len(transcription)} chars")
        
        # Save transcription to database
        video.transcription_text = transcription
        video.transcription_timestamps = json.dumps(timestamps) if timestamps else None
        video.transcription_speaker_labels = json.dumps(speaker_labels) if speaker_labels else None
        db.commit()
        
        # Upload audio to block storage
        try:
            audio_key = f"audio/audio_{video_id}.wav"
            logger.info(f"Uploading audio to {storage_provider} block storage")
            audio_url = await upload_to_block_storage(
                audio_path,
                audio_key,
                provider=storage_provider,
                content_type="audio/wav"
            )
            video.audio_storage_url = audio_url
            db.commit()
            logger.info(f"Audio uploaded to block storage: {audio_url}")
        except Exception as upload_error:
            logger.error(f"Failed to upload audio to block storage: {str(upload_error)}")
            # Continue even if upload fails - we have transcription in DB
        
        # Upload transcription to block storage
        try:
            # Save transcription to temp file
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                f.write(transcription)
                transcription_temp_path = f.name
            
            transcription_key = f"transcriptions/transcription_{video_id}.txt"
            logger.info(f"Uploading transcription to {storage_provider} block storage")
            transcription_url = await upload_to_block_storage(
                transcription_temp_path,
                transcription_key,
                provider=storage_provider,
                content_type="text/plain"
            )
            video.transcription_storage_url = transcription_url
            db.commit()
            logger.info(f"Transcription uploaded to block storage: {transcription_url}")
            
            # Delete temp transcription file
            await delete_local_file(transcription_temp_path)
        except Exception as upload_error:
            logger.error(f"Failed to upload transcription to block storage: {str(upload_error)}")
            # Continue even if upload fails - we have transcription in DB
        
        # Delete local files
        logger.info(f"Cleaning up local files for video {video_id}")
        await delete_local_file(video_path)
        await delete_local_file(audio_path)
        
        # Clear local file paths since files are deleted
        video.file_path = None
        video.audio_path = None
        video.status = VideoStatusEnum.COMPLETED.value
        video.processing_completed_at = datetime.utcnow()
        if video.processing_started_at:
            video.processing_duration_seconds = (video.processing_completed_at - video.processing_started_at).total_seconds()
        db.commit()
        
        logger.info(f"✅ Video {video_id} processing complete - transcription saved, files uploaded to block storage and local files deleted")
        
    except Exception as e:
        logger.error(f"Block storage processing error for video {video_id}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        
        video = db.query(Video).filter(Video.id == video_id).first()
        if video:
            video.status = VideoStatusEnum.ERROR.value
            if video.processing_started_at and not video.processing_completed_at:
                video.processing_completed_at = datetime.utcnow()
                video.processing_duration_seconds = (video.processing_completed_at - video.processing_started_at).total_seconds()
            video.error_message = str(e)
            db.commit()
            
        # Try to clean up local files even on error
        try:
            await delete_local_file(video_path)
            await delete_local_file(audio_path)
        except:
            pass
    finally:
        db.close()



@router.get("", response_model=VideoListResponse)
async def list_videos(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all videos."""
    videos = db.query(Video).order_by(Video.created_at.desc()).offset(skip).limit(limit).all()
    total = db.query(Video).count()
    for video in videos:
        _apply_storage_access(video)
    items = [_video_to_list_item(video) for video in videos]
    return VideoListResponse(videos=items, total=total)


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(video_id: int, db: Session = Depends(get_db)):
    """Get a specific video by ID."""
    video = db.query(Video).filter(Video.id == video_id).first()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    _apply_storage_access(video)
    return video


@router.get("/{video_id}/transcript")
async def get_video_transcript(video_id: int, db: Session = Depends(get_db)):
    """Get transcription text for a specific video."""
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.transcription_text:
        raise HTTPException(status_code=404, detail="Transcript not available")

    return {"transcription_text": video.transcription_text}


@router.get("/{video_id}/transcript/storage")
async def get_video_transcript_from_storage(video_id: int, db: Session = Depends(get_db)):
    """Fetch transcription text from block storage for a specific video."""
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.transcription_storage_url:
        raise HTTPException(status_code=404, detail="Transcription not available in storage")

    url = video.transcription_storage_url
    if settings.storage_provider == "azure":
        url = maybe_add_azure_sas(url)

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(url)
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail="Failed to fetch transcription from storage")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch transcription from storage: {str(exc)}")

    return {"transcription_text": response.text, "source": "storage"}


@router.post("/{video_id}/moments")
async def generate_key_moments(
    video_id: int,
    request: KeyMomentsRequest,
    db: Session = Depends(get_db)
):
    """Generate key moments with timestamps from an existing transcript."""
    from app.services.moments import build_timecoded_transcript, parse_json_safe
    from app.services.openai_service import extract_key_moments_from_timecoded_transcript

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.transcription_text:
        raise HTTPException(status_code=400, detail="Transcript not available")

    if not video.transcription_timestamps:
        raise HTTPException(status_code=400, detail="Timestamps not available for this video")

    timestamps = parse_json_safe(video.transcription_timestamps) or []
    speaker_labels = parse_json_safe(video.transcription_speaker_labels or "[]") or []

    timecoded = build_timecoded_transcript(timestamps, speaker_labels)
    if not timecoded:
        raise HTTPException(status_code=400, detail="Could not build timecoded transcript")

    count = request.count or 5
    try:
        moments = await extract_key_moments_from_timecoded_transcript(timecoded, count=count)
    except Exception as e:
        error_text = str(e).lower()
        if "timeout" in error_text:
            raise HTTPException(status_code=504, detail="LLM timeout while generating key moments")
        raise

    video.key_moments = json.dumps(moments)
    db.commit()

    return {"video_id": video.id, "moments": moments}


@router.post("/{video_id}/transitions")
async def generate_transition_moments(
    video_id: int,
    request: TransitionMomentsRequest,
    db: Session = Depends(get_db)
):
    """Generate transitional points with timestamps from an existing transcript."""
    from app.services.moments import build_timecoded_transcript, parse_json_safe
    from app.services.openai_service import extract_transition_points_from_timecoded_transcript

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.transcription_text:
        raise HTTPException(status_code=400, detail="Transcript not available")

    if not video.transcription_timestamps:
        raise HTTPException(status_code=400, detail="Timestamps not available for this video")

    timestamps = parse_json_safe(video.transcription_timestamps) or []
    speaker_labels = parse_json_safe(video.transcription_speaker_labels or "[]") or []

    timecoded = build_timecoded_transcript(timestamps, speaker_labels)
    if not timecoded:
        raise HTTPException(status_code=400, detail="Could not build timecoded transcript")

    density = request.density or "medium"
    count = request.count
    transitions = await extract_transition_points_from_timecoded_transcript(timecoded, density=density, count=count)

    video.transition_moments = json.dumps(transitions)
    db.commit()

    return {"video_id": video.id, "transitions": transitions}


@router.post("/{video_id}/moments/screenshots")
async def generate_moment_screenshots(
    video_id: int,
    db: Session = Depends(get_db)
):
    """Generate local screenshots for existing key moments."""
    from app.services.moments import parse_json_safe
    from app.services.screenshots import generate_screenshots_for_moments
    from app.services.block_storage import download_from_block_storage, delete_local_file

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.key_moments:
        raise HTTPException(status_code=400, detail="Key moments not available")

    local_video_path = None
    cleanup_local = False
    if video.file_path and os.path.exists(video.file_path):
        local_video_path = video.file_path
    elif video.block_storage_url:
        result = await download_from_block_storage(video.block_storage_url, video.id)
        local_video_path = result["file_path"]
        cleanup_local = True
    else:
        raise HTTPException(status_code=400, detail="Local video file not available for screenshots")

    moments = parse_json_safe(video.key_moments) or []
    updated = await generate_screenshots_for_moments(local_video_path, moments, video.id)

    video.key_moments = json.dumps(updated)
    db.commit()
    if cleanup_local and settings.blob_uploads_enabled and settings.local_cleanup_enabled:
        await delete_local_file(local_video_path)

    return {"video_id": video.id, "moments": updated}


@router.post("/{video_id}/transitions/screenshots")
async def generate_transition_screenshots(
    video_id: int,
    db: Session = Depends(get_db)
):
    """Generate local screenshots for transition moments."""
    from app.services.moments import parse_json_safe
    from app.services.screenshots import generate_screenshots_for_moments
    from app.services.block_storage import download_from_block_storage, delete_local_file

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.transition_moments:
        raise HTTPException(status_code=400, detail="Transition moments not available")

    local_video_path = None
    cleanup_local = False
    if video.file_path and os.path.exists(video.file_path):
        local_video_path = video.file_path
    elif video.block_storage_url:
        result = await download_from_block_storage(video.block_storage_url, video.id)
        local_video_path = result["file_path"]
        cleanup_local = True
    else:
        raise HTTPException(status_code=400, detail="Local video file not available for screenshots")

    transitions = parse_json_safe(video.transition_moments) or []
    updated = await generate_screenshots_for_moments(local_video_path, transitions, video.id)

    video.transition_moments = json.dumps(updated)
    db.commit()
    if cleanup_local and settings.blob_uploads_enabled and settings.local_cleanup_enabled:
        await delete_local_file(local_video_path)

    return {"video_id": video.id, "transitions": updated}


@router.get("/{video_id}/report")
async def get_video_report(
    video_id: int,
    source: str = "moments",
    db: Session = Depends(get_db)
):
    """Generate a report with key moments or transitions and screenshots."""
    from app.services.moments import parse_json_safe
    from app.services.report import build_markdown_report, build_html_report

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if source == "transitions":
        moments = parse_json_safe(video.transition_moments or "[]") or []
    else:
        moments = parse_json_safe(video.key_moments or "[]") or []
    title = video.title or video.filename or f"Video {video.id}"
    report = build_markdown_report(title, moments)
    report_html = build_html_report(title, moments)

    return {"video_id": video.id, "report_markdown": report, "report_html": report_html}


@router.post("/{video_id}/report/save")
async def save_video_report(
    video_id: int,
    request: ReportSaveRequest,
    db: Session = Depends(get_db)
):
    """Save a generated report to the video record."""
    from sqlalchemy.sql import func

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    video.report_markdown = request.report_markdown
    video.report_html = request.report_html
    video.report_density = request.density
    video.report_source = request.source
    video.report_saved_at = func.now()

    if settings.blob_uploads_enabled:
        from app.services.block_storage import upload_to_block_storage
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False) as f:
            f.write(request.report_html)
            temp_path = f.name
        destination_key = f"reports/video_{video_id}_report.html"
        url = await upload_to_block_storage(temp_path, destination_key, provider=settings.storage_provider)
        video.report_storage_url = url
        try:
            os.remove(temp_path)
        except Exception:
            pass
    db.commit()

    return {"video_id": video.id, "saved": True}


@router.get("/{video_id}/report/saved")
async def get_saved_report(video_id: int, db: Session = Depends(get_db)):
    """Get saved report (markdown + html) if it exists."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.report_html and not video.report_markdown:
        raise HTTPException(status_code=404, detail="Saved report not found")

    return {
        "video_id": video.id,
        "report_markdown": video.report_markdown,
        "report_html": video.report_html,
        "report_storage_url": maybe_add_azure_sas(video.report_storage_url) if video.report_storage_url else None,
        "report_density": video.report_density,
        "report_source": video.report_source,
        "report_saved_at": video.report_saved_at
    }


@router.get("/{video_id}/report/saved/html")
async def get_saved_report_html(video_id: int, db: Session = Depends(get_db)):
    """Return saved report HTML directly."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if video.report_storage_url:
        url = maybe_add_azure_sas(video.report_storage_url)
        return Response(status_code=307, headers={"Location": url})

    if not video.report_html:
        raise HTTPException(status_code=404, detail="Saved report HTML not found")

    return Response(content=video.report_html, media_type="text/html")


@router.get("/{video_id}/metadata-check")
async def get_video_metadata_check(video_id: int, db: Session = Depends(get_db)):
    """Quick debug endpoint for timestamps/speaker labels availability."""
    from app.services.moments import parse_json_safe

    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    timestamps = parse_json_safe(video.transcription_timestamps or "")
    speaker_labels = parse_json_safe(video.transcription_speaker_labels or "")

    return {
        "video_id": video.id,
        "provider": video.transcription_provider,
        "timestamps_present": bool(timestamps),
        "speakers_present": bool(speaker_labels),
        "timestamps_count": len(timestamps) if isinstance(timestamps, list) else 0,
        "speakers_count": len(speaker_labels) if isinstance(speaker_labels, list) else 0,
    }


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


@router.delete("/clear/all")
async def clear_all_videos(db: Session = Depends(get_db)):
    """Delete all videos and associated local files."""
    from app.services.block_storage import delete_from_block_storage_url
    from app.config import get_settings

    settings = get_settings()
    videos = db.query(Video).all()
    deleted_files = 0
    deleted_cos = 0

    for video in videos:
        if video.file_path and os.path.exists(video.file_path):
            os.remove(video.file_path)
            deleted_files += 1
        if video.audio_path and os.path.exists(video.audio_path):
            os.remove(video.audio_path)
            deleted_files += 1
        if settings.blob_uploads_enabled and settings.storage_provider == "ibm":
            for url in [video.block_storage_url, video.audio_storage_url, video.transcription_storage_url]:
                if not url:
                    continue
                deleted = await delete_from_block_storage_url(url, provider="ibm")
                if deleted:
                    deleted_cos += 1

    deleted_count = db.query(Video).delete()
    db.commit()

    return {
        "message": "All videos deleted",
        "deleted_videos": deleted_count,
        "deleted_files": deleted_files,
        "deleted_cos_objects": deleted_cos
    }
