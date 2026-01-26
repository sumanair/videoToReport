from openai import AzureOpenAI, AsyncAzureOpenAI
from typing import List, Optional, AsyncGenerator
from app.config import get_settings
from app.models import ChatMessage
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


def get_openai_client() -> AzureOpenAI:
    """Get Azure OpenAI client (sync)."""
    return AzureOpenAI(
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_api_version,
        azure_endpoint=settings.azure_openai_endpoint
    )


def get_async_openai_client() -> AsyncAzureOpenAI:
    """Get Azure OpenAI async client for streaming."""
    return AsyncAzureOpenAI(
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_api_version,
        azure_endpoint=settings.azure_openai_endpoint
    )


def build_combined_transcription(videos: List[dict]) -> str:
    """
    Combine transcriptions from multiple videos with clear separators.
    Each video dict should have 'title' and 'transcription_text'.
    """
    parts = []
    for i, video in enumerate(videos, 1):
        title = video.get('title') or video.get('filename') or f"Video {i}"
        transcription = video.get('transcription_text', 'No transcription available.')
        parts.append(f"[Video: {title}]\n{transcription}")
    
    return "\n\n".join(parts)


def build_system_message(
    combined_transcription: str,
    persona_prompt: Optional[str] = None
) -> str:
    """Build the system message with optional persona prompt."""
    base_message = f"""You are analyzing the following video transcriptions:

{combined_transcription}

Answer questions based on the content of these video transcriptions. Be helpful, accurate, and cite specific parts of the transcriptions when relevant.

IMPORTANT: Format your responses using Markdown. Use:
- **Bold** for emphasis
- Bullet points (- or *) for lists
- Numbered lists (1., 2., etc.) for ordered items
- Headers (##) for main sections
- Line breaks between paragraphs

Make your responses well-structured and easy to read."""
    
    if persona_prompt:
        return f"""{persona_prompt}

{base_message}"""
    
    return base_message


async def chat_with_videos(
    videos: List[dict],
    message: str,
    conversation_history: List[ChatMessage] = None,
    persona_prompt: Optional[str] = None
) -> str:
    """
    Chat with video transcriptions using Azure OpenAI.
    """
    client = get_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build system message
    system_message = build_system_message(combined_transcription, persona_prompt)
    
    # Build messages array
    messages = [{"role": "system", "content": system_message}]
    
    # Add conversation history
    if conversation_history:
        for msg in conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
    
    # Add current user message
    messages.append({"role": "user", "content": message})
    
    try:
        response = client.chat.completions.create(
            model=settings.azure_openai_deployment_name,
            messages=messages,
            temperature=0.7,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    except Exception as e:
        raise Exception(f"Azure OpenAI error: {str(e)}")


async def summarize_videos(
    videos: List[dict],
    persona_prompt: Optional[str] = None
) -> str:
    """
    Generate a summary of video transcriptions using Azure OpenAI.
    """
    client = get_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build summarization prompt
    system_message = """You are an expert at summarizing video content. 
Provide a clear, concise, and comprehensive summary of the video transcriptions provided.

IMPORTANT: Format your responses using Markdown. Use:
- **Bold** for emphasis
- Bullet points (- or *) for lists
- Numbered lists (1., 2., etc.) for ordered items
- Headers (##) for main sections
- Line breaks between paragraphs

Make your responses well-structured and easy to read."""
    
    if persona_prompt:
        system_message = f"{persona_prompt}\n\n{system_message}"
    
    user_message = f"""Please summarize the following video transcription(s):

{combined_transcription}

Provide:
1. A brief overview (2-3 sentences)
2. Key points discussed
3. Main takeaways or conclusions

Be concise but thorough. Format your response using Markdown with proper headers, bullet points, and structure."""
    
    try:
        response = client.chat.completions.create(
            model=settings.azure_openai_deployment_name,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            temperature=0.5,
            max_tokens=1500
        )
        
        return response.choices[0].message.content
    except Exception as e:
        raise Exception(f"Azure OpenAI error: {str(e)}")


async def chat_with_videos_stream(
    videos: List[dict],
    message: str,
    conversation_history: List[ChatMessage] = None,
    persona_prompt: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """
    Stream chat with video transcriptions using Azure OpenAI.
    Yields chunks of the response as they are generated.
    """
    client = get_async_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build system message
    system_message = build_system_message(combined_transcription, persona_prompt)
    
    # Build messages array
    messages = [{"role": "system", "content": system_message}]
    
    # Add conversation history
    if conversation_history:
        for msg in conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
    
    # Add current user message
    messages.append({"role": "user", "content": message})
    
    try:
        logger.info("Starting streaming chat response...")
        response = await client.chat.completions.create(
            model=settings.azure_openai_deployment_name,
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
            stream=True
        )
        
        chunk_count = 0
        total_length = 0
        async for chunk in response:
            if chunk.choices and len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if delta.content:
                    chunk_count += 1
                    total_length += len(delta.content)
                    if chunk_count % 10 == 0:  # Log every 10 chunks
                        logger.info(f"Streaming progress: {chunk_count} chunks, {total_length} chars")
                    yield delta.content
        
        logger.info(f"Streaming chat complete: {chunk_count} chunks, {total_length} total chars")
                    
    except Exception as e:
        logger.error(f"Streaming error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise Exception(f"Azure OpenAI error: {str(e)}")


async def summarize_videos_stream(
    videos: List[dict],
    persona_prompt: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """
    Stream summary generation of video transcriptions using Azure OpenAI.
    Yields chunks of the response as they are generated.
    """
    client = get_async_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build summarization prompt
    system_message = """You are an expert at summarizing video content. 
Provide a clear, concise, and comprehensive summary of the video transcriptions provided.

IMPORTANT: Format your responses using Markdown. Use:
- **Bold** for emphasis
- Bullet points (- or *) for lists
- Numbered lists (1., 2., etc.) for ordered items
- Headers (##) for main sections
- Line breaks between paragraphs

Make your responses well-structured and easy to read."""
    
    if persona_prompt:
        system_message = f"{persona_prompt}\n\n{system_message}"
    
    user_message = f"""Please summarize the following video transcription(s):

{combined_transcription}

Provide:
1. A brief overview (2-3 sentences)
2. Key points discussed
3. Main takeaways or conclusions

Be concise but thorough. Format your response using Markdown with proper headers, bullet points, and structure."""
    
    try:
        logger.info("Starting streaming summary response...")
        response = await client.chat.completions.create(
            model=settings.azure_openai_deployment_name,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            temperature=0.5,
            max_tokens=1500,
            stream=True
        )
        
        chunk_count = 0
        total_length = 0
        async for chunk in response:
            if chunk.choices and len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if delta.content:
                    chunk_count += 1
                    total_length += len(delta.content)
                    if chunk_count % 10 == 0:  # Log every 10 chunks
                        logger.info(f"Streaming summary progress: {chunk_count} chunks, {total_length} chars")
                    yield delta.content
        
        logger.info(f"Streaming summary complete: {chunk_count} chunks, {total_length} total chars")
                    
    except Exception as e:
        logger.error(f"Streaming error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise Exception(f"Azure OpenAI error: {str(e)}")


