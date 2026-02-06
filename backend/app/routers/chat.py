from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
import logging
import json

from app.database import get_db
from app.schemas.video import Video, VideoStatusEnum
from app.schemas.persona import Persona
from app.models import ChatRequest, ChatResponse, SummarizeRequest, SummarizeResponse
from app.services.openai_service import (
    chat_with_videos, 
    summarize_videos,
    chat_with_videos_stream,
    summarize_videos_stream
)
from app.auth import require_auth

logger = logging.getLogger(__name__)
router = APIRouter(dependencies=[Depends(require_auth)])


def get_videos_by_ids(video_ids: List[int], db: Session) -> List[dict]:
    """Fetch videos by IDs and return as list of dicts."""
    videos = db.query(Video).filter(Video.id.in_(video_ids)).all()
    
    if len(videos) != len(video_ids):
        found_ids = {v.id for v in videos}
        missing_ids = set(video_ids) - found_ids
        raise HTTPException(
            status_code=404,
            detail=f"Videos not found: {list(missing_ids)}"
        )
    
    # Check if all videos are completed
    for video in videos:
        if video.status != VideoStatusEnum.COMPLETED.value:
            raise HTTPException(
                status_code=400,
                detail=f"Video {video.id} is not ready. Current status: {video.status}"
            )
    
    return [
        {
            'id': v.id,
            'title': v.title or v.filename or f"Video {v.id}",
            'transcription_text': v.transcription_text
        }
        for v in videos
    ]


def get_persona_prompt(persona_id: int, db: Session) -> str:
    """Fetch persona prompt by ID."""
    if not persona_id:
        return None
    
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    
    if not persona:
        raise HTTPException(status_code=404, detail=f"Persona {persona_id} not found")
    
    return persona.prompt_text


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Chat with one or multiple video transcriptions.
    Optionally apply a persona to customize the AI's behavior.
    """
    logger.info(f"Chat request: video_ids={request.video_ids}, persona_id={request.persona_id}, message_length={len(request.message)}")
    
    if not request.video_ids:
        raise HTTPException(status_code=400, detail="At least one video_id is required")
    
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    # Fetch videos
    logger.info(f"Fetching videos: {request.video_ids}")
    videos = get_videos_by_ids(request.video_ids, db)
    logger.info(f"Found {len(videos)} videos")
    
    # Fetch persona prompt if provided
    persona_prompt = None
    if request.persona_id:
        logger.info(f"Fetching persona: {request.persona_id}")
        persona_prompt = get_persona_prompt(request.persona_id, db)
    
    try:
        # Chat with videos
        logger.info("Calling Azure OpenAI for chat...")
        response = await chat_with_videos(
            videos=videos,
            message=request.message,
            conversation_history=request.conversation_history,
            persona_prompt=persona_prompt
        )
        logger.info(f"Chat response received, length={len(response)}")
        
        return ChatResponse(
            response=response,
            video_ids=request.video_ids,
            persona_id=request.persona_id
        )
        
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize(
    request: SummarizeRequest,
    db: Session = Depends(get_db)
):
    """
    Generate a summary of one or multiple video transcriptions.
    """
    logger.info(f"Summarize request: video_ids={request.video_ids}")
    
    if not request.video_ids:
        raise HTTPException(status_code=400, detail="At least one video_id is required")
    
    # Fetch videos
    logger.info(f"Fetching videos for summary: {request.video_ids}")
    videos = get_videos_by_ids(request.video_ids, db)
    
    try:
        # Generate summary
        logger.info("Calling Azure OpenAI for summary...")
        summary = await summarize_videos(videos, detail=request.detail)
        logger.info(f"Summary generated, length={len(summary)}")
        
        return SummarizeResponse(
            summary=summary,
            video_ids=request.video_ids
        )
        
    except Exception as e:
        logger.error(f"Summarize error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Stream chat with one or multiple video transcriptions.
    Returns a Server-Sent Events (SSE) stream.
    """
    logger.info(f"Streaming chat request: video_ids={request.video_ids}, persona_id={request.persona_id}")
    
    if not request.video_ids:
        raise HTTPException(status_code=400, detail="At least one video_id is required")
    
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    # Fetch videos
    videos = get_videos_by_ids(request.video_ids, db)
    
    # Fetch persona prompt if provided
    persona_prompt = None
    if request.persona_id:
        persona_prompt = get_persona_prompt(request.persona_id, db)
    
    async def generate():
        try:
            chunk_count = 0
            async for chunk in chat_with_videos_stream(
                videos=videos,
                message=request.message,
                conversation_history=request.conversation_history,
                persona_prompt=persona_prompt
            ):
                chunk_count += 1
                # Send as SSE format
                yield f"data: {json.dumps({'content': chunk})}\n\n"
            
            logger.info(f"Sent {chunk_count} chunks to client")
            # Send done signal
            yield f"data: {json.dumps({'done': True})}\n\n"
            
        except Exception as e:
            logger.error(f"Streaming chat error: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/summarize/stream")
async def summarize_stream(
    request: SummarizeRequest,
    db: Session = Depends(get_db)
):
    """
    Stream summary generation of one or multiple video transcriptions.
    Returns a Server-Sent Events (SSE) stream.
    """
    logger.info(f"Streaming summarize request: video_ids={request.video_ids}")
    
    if not request.video_ids:
        raise HTTPException(status_code=400, detail="At least one video_id is required")
    
    # Fetch videos
    videos = get_videos_by_ids(request.video_ids, db)
    
    async def generate():
        try:
            chunk_count = 0
            async for chunk in summarize_videos_stream(videos=videos):
                chunk_count += 1
                # Send as SSE format
                yield f"data: {json.dumps({'content': chunk})}\n\n"
            
            logger.info(f"Sent {chunk_count} summary chunks to client")
            # Send done signal
            yield f"data: {json.dumps({'done': True})}\n\n"
            
        except Exception as e:
            logger.error(f"Streaming summarize error: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
